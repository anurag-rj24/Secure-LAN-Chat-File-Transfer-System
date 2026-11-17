"""
Secure LAN Chat & File Transfer - ADVANCED SERVER (v4)
"""

import socket
import threading
import sys
import os
import time
import datetime
import sqlite3
from typing import Dict, List, Optional, Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from crypto_utils import (
    DEFAULT_PASSPHRASE,
    DEFAULT_TCP_PORT,
    DEFAULT_UDP_PORT,
    UDP_DISCOVER_MSG,
    derive_transport_key,
    send_json_packet,
    recv_json_packet,
    sanitize_filename,
    log_chat_history_to_file,
)

DB_FILE = "lan_chat.db"

clients: List[Dict[str, Any]] = []
clients_lock = threading.Lock()
db_lock = threading.Lock()


def _db_execute(query: str, params: tuple = (), fetch: bool = False):
    """Run a thread-safe SQLite query and guarantee connection cleanup."""
    with db_lock:
        conn = None
        try:
            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute(query, params)
            if fetch:
                return cur.fetchall()
            conn.commit()
        except Exception as e:
            print(f"[DB Error] Database operation failed: {e}")
            return [] if fetch else None
        finally:
            if conn:
                conn.close()


def init_database():
    """Initialize SQLite database for chat logs, rooms, and audit trails."""
    _db_execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            room TEXT,
            sender TEXT,
            target TEXT,
            content TEXT,
            is_private INTEGER
        )
        """
    )
    _db_execute(
        """
        CREATE TABLE IF NOT EXISTS file_transfers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            sender TEXT,
            target TEXT,
            room TEXT,
            filename TEXT,
            filesize INTEGER,
            filehash TEXT,
            status TEXT
        )
        """
    )
    _db_execute(
        """
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            event TEXT,
            details TEXT
        )
        """
    )


def db_log_message(room: Optional[str], sender: str, target: Optional[str], content: str, is_private: bool = False):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if is_private:
        log_chat_history_to_file(f"[E2EE Private] {sender} -> @{target}: {content}")
    else:
        log_chat_history_to_file(f"[{room or '#general'}] {sender}: {content}")
    _db_execute(
        "INSERT INTO messages (timestamp, room, sender, target, content, is_private) VALUES (?, ?, ?, ?, ?, ?)",
        (ts, room or "", sender, target or "", content, 1 if is_private else 0),
    )


def db_log_file_transfer(sender: str, target: Optional[str], room: Optional[str], filename: str, filesize: int, filehash: str):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    dest = f"Direct] {sender} -> @{target}" if target else f"{room or '#general'}] {sender}"
    log_chat_history_to_file(f"[File Transfer - {dest}: '{filename}' ({filesize} bytes, SHA256: {filehash[:12]}...)")
    _db_execute(
        "INSERT INTO file_transfers (timestamp, sender, target, room, filename, filesize, filehash, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (ts, sender, target or "", room or "", filename, filesize, filehash, "COMPLETED"),
    )


def db_get_room_history(room: str, limit: int = 30) -> List[Dict[str, str]]:
    rows = _db_execute(
        "SELECT timestamp, sender, content FROM messages WHERE room = ? AND is_private = 0 ORDER BY id DESC LIMIT ?",
        (room, limit),
        fetch=True,
    )
    return [{"timestamp": r[0], "sender": r[1], "content": r[2]} for r in reversed(rows or [])]


def log_event(event_str: str):
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {event_str}")


def find_client_by_name(username: str) -> Optional[Dict[str, Any]]:
    if not username:
        return None
    clean_target = str(username).lstrip("@").strip().lower()
    with clients_lock:
        for c in clients:
            if c["username"].lstrip("@").strip().lower() == clean_target:
                return c
    return None


def get_user_list_payload() -> List[Dict[str, Any]]:
    with clients_lock:
        return [
            {
                "username": c["username"],
                "pubkey": c["pubkey"],
                "status": c.get("status", "online"),
                "rooms": list(c.get("rooms", ["#general"])),
            }
            for c in clients
        ]


def send_client_packet(client_entry: Dict[str, Any], packet_dict: Dict[str, Any], aes_cipher: AESGCM) -> bool:
    """Thread-safe encrypted packet sending to a specific client."""
    lock = client_entry.get("lock")
    conn = client_entry.get("conn")
    if not conn:
        return False
    try:
        if lock:
            with lock:
                return send_json_packet(conn, packet_dict, aes_cipher)
        return send_json_packet(conn, packet_dict, aes_cipher)
    except Exception:
        return False


def broadcast_userlist(aes_cipher: AESGCM):
    packet = {"type": "USERLIST", "users": get_user_list_payload()}
    with clients_lock:
        target_clients = list(clients)
    for c in target_clients:
        send_client_packet(c, packet, aes_cipher)


def broadcast_to_room(room: str, packet: Dict[str, Any], aes_cipher: AESGCM, exclude_conn=None):
    with clients_lock:
        targets = [c for c in clients if room in c.get("rooms", set()) and c["conn"] is not exclude_conn]
    for c in targets:
        send_client_packet(c, packet, aes_cipher)


def broadcast_system_msg(text: str, room: Optional[str], aes_cipher: AESGCM, exclude_conn=None):
    packet = {
        "type": "SYS",
        "room": room or "#general",
        "content": text,
        "timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
    }
    if room:
        broadcast_to_room(room, packet, aes_cipher, exclude_conn=exclude_conn)
    else:
        with clients_lock:
            targets = [c for c in clients if c["conn"] is not exclude_conn]
        for c in targets:
            send_client_packet(c, packet, aes_cipher)


def _route_packet(target: Optional[str], room: Optional[str], packet: Dict[str, Any], aes_cipher: AESGCM, exclude_conn=None):
    """Route a packet to a direct recipient when target is set, otherwise broadcast to room."""
    if target:
        tc = find_client_by_name(target)
        if tc:
            send_client_packet(tc, packet, aes_cipher)
    elif room:
        broadcast_to_room(room, packet, aes_cipher, exclude_conn=exclude_conn)


def _replay_room_history(client_entry: Dict[str, Any], room: str, aes_cipher: AESGCM, limit: int = 25):
    for h in db_get_room_history(room, limit=limit):
        send_client_packet(
            client_entry,
            {
                "type": "HIST",
                "room": room,
                "sender": h["sender"],
                "content": h["content"],
                "timestamp": h["timestamp"],
            },
            aes_cipher,
        )


def remove_client(conn, aes_cipher: AESGCM):
    removed_user = None
    with clients_lock:
        for i, c in enumerate(clients):
            if c["conn"] is conn:
                removed_user = c["username"]
                clients.pop(i)
                break
    if removed_user:
        log_event(f"[-] {removed_user} disconnected")
        broadcast_system_msg(f"{removed_user} has left the chat", None, aes_cipher)
        broadcast_userlist(aes_cipher)


def handle_client(conn: socket.socket, addr, aes_cipher: AESGCM):
    conn_lock = threading.Lock()
    handshake = recv_json_packet(conn, aes_cipher)
    if not handshake or handshake.get("type") != "JOIN":
        conn.close()
        return

    username = str(handshake.get("username", "")).strip()
    pubkey = str(handshake.get("pubkey", "")).strip()

    if not username or len(username) > 30:
        with conn_lock:
            send_json_packet(conn, {"type": "ERR", "content": "Invalid username."}, aes_cipher)
        conn.close()
        return

    with clients_lock:
        if any(c["username"].lower() == username.lower() for c in clients):
            with conn_lock:
                send_json_packet(conn, {"type": "ERR", "content": f"Username '{username}' is already taken."}, aes_cipher)
            conn.close()
            return

        client_entry = {
            "conn": conn,
            "addr": addr,
            "username": username,
            "pubkey": pubkey,
            "rooms": {"#general"},
            "status": "online",
            "last_seen": time.time(),
            "lock": conn_lock,
        }
        clients.append(client_entry)

    log_event(f"[+] {username} joined from {addr[0]}:{addr[1]}")

    send_client_packet(
        client_entry,
        {
            "type": "JOIN_OK",
            "username": username,
            "rooms": ["#general", "#dev", "#random"],
            "current_room": "#general",
        },
        aes_cipher,
    )

    _replay_room_history(client_entry, "#general", aes_cipher)
    broadcast_system_msg(f"{username} has joined #general", "#general", aes_cipher, exclude_conn=conn)
    broadcast_userlist(aes_cipher)

    try:
        while True:
            packet = recv_json_packet(conn, aes_cipher)
            if packet is None:
                break

            client_entry["last_seen"] = time.time()
            ptype = packet.get("type")

            if ptype in ("MSG", "ROOM_MSG"):
                room = packet.get("room") or "#general"
                content = str(packet.get("content", ""))
                ts = datetime.datetime.now().strftime("%H:%M:%S")
                db_log_message(room, username, None, content, is_private=False)
                log_event(f"[{room}] {username}: {content}")
                broadcast_to_room(
                    room,
                    {"type": "ROOM_MSG", "room": room, "sender": username, "content": content, "timestamp": ts},
                    aes_cipher,
                    exclude_conn=conn,
                )

            elif ptype == "PMSG":
                target = packet.get("target")
                encrypted_payload = packet.get("content", "")
                ts = datetime.datetime.now().strftime("%H:%M:%S")
                target_client = find_client_by_name(target)
                if not target_client:
                    send_client_packet(client_entry, {"type": "ERR", "content": f"User '{target}' is not online."}, aes_cipher)
                    continue

                log_event(f"[E2EE PM] {username} -> {target}")
                db_log_message(None, username, target, "[E2EE Private Message]", is_private=True)
                send_client_packet(
                    target_client,
                    {
                        "type": "PMSG",
                        "sender": username,
                        "target": target,
                        "content": encrypted_payload,
                        "sender_pubkey": pubkey,
                        "timestamp": ts,
                    },
                    aes_cipher,
                )

            elif ptype == "ROOM_JOIN":
                target_room = packet.get("room", "").strip()
                if not target_room.startswith("#"):
                    target_room = "#" + target_room
                client_entry["rooms"].add(target_room)
                _replay_room_history(client_entry, target_room, aes_cipher)
                send_client_packet(client_entry, {"type": "ROOM_JOINED", "room": target_room}, aes_cipher)
                broadcast_system_msg(f"{username} joined {target_room}", target_room, aes_cipher, exclude_conn=conn)
                broadcast_userlist(aes_cipher)

            elif ptype == "ROOM_LEAVE":
                target_room = packet.get("room", "")
                if target_room != "#general" and target_room in client_entry["rooms"]:
                    client_entry["rooms"].remove(target_room)
                    broadcast_system_msg(f"{username} left {target_room}", target_room, aes_cipher)
                    broadcast_userlist(aes_cipher)

            elif ptype == "STATUS":
                client_entry["status"] = packet.get("status", "online")
                broadcast_userlist(aes_cipher)

            elif ptype == "TYPING":
                _route_packet(
                    packet.get("target"),
                    packet.get("room"),
                    {
                        "type": "TYPING",
                        "sender": username,
                        "room": packet.get("room"),
                        "target": packet.get("target"),
                        "is_typing": bool(packet.get("is_typing", False)),
                    },
                    aes_cipher,
                    exclude_conn=conn,
                )

            elif ptype in ("FILE_START", "PFILE_START"):
                filename = sanitize_filename(packet.get("filename", "file"))
                filesize = int(packet.get("filesize", 0))
                filehash = packet.get("filehash", "")
                num_chunks = int(packet.get("num_chunks", 0))
                target = packet.get("target")
                room = packet.get("room") or "#general"

                packet["filename"] = filename
                packet["sender"] = username
                packet["sender_pubkey"] = pubkey

                if ptype == "PFILE_START" or target:
                    tc = find_client_by_name(target)
                    if not tc:
                        send_client_packet(
                            client_entry,
                            {"type": "ERR", "content": f"User '{target}' is offline for file transfer."},
                            aes_cipher,
                        )
                        continue
                    log_event(f"[File] {username} -> {target} (E2EE): '{filename}' ({filesize:,} bytes, {num_chunks} chunks)")
                    send_client_packet(tc, packet, aes_cipher)
                else:
                    log_event(f"[File] {username} -> {room}: '{filename}' ({filesize:,} bytes, {num_chunks} chunks)")
                    broadcast_to_room(room, packet, aes_cipher, exclude_conn=conn)

                db_log_file_transfer(username, target, room, filename, filesize, filehash)

            elif ptype in ("FILE_CHUNK", "FILE_END", "FILE_CANCEL"):
                packet["sender"] = username
                _route_packet(packet.get("target"), packet.get("room") or "#general", packet, aes_cipher, exclude_conn=conn)

            elif ptype == "PING":
                send_client_packet(client_entry, {"type": "PONG", "ts": time.time()}, aes_cipher)

            elif ptype == "PONG":
                client_entry["last_seen"] = time.time()

    finally:
        remove_client(conn, aes_cipher)
        try:
            conn.close()
        except OSError:
            pass


def heartbeat_watchdog(aes_cipher: AESGCM):
    """Prune unresponsive sockets that have missed heartbeats."""
    while True:
        time.sleep(15)
        now = time.time()
        stale_clients = []
        with clients_lock:
            for c in clients:
                if now - c.get("last_seen", now) > 60 or not send_client_packet(c, {"type": "PING"}, aes_cipher):
                    stale_clients.append(c)
        for dead_c in stale_clients:
            try:
                dead_c["conn"].close()
            except OSError:
                pass


def udp_discovery_responder(udp_port: int, tcp_port: int):
    """Answer UDP broadcast queries from clients searching for the server."""
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        udp_sock.bind(("0.0.0.0", udp_port))
    except Exception as e:
        print(f"[UDP Error] Could not bind UDP discovery on port {udp_port}: {e}")
        return

    log_event(f"UDP discovery active on port {udp_port}")
    while True:
        try:
            data, addr = udp_sock.recvfrom(1024)
            if data == UDP_DISCOVER_MSG:
                udp_sock.sendto(f"LANCHAT_SERVER:{tcp_port}:SecureServer".encode("utf-8"), addr)
        except OSError:
            break


def main():
    tcp_port = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_TCP_PORT
    udp_port = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_UDP_PORT
    passphrase = os.environ.get("LANCHAT_KEY", DEFAULT_PASSPHRASE)

    init_database()
    aes_cipher = AESGCM(derive_transport_key(passphrase))

    threading.Thread(target=udp_discovery_responder, args=(udp_port, tcp_port), daemon=True).start()
    threading.Thread(target=heartbeat_watchdog, args=(aes_cipher,), daemon=True).start()

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server_sock.bind(("0.0.0.0", tcp_port))
    except Exception as e:
        print(f"Failed to bind TCP port {tcp_port}: {e}")
        sys.exit(1)

    server_sock.listen(50)

    print("=" * 65)
    print("      SECURE LAN CHAT & FILE TRANSFER - ADVANCED SERVER v4")
    print("=" * 65)
    print(f" [+] TCP Port (Chat/Files/Multiplexed) : {tcp_port}")
    print(f" [+] UDP Port (LAN Auto-Discovery)    : {udp_port}")
    print(f" [+] Database                          : {DB_FILE} (SQLite)")
    print(" [+] Transport Encryption             : AES-256-GCM (PBKDF2-HMAC-SHA256)")
    print(" [+] End-to-End Encryption (E2EE)     : X25519 ECDH + HKDF")
    print(" [+] Multi-Channel Rooms               : #general, #dev, #random")
    print("=" * 65)
    print("Press Ctrl+C to shut down.\n")

    try:
        while True:
            conn, addr = server_sock.accept()
            threading.Thread(target=handle_client, args=(conn, addr, aes_cipher), daemon=True).start()
    except KeyboardInterrupt:
        print("\nShutting down server gracefully...")
    finally:
        server_sock.close()


if __name__ == "__main__":
    main()
