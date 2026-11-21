"""
Secure LAN Chat & File Transfer - ADVANCED CLI CLIENT (v4.5)
"""

import socket
import threading
import sys
import os
import time
import base64
import uuid
import hashlib
import datetime
from typing import Dict, Optional, Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from crypto_utils import (
    DEFAULT_PASSPHRASE,
    DEFAULT_UDP_PORT,
    CHUNK_SIZE,
    derive_transport_key,
    generate_ecdh_keypair,
    derive_e2ee_shared_key,
    resolve_peer_e2ee_key,
    e2ee_encrypt_payload,
    e2ee_decrypt_payload,
    e2ee_encrypt_bytes,
    e2ee_decrypt_bytes,
    send_json_packet,
    recv_json_packet,
    discover_lan_server,
    sanitize_filename,
    get_unique_filepath,
    compute_file_sha256,
    format_size,
    start_voice_recording,
    stop_voice_recording,
    play_audio_file,
)

DOWNLOADS_DIR = "downloads"

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
MAGENTA = "\033[35m"
RED = "\033[31m"
BLUE = "\033[34m"
GRAY = "\033[90m"

sock: Optional[socket.socket] = None
aes_cipher: Optional[AESGCM] = None
my_priv_key, my_pubkey_hex = generate_ecdh_keypair()
my_username = ""
current_room = "#general"
my_rooms = {"#general"}
online_users: Dict[str, Dict[str, Any]] = {}
e2ee_keys_cache: Dict[str, bytes] = {}

active_downloads: Dict[str, Dict[str, Any]] = {}
active_downloads_lock = threading.RLock()

sock_send_lock = threading.RLock()
input_buffer = ""
prompt_lock = threading.RLock()


def safe_send_packet(packet_dict: Dict[str, Any]) -> bool:
    """Thread-safe frame sender for CLI client."""
    if not sock or not aes_cipher:
        return False
    try:
        with sock_send_lock:
            return send_json_packet(sock, packet_dict, aes_cipher)
    except Exception:
        return False


def ts() -> str:
    return datetime.datetime.now().strftime("%H:%M:%S")


def clear_prompt():
    """Erase the current input line to avoid text collision."""
    sys.stdout.write("\r\033[K")
    sys.stdout.flush()


def render_prompt():
    """Redraw the input prompt cleanly."""
    sys.stdout.write(f"\r\033[K{CYAN}[{current_room}]{RESET} > {input_buffer}")
    sys.stdout.flush()


def print_message(formatted_str: str):
    """Safely print a message without disrupting the user's active typing."""
    with prompt_lock:
        clear_prompt()
        print(formatted_str)
        render_prompt()


def get_e2ee_shared_key(target_user: str, sender_pubkey: Optional[str] = None) -> Optional[bytes]:
    """Retrieve or compute the cached ECDH shared key for a peer."""
    return resolve_peer_e2ee_key(
        my_priv_key,
        my_pubkey_hex,
        my_username,
        online_users,
        e2ee_keys_cache,
        target_user,
        sender_pubkey=sender_pubkey,
    )


def resolve_online_user(target_user: str) -> Optional[str]:
    """Match an online username case-insensitively or print an error if offline."""
    if target_user.lower() == my_username.lower():
        return my_username
    for name in online_users:
        if name.lower() == target_user.lower():
            return name
    online_names = list(online_users.keys())
    names_str = ", ".join(online_names) if online_names else "none"
    print_message(
        f"{RED}[Error] User '{target_user}' is not online.\n"
        f"Online users: {names_str}\n(Type /users to check who is online).{RESET}"
    )
    return None


def _render_transfer_progress(label: str, current: int, total: int, speed: float, show_bytes: bool = False):
    tot = max(1, total)
    pct = int((current / tot) * 100)
    bar_len = 20
    filled = int(bar_len * (current / tot))
    bar = "#" * filled + "-" * (bar_len - filled)
    suffix = f" | {current}/{total} bytes" if show_bytes else ""
    with prompt_lock:
        clear_prompt()
        sys.stdout.write(f"\r  {label} [{bar}] {pct}% | {format_size(int(speed))}/s{suffix}")
        sys.stdout.flush()


def send_file_stream(filepath: str, target_user: Optional[str] = None, is_voice_note: bool = False):
    if not os.path.isfile(filepath):
        print_message(f"{RED}[Error] File not found: '{filepath}'. Please check the path.{RESET}")
        return

    shared_key = None
    is_e2ee = False
    if target_user:
        matched_target = resolve_online_user(target_user)
        if not matched_target:
            return
        target_user = matched_target
        shared_key = get_e2ee_shared_key(target_user)
        if not shared_key:
            print_message(f"{RED}[Error] Cannot establish E2EE session with '{target_user}'.{RESET}")
            return
        is_e2ee = True

    dest_room = current_room
    filename = os.path.basename(filepath)
    prefix = f"{YELLOW}Preparing Voice Note...{RESET}" if is_voice_note else f"{YELLOW}Hashing & preparing '{filename}'...{RESET}"
    print_message(f"{GRAY}[{ts()}]{RESET} {prefix}")

    filehash, filesize = compute_file_sha256(filepath)
    num_chunks = (filesize + CHUNK_SIZE - 1) // CHUNK_SIZE if filesize > 0 else 1
    transfer_id = str(uuid.uuid4())[:8]

    start_packet = {
        "type": "PFILE_START" if is_e2ee else "FILE_START",
        "transfer_id": transfer_id,
        "filename": filename,
        "filesize": filesize,
        "filehash": filehash,
        "num_chunks": num_chunks,
        "target": target_user,
        "room": dest_room,
        "is_e2ee": is_e2ee,
        "is_voice": is_voice_note,
    }
    if not safe_send_packet(start_packet):
        print_message(f"{RED}[Error] Failed to initiate file transfer.{RESET}")
        return

    dest_str = f"{MAGENTA}[E2EE Direct to @{target_user}]{RESET}" if is_e2ee else f"{CYAN}[Room {dest_room}]{RESET}"
    action_name = "Voice Note" if is_voice_note else f"'{filename}'"
    print_message(f"{GRAY}[{ts()}]{RESET} {GREEN}Uploading {action_name} ({format_size(filesize)}) {dest_str}...{RESET}")

    sent_bytes = 0
    start_time = time.time()
    send_ok = True
    with open(filepath, "rb") as f:
        for idx in range(num_chunks):
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            chunk_payload = e2ee_encrypt_bytes(shared_key, chunk) if is_e2ee and shared_key else chunk
            chunk_packet = {
                "type": "FILE_CHUNK",
                "transfer_id": transfer_id,
                "chunk_idx": idx,
                "total_chunks": num_chunks,
                "data": base64.b64encode(chunk_payload).decode("ascii"),
                "target": target_user,
                "room": dest_room,
            }
            if not safe_send_packet(chunk_packet):
                send_ok = False
                break
            sent_bytes += len(chunk)
            elapsed = max(0.001, time.time() - start_time)
            _render_transfer_progress("Sending", sent_bytes, filesize, sent_bytes / elapsed, show_bytes=True)

    elapsed = max(0.001, time.time() - start_time)
    if not send_ok:
        with prompt_lock:
            clear_prompt()
            print()
        print_message(f"{GRAY}[{ts()}]{RESET} {RED}[Error] Upload interrupted while sending {action_name}.{RESET}")
        return

    safe_send_packet({"type": "FILE_END", "transfer_id": transfer_id, "target": target_user, "room": dest_room})
    with prompt_lock:
        clear_prompt()
        print()
    print_message(f"{GRAY}[{ts()}]{RESET} {GREEN}[OK] Upload complete:{RESET} {action_name} ({format_size(filesize)}) in {elapsed:.2f}s")


def record_and_send_voice(target_user: Optional[str] = None, duration_sec: int = 5):
    """Record a voice memo from the microphone and send it."""
    os.makedirs("temp_voice", exist_ok=True)
    vpath = os.path.join("temp_voice", f"voice_{uuid.uuid4().hex[:8]}.wav")
    print_message(f"{GRAY}[{ts()}]{RESET} {RED}🎙️ Recording voice note for {duration_sec}s... Speak into your mic!{RESET}")

    if not start_voice_recording():
        print_message(f"{RED}[Error] Could not initialize microphone.{RESET}")
        return

    time.sleep(duration_sec)
    if stop_voice_recording(vpath) and os.path.exists(vpath):
        send_file_stream(vpath, target_user=target_user, is_voice_note=True)
    else:
        print_message(f"{YELLOW}[Warning] Voice recording failed or was empty.{RESET}")


def handle_incoming_file_start(packet: Dict[str, Any]):
    transfer_id = packet.get("transfer_id")
    filename = sanitize_filename(packet.get("filename", "file"))
    filesize = int(packet.get("filesize", 0))
    filehash = packet.get("filehash", "")
    sender = packet.get("sender", "Unknown")
    is_e2ee = bool(packet.get("is_e2ee", False))
    is_voice = bool(packet.get("is_voice", False)) or filename.startswith("voice_")
    shared_key = get_e2ee_shared_key(sender, packet.get("sender_pubkey")) if is_e2ee else None

    os.makedirs(DOWNLOADS_DIR, exist_ok=True)
    out_filepath = get_unique_filepath(DOWNLOADS_DIR, filename)

    try:
        f_obj = open(out_filepath, "wb")
    except Exception as e:
        print_message(f"{RED}[Error] Failed to open download file '{out_filepath}': {e}{RESET}")
        return

    with active_downloads_lock:
        active_downloads[transfer_id] = {
            "file_obj": f_obj,
            "filepath": out_filepath,
            "filename": filename,
            "filesize": filesize,
            "expected_hash": filehash,
            "received_bytes": 0,
            "hasher": hashlib.sha256(),
            "start_time": time.time(),
            "sender": sender,
            "is_e2ee": is_e2ee,
            "is_voice": is_voice,
            "shared_key": shared_key,
        }

    tag = f"{BLUE}[🎙️ Voice Note]{RESET}" if is_voice else (f"{MAGENTA}[E2EE Private File]{RESET}" if is_e2ee else f"{CYAN}[Room File]{RESET}")
    print_message(f"{GRAY}[{ts()}]{RESET} {tag} Receiving '{filename}' ({format_size(filesize)}) from {BOLD}{sender}{RESET}...")


def handle_incoming_file_chunk(packet: Dict[str, Any]):
    transfer_id = packet.get("transfer_id")
    chunk_b64 = packet.get("data", "")

    with active_downloads_lock:
        transfer = active_downloads.get(transfer_id)
        if not transfer:
            return
        try:
            raw_payload = base64.b64decode(chunk_b64.encode("ascii"))
        except Exception:
            return
        if transfer["is_e2ee"] and transfer["shared_key"]:
            chunk = e2ee_decrypt_bytes(transfer["shared_key"], raw_payload)
            if chunk is None:
                print_message(f"{RED}[Error] E2EE Chunk Decryption failed!{RESET}")
                return
        else:
            chunk = raw_payload

        if chunk:
            transfer["file_obj"].write(chunk)
            transfer["hasher"].update(chunk)
            transfer["received_bytes"] += len(chunk)

        rec = transfer["received_bytes"]
        elapsed = max(0.001, time.time() - transfer["start_time"])
        _render_transfer_progress(f"Downloading '{transfer['filename']}'", rec, transfer["filesize"], rec / elapsed)


def handle_incoming_file_end(packet: Dict[str, Any]):
    transfer_id = packet.get("transfer_id")
    with active_downloads_lock:
        transfer = active_downloads.pop(transfer_id, None)
        if not transfer:
            return
        try:
            transfer["file_obj"].close()
        except OSError:
            pass
        actual_hash = transfer["hasher"].hexdigest()
        ok = actual_hash == transfer["expected_hash"]
        is_voice = transfer.get("is_voice", False)
        fpath = transfer["filepath"]

        with prompt_lock:
            clear_prompt()
            print()
            if ok:
                if is_voice:
                    print_message(f"{GRAY}[{ts()}]{RESET} {BLUE}🎙️ [Voice Note received from @{transfer['sender']}]:{RESET} Type {BOLD}/play {os.path.basename(fpath)}{RESET} to listen!")
                    play_audio_file(fpath)
                else:
                    print_message(f"{GRAY}[{ts()}]{RESET} {GREEN}[OK] Download complete:{RESET} '{fpath}' {GREEN}[SHA-256 Verified]{RESET}")
            else:
                print_message(f"{GRAY}[{ts()}]{RESET} {RED}[FAIL] Download corrupted:{RESET} '{fpath}' {RED}[Hash Mismatch]{RESET}")


def receiver_loop():
    global current_room, my_rooms, online_users
    while True:
        packet = recv_json_packet(sock, aes_cipher)
        if packet is None:
            print_message(f"\n{RED}[Disconnected from server]{RESET}")
            os._exit(0)

        ptype = packet.get("type")

        if ptype == "ROOM_MSG":
            room = packet.get("room", "#general")
            sender = packet.get("sender")
            content = packet.get("content")
            ptime = packet.get("timestamp", ts())
            print_message(f"{GRAY}[{ptime}]{RESET} {CYAN}[{room}]{RESET} {BOLD}{sender}{RESET}: {content}")

        elif ptype == "PMSG":
            sender = packet.get("sender")
            encrypted_payload = packet.get("content")
            ptime = packet.get("timestamp", ts())
            shared_key = get_e2ee_shared_key(sender, packet.get("sender_pubkey"))
            if shared_key:
                plaintext = e2ee_decrypt_payload(shared_key, encrypted_payload)
                if plaintext is not None:
                    print_message(f"{GRAY}[{ptime}]{RESET} {MAGENTA}[E2EE Direct from @{sender}]{RESET} {plaintext}")
                else:
                    print_message(f"{GRAY}[{ptime}]{RESET} {RED}[E2EE Decryption Failed from @{sender}]{RESET}")
            else:
                print_message(f"{GRAY}[{ptime}]{RESET} {YELLOW}[Encrypted PM from @{sender} - Missing Key]{RESET}")

        elif ptype == "HIST":
            room = packet.get("room", "#general")
            sender = packet.get("sender")
            content = packet.get("content")
            ptime = packet.get("timestamp", "")
            print_message(f"{GRAY}[History {ptime}] [{room}] {sender}: {content}{RESET}")

        elif ptype == "SYS":
            print_message(f"{GRAY}[{ts()}]{RESET} {GREEN}*** {packet.get('content', '')} ***{RESET}")

        elif ptype == "ERR":
            print_message(f"{RED}[Error] {packet.get('content', '')}{RESET}")

        elif ptype == "USERLIST":
            raw_users = packet.get("users", [])
            online_users = {u["username"]: u for u in raw_users}
            for u in raw_users:
                if u["username"].lower() != my_username.lower() and u.get("pubkey"):
                    try:
                        e2ee_keys_cache[u["username"]] = derive_e2ee_shared_key(my_priv_key, u["pubkey"])
                    except Exception:
                        pass

        elif ptype == "TYPING":
            if packet.get("is_typing", False):
                print_message(f"{DIM}{GRAY}* {packet.get('sender')} is typing...{RESET}")

        elif ptype == "ROOM_JOINED":
            joined_room = packet.get("room")
            current_room = joined_room
            my_rooms.add(joined_room)
            print_message(f"{GREEN}Switched to room {BOLD}{current_room}{RESET}")

        elif ptype == "PING":
            safe_send_packet({"type": "PONG"})

        elif ptype in ("FILE_START", "PFILE_START"):
            handle_incoming_file_start(packet)

        elif ptype == "FILE_CHUNK":
            handle_incoming_file_chunk(packet)

        elif ptype == "FILE_END":
            handle_incoming_file_end(packet)


def print_help():
    help_text = f"""
{BOLD}{CYAN}=== SECURE LAN CHAT (v4.5) COMMAND REFERENCE ==={RESET}
  {BOLD}<text>{RESET}                            Send message to active room ({CYAN}{current_room}{RESET})
  {BOLD}/msg <user> <text>{RESET}                Send Zero-Knowledge E2EE private message to @user
  {BOLD}/file <path>{RESET}                      Stream file upload to current room
  {BOLD}/fileto <user> <path>{RESET}             Send Zero-Knowledge E2EE private file to @user
  {BOLD}/voice [sec]{RESET}                      Record & send Voice Note to room (default: 5s)
  {BOLD}/voiceto <user> [sec]{RESET}            Send E2EE encrypted Voice Note to @user
  {BOLD}/play <filename/path>{RESET}            Play a downloaded voice note or WAV file
  {BOLD}/join <#room>{RESET}                    Join or switch to a chat room (#general, #dev, #random)
  {BOLD}/leave <#room>{RESET}                   Leave a chat room
  {BOLD}/rooms{RESET}                           List active joined rooms
  {BOLD}/status <online|away|busy>{RESET}        Change your presence status
  {BOLD}/list or /users{RESET}                  View online users, statuses, and E2EE readiness
  {BOLD}/whoami{RESET}                          Show your username, key fingerprint & active room
  {BOLD}/clear{RESET}                           Clear terminal screen
  {BOLD}/help{RESET}                            Show this command list
  {BOLD}/quit{RESET}                            Disconnect and exit
"""
    print_message(help_text)


def print_users():
    lines = [f"\n{BOLD}Online Users ({len(online_users)}):{RESET}"]
    for name, data in online_users.items():
        st = data.get("status", "online")
        st_color = GREEN if st == "online" else (YELLOW if st == "away" else RED)
        e2ee_badge = f"{GREEN}[E2EE Ready]{RESET}" if name in e2ee_keys_cache or name == my_username else f"{GRAY}[Standard]{RESET}"
        you_badge = f" {CYAN}(You){RESET}" if name.lower() == my_username.lower() else ""
        rooms_str = ", ".join(data.get("rooms", []))
        lines.append(f"  * {st_color}[{st[0].upper()}]{RESET} {BOLD}{name}{RESET}{you_badge} - {st_color}{st}{RESET} {e2ee_badge} (in {rooms_str})")
    print_message("\n".join(lines) + "\n")


def _parse_voice_duration(parts: list, idx: int) -> int:
    if len(parts) <= idx:
        return 5
    dur_str = parts[idx].strip().lower().rstrip("s")
    return max(1, int(dur_str)) if dur_str.isdigit() else 5


def main():
    global sock, aes_cipher, my_username, current_room, input_buffer

    passphrase = os.environ.get("LANCHAT_KEY", DEFAULT_PASSPHRASE)
    aes_cipher = AESGCM(derive_transport_key(passphrase))

    print("=" * 65)
    print("      SECURE LAN CHAT & FILE TRANSFER - CLIENT v4.5")
    print("=" * 65)

    if len(sys.argv) >= 3:
        server_ip = sys.argv[1]
        server_port = int(sys.argv[2])
    else:
        print("[*] Searching for server via UDP LAN discovery...")
        result = discover_lan_server(DEFAULT_UDP_PORT)
        if result is None:
            print(f"{YELLOW}[!] No server detected via auto-discovery.{RESET}")
            server_ip = input("Enter server IP (default 127.0.0.1): ").strip() or "127.0.0.1"
            while True:
                port_raw = input("Enter server TCP port (default 5050): ").strip() or "5050"
                try:
                    server_port = int(port_raw)
                    break
                except ValueError:
                    print(f"{YELLOW}[!] Invalid port number '{port_raw}'. Please enter an integer.{RESET}")
        else:
            server_ip, server_port = result
            print(f"{GREEN}[OK] Discovered server at {server_ip}:{server_port}{RESET}")

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((server_ip, server_port))
    except Exception as e:
        print(f"{RED}[Error] Could not connect to {server_ip}:{server_port} - {e}{RESET}")
        sys.exit(1)

    while not my_username:
        my_username = input("Choose a username: ").strip()

    if not safe_send_packet({"type": "JOIN", "username": my_username, "pubkey": my_pubkey_hex}):
        print(f"{RED}[Error] Failed to send authentication handshake to server.{RESET}")
        sys.exit(1)

    resp = recv_json_packet(sock, aes_cipher)
    if not resp:
        print(f"{RED}[Error] Server closed connection. Check passphrase or network.{RESET}")
        sys.exit(1)

    if resp.get("type") == "ERR":
        print(f"{RED}[Join Rejected] {resp.get('content', 'Failed to join chat.')}{RESET}")
        sys.exit(1)

    threading.Thread(target=receiver_loop, daemon=True).start()

    time.sleep(0.3)
    print_help()
    render_prompt()

    try:
        while True:
            line = sys.stdin.readline()
            if not line:
                break
            text = line.rstrip("\r\n").strip()
            input_buffer = ""

            if not text:
                render_prompt()
                continue

            if text == "/quit":
                break
            elif text == "/help":
                print_help()
            elif text == "/clear":
                os.system("cls" if os.name == "nt" else "clear")
                render_prompt()
            elif text in ("/list", "/users"):
                print_users()
            elif text == "/rooms":
                print_message(f"Active rooms: {', '.join(sorted(my_rooms))} (Current: {BOLD}{current_room}{RESET})")
            elif text == "/whoami":
                print_message(f"User: {BOLD}{my_username}{RESET} | Current Room: {CYAN}{current_room}{RESET} | E2EE Key: {my_pubkey_hex[:16]}...")
            elif text.startswith("/status "):
                st = text.split(" ", 1)[1].strip().lower()
                if st in ("online", "away", "busy"):
                    safe_send_packet({"type": "STATUS", "status": st})
                    print_message(f"Status set to {BOLD}{st}{RESET}")
                else:
                    print_message(f"{YELLOW}Usage: /status <online|away|busy>{RESET}")
            elif text.startswith("/join "):
                r = text.split(" ", 1)[1].strip()
                if not r.startswith("#"):
                    r = "#" + r
                safe_send_packet({"type": "ROOM_JOIN", "room": r})
            elif text.startswith("/leave "):
                r = text.split(" ", 1)[1].strip()
                if not r.startswith("#"):
                    r = "#" + r
                if r == "#general":
                    print_message(f"{YELLOW}Cannot leave #general room.{RESET}")
                else:
                    safe_send_packet({"type": "ROOM_LEAVE", "room": r})
                    my_rooms.discard(r)
                    if current_room == r:
                        current_room = "#general"
                    print_message(f"Left {r}, switched to {current_room}")
            elif text.startswith("/msg "):
                try:
                    _, target, msg = text.split(" ", 2)
                except ValueError:
                    print_message(f"{YELLOW}Usage: /msg <username> <message>{RESET}")
                    continue
                matched_target = resolve_online_user(target)
                if not matched_target:
                    continue
                shared_key = get_e2ee_shared_key(matched_target)
                if not shared_key:
                    print_message(f"{RED}[Error] User '{matched_target}' has no E2EE public key ready.{RESET}")
                    continue
                safe_send_packet({"type": "PMSG", "target": matched_target, "content": e2ee_encrypt_payload(shared_key, msg)})
                print_message(f"{GRAY}[{ts()}]{RESET} {MAGENTA}[E2EE Direct to @{matched_target}]{RESET} {msg}")
            elif text.startswith("/fileto "):
                try:
                    _, target, path = text.split(" ", 2)
                except ValueError:
                    print_message(f"{YELLOW}Usage: /fileto <username> <filepath>{RESET}")
                    continue
                threading.Thread(target=send_file_stream, args=(path, target, False), daemon=True).start()
            elif text.startswith("/file "):
                threading.Thread(target=send_file_stream, args=(text[6:].strip(), None, False), daemon=True).start()
            elif text.startswith("/voiceto "):
                parts = text.split(" ")
                target = parts[1] if len(parts) > 1 else ""
                if not target:
                    print_message(f"{YELLOW}Usage: /voiceto <username> [seconds]{RESET}")
                    continue
                threading.Thread(target=record_and_send_voice, args=(target, _parse_voice_duration(parts, 2)), daemon=True).start()
            elif text.startswith("/voice"):
                parts = text.split(" ")
                threading.Thread(target=record_and_send_voice, args=(None, _parse_voice_duration(parts, 1)), daemon=True).start()
            elif text.startswith("/play "):
                f_name = text[6:].strip()
                target_p = f_name
                if not os.path.exists(target_p):
                    dl_p = os.path.join(DOWNLOADS_DIR, f_name)
                    vn_p = os.path.join("voice_notes", f_name)
                    target_p = dl_p if os.path.exists(dl_p) else vn_p
                if os.path.exists(target_p):
                    print_message(f"{GRAY}[{ts()}]{RESET} {BLUE}▶ Playing audio '{os.path.basename(target_p)}'...{RESET}")
                    play_audio_file(target_p)
                else:
                    print_message(f"{RED}[Error] Audio file not found: '{f_name}'{RESET}")
            else:
                safe_send_packet({"type": "ROOM_MSG", "room": current_room, "content": text})
                print_message(f"{GRAY}[{ts()}]{RESET} {CYAN}[{current_room}]{RESET} {BOLD}{my_username}{RESET}: {text}")

            render_prompt()

    except KeyboardInterrupt:
        print("\nExiting...")
    finally:
        if sock:
            try:
                sock.close()
            except OSError:
                pass


if __name__ == "__main__":
    main()
