"""
Secure Local File-Sharing System - Server
"""

import os
import socket
import threading
import hashlib
import json
import base64
import datetime
from typing import Dict, Any

from protocol import CHUNK_SIZE, compute_file_checksum, send_msg, recv_msg

HOST = "0.0.0.0"
PORT = 6500
STORAGE_DIR = "shared_files"
ACTIVITY_LOG = "activity_log.txt"
USER_CREDENTIALS_FILE = "users.json"

active_tokens: Dict[str, str] = {}
users_lock = threading.Lock()
log_lock = threading.Lock()
upload_sessions_lock = threading.Lock()
active_uploads: Dict[str, Dict[str, Any]] = {}


def log_activity(username: str, action: str, details: str, status: str = "SUCCESS"):
    """Write an entry to the activity log."""
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{ts}] [{status:9s}] User: {username:<12s} Action: {action:<14s} Details: {details}\n"
    print(entry.strip())
    with log_lock:
        with open(ACTIVITY_LOG, "a", encoding="utf-8") as f:
            f.write(entry)


def load_users() -> Dict[str, str]:
    if not os.path.exists(USER_CREDENTIALS_FILE):
        return {}
    try:
        with open(USER_CREDENTIALS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_users(users: Dict[str, str]):
    with open(USER_CREDENTIALS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)


def hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def handle_client(conn, addr):
    session_token = None
    try:
        while True:
            req = recv_msg(conn)
            if not req:
                break

            action = req.get("action")

            if action == "REGISTER":
                uname = req.get("username", "").strip()
                pw = req.get("password", "")
                if not uname or not pw:
                    send_msg(conn, {"status": "ERR", "msg": "Invalid username or password."})
                    continue

                with users_lock:
                    users = load_users()
                    if uname in users:
                        send_msg(conn, {"status": "ERR", "msg": "Username already exists."})
                        log_activity(uname, "REGISTER", "Registration failed: username taken", "FAILED")
                    else:
                        users[uname] = hash_pw(pw)
                        save_users(users)
                        send_msg(conn, {"status": "OK", "msg": "Registered successfully."})
                        log_activity(uname, "REGISTER", "New user registered")

            elif action == "LOGIN":
                uname = req.get("username", "").strip()
                pw = req.get("password", "")
                with users_lock:
                    expected = load_users().get(uname)

                if expected and expected == hash_pw(pw):
                    token = os.urandom(16).hex()
                    active_tokens[token] = uname
                    session_token = token
                    send_msg(conn, {"status": "OK", "token": token, "msg": "Login authenticated."})
                    log_activity(uname, "LOGIN", "Authenticated successfully")
                else:
                    send_msg(conn, {"status": "ERR", "msg": "Invalid credentials."})
                    log_activity(uname or "Unknown", "LOGIN", "Authentication failed: invalid credentials", "FAILED")

            else:
                token = req.get("token")
                user = active_tokens.get(token)
                if not user:
                    send_msg(conn, {"status": "AUTH_REQUIRED", "msg": "You must be authenticated."})
                    continue

                if action == "LIST":
                    files_info = []
                    for fname in os.listdir(STORAGE_DIR):
                        fpath = os.path.join(STORAGE_DIR, fname)
                        if os.path.isfile(fpath):
                            chk, sz = compute_file_checksum(fpath)
                            files_info.append({"filename": fname, "size": sz, "checksum": chk})
                    send_msg(conn, {"status": "OK", "files": files_info})
                    log_activity(user, "LIST", f"Listed {len(files_info)} shared files")

                elif action == "UPLOAD_START":
                    filename = os.path.basename(req.get("filename", "file")).strip()
                    filesize = int(req.get("filesize", 0))
                    expected_checksum = req.get("checksum", "").lower()
                    upload_id = os.urandom(8).hex()
                    temp_path = os.path.join(STORAGE_DIR, f"{filename}.part")
                    f_obj = open(temp_path, "wb")

                    with upload_sessions_lock:
                        active_uploads[upload_id] = {
                            "f_obj": f_obj,
                            "filename": filename,
                            "temp_path": temp_path,
                            "expected_checksum": expected_checksum,
                            "hasher": hashlib.sha256(),
                            "user": user,
                            "filesize": filesize,
                        }

                    send_msg(conn, {"status": "OK", "upload_id": upload_id})
                    log_activity(user, "UPLOAD_START", f"Starting upload '{filename}' ({filesize} bytes)")

                elif action == "UPLOAD_CHUNK":
                    upload_id = req.get("upload_id")
                    chunk_data = base64.b64decode(req.get("data", "").encode("ascii"))
                    with upload_sessions_lock:
                        up = active_uploads.get(upload_id)
                    if up:
                        up["f_obj"].write(chunk_data)
                        up["hasher"].update(chunk_data)
                        send_msg(conn, {"status": "OK"})
                    else:
                        send_msg(conn, {"status": "ERR", "msg": "Invalid upload session"})

                elif action == "UPLOAD_FINISH":
                    upload_id = req.get("upload_id")
                    with upload_sessions_lock:
                        up = active_uploads.pop(upload_id, None)
                    if not up:
                        send_msg(conn, {"status": "ERR", "msg": "Upload session missing"})
                        continue

                    up["f_obj"].close()
                    actual_checksum = up["hasher"].hexdigest().lower()
                    expected_checksum = up["expected_checksum"]
                    filename = up["filename"]
                    temp_path = up["temp_path"]
                    final_path = os.path.join(STORAGE_DIR, filename)

                    if actual_checksum == expected_checksum:
                        if os.path.exists(final_path):
                            os.remove(final_path)
                        os.rename(temp_path, final_path)
                        send_msg(conn, {
                            "status": "OK",
                            "msg": f"File '{filename}' uploaded and verified successfully.",
                            "checksum": actual_checksum,
                        })
                        log_activity(user, "UPLOAD", f"Uploaded '{filename}' (SHA256: {actual_checksum})", "VERIFIED")
                    else:
                        if os.path.exists(temp_path):
                            os.remove(temp_path)
                        send_msg(conn, {
                            "status": "CORRUPT",
                            "msg": f"Checksum mismatch! Corruption detected on '{filename}'. File discarded.",
                            "expected": expected_checksum,
                            "actual": actual_checksum,
                        })
                        log_activity(
                            user,
                            "UPLOAD",
                            f"CORRUPTION DETECTED for '{filename}'! Expected: {expected_checksum}, Got: {actual_checksum}. Discarded.",
                            "CORRUPTED",
                        )

                elif action == "DOWNLOAD":
                    filename = os.path.basename(req.get("filename", "")).strip()
                    fpath = os.path.join(STORAGE_DIR, filename)
                    if not os.path.isfile(fpath):
                        send_msg(conn, {"status": "ERR", "msg": f"File '{filename}' not found on server."})
                        log_activity(user, "DOWNLOAD", f"File '{filename}' not found", "FAILED")
                        continue

                    checksum, filesize = compute_file_checksum(fpath)
                    send_msg(conn, {"status": "OK", "filename": filename, "filesize": filesize, "checksum": checksum})
                    log_activity(user, "DOWNLOAD_START", f"Streaming '{filename}' ({filesize} bytes, SHA256: {checksum})")

                    with open(fpath, "rb") as f:
                        while True:
                            chunk = f.read(CHUNK_SIZE)
                            if not chunk:
                                break
                            send_msg(conn, {"action": "CHUNK", "data": base64.b64encode(chunk).decode("ascii")})

                    send_msg(conn, {"action": "END"})
                    log_activity(user, "DOWNLOAD", f"Finished downloading '{filename}'", "VERIFIED")

                elif action == "LOGS":
                    if os.path.exists(ACTIVITY_LOG):
                        with open(ACTIVITY_LOG, "r", encoding="utf-8") as f:
                            lines = f.readlines()
                        send_msg(conn, {"status": "OK", "logs": lines[-50:]})
                    else:
                        send_msg(conn, {"status": "OK", "logs": ["No activity logged yet.\n"]})

                elif action == "LOGOUT":
                    active_tokens.pop(token, None)
                    send_msg(conn, {"status": "OK", "msg": "Logged out."})
                    log_activity(user, "LOGOUT", "User logged out")
                    break
    finally:
        if session_token:
            active_tokens.pop(session_token, None)
        conn.close()


def main():
    os.makedirs(STORAGE_DIR, exist_ok=True)
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((HOST, PORT))
    server_sock.listen(20)

    print("=" * 65)
    print("        SECURE LOCAL FILE-SHARING SYSTEM - SERVER")
    print("=" * 65)
    print(f" [+] Listening Address : {HOST}:{PORT}")
    print(f" [+] Storage Directory : ./{STORAGE_DIR}/")
    print(f" [+] Activity Log File : ./{ACTIVITY_LOG}")
    print(" [+] Checksum Engine   : SHA-256 (Corruption Detection)")
    print("=" * 65)
    print("Server ready for authenticated transfers.\n")

    try:
        while True:
            conn, addr = server_sock.accept()
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
    except KeyboardInterrupt:
        print("\nServer shutting down.")
    finally:
        server_sock.close()


if __name__ == "__main__":
    main()
