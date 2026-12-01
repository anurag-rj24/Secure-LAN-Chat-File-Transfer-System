"""
Secure Local File-Sharing System - Client
"""

import os
import sys
import socket
import hashlib
import base64
from typing import Optional

from protocol import CHUNK_SIZE, compute_file_checksum, send_msg, recv_msg

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 6500
DOWNLOADS_DIR = "client_downloads"


class FileShareClient:
    def __init__(self, host: str = SERVER_HOST, port: int = SERVER_PORT):
        self.host = host
        self.port = port
        self.sock: Optional[socket.socket] = None
        self.token: Optional[str] = None
        self.username: Optional[str] = None
        os.makedirs(DOWNLOADS_DIR, exist_ok=True)

    def connect(self) -> bool:
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.host, self.port))
            return True
        except Exception as e:
            print(f"[Error] Could not connect to server at {self.host}:{self.port} - {e}")
            return False

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None

    def register(self, username: str, password: str):
        send_msg(self.sock, {"action": "REGISTER", "username": username, "password": password})
        resp = recv_msg(self.sock)
        if resp and resp.get("status") == "OK":
            print(f"[OK] {resp.get('msg')}")
        else:
            print(f"[ERROR] {resp.get('msg') if resp else 'No response'}")

    def login(self, username: str, password: str) -> bool:
        send_msg(self.sock, {"action": "LOGIN", "username": username, "password": password})
        resp = recv_msg(self.sock)
        if resp and resp.get("status") == "OK":
            self.token = resp.get("token")
            self.username = username
            print(f"[AUTHENTICATED] Welcome, {username}!")
            return True
        print(f"[AUTH FAILED] {resp.get('msg') if resp else 'No response'}")
        return False

    def list_files(self):
        send_msg(self.sock, {"action": "LIST", "token": self.token})
        resp = recv_msg(self.sock)
        if not resp or resp.get("status") != "OK":
            print(f"[ERROR] {resp.get('msg') if resp else 'Failed to list files'}")
            return

        files = resp.get("files", [])
        print("\n" + "=" * 80)
        print(f"{'Filename':<30} {'Size (Bytes)':<15} {'SHA-256 Checksum':<35}")
        print("=" * 80)
        if not files:
            print("  (No files currently stored on server)")
        for f in files:
            print(f"{f['filename']:<30} {f['size']:<15} {f['checksum']}")
        print("=" * 80 + "\n")

    def upload(self, filepath: str, simulate_corruption: bool = False):
        if not os.path.isfile(filepath):
            print(f"[Error] File not found: '{filepath}'")
            return

        filename = os.path.basename(filepath)
        checksum, filesize = compute_file_checksum(filepath)
        print(f"[*] Pre-Upload SHA-256 Checksum: {checksum}")

        send_checksum = checksum
        if simulate_corruption:
            print("[!] SIMULATING CORRUPTION: Sending deliberately mismatched checksum...")
            send_checksum = "0000000000000000" + checksum[16:]

        send_msg(
            self.sock,
            {
                "action": "UPLOAD_START",
                "token": self.token,
                "filename": filename,
                "filesize": filesize,
                "checksum": send_checksum,
            },
        )
        resp = recv_msg(self.sock)
        if not resp or resp.get("status") != "OK":
            print(f"[Upload Error] {resp.get('msg') if resp else 'No response'}")
            return

        upload_id = resp.get("upload_id")
        print(f"[*] Uploading '{filename}' ({filesize} bytes)...")
        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                send_msg(
                    self.sock,
                    {
                        "action": "UPLOAD_CHUNK",
                        "token": self.token,
                        "upload_id": upload_id,
                        "data": base64.b64encode(chunk).decode("ascii"),
                    },
                )
                chunk_resp = recv_msg(self.sock)
                if not chunk_resp or chunk_resp.get("status") != "OK":
                    print("[Error] Chunk transmission failed.")
                    return

        send_msg(self.sock, {"action": "UPLOAD_FINISH", "token": self.token, "upload_id": upload_id})
        final_resp = recv_msg(self.sock)

        if final_resp and final_resp.get("status") == "OK":
            print(f"[VERIFIED & STORED] {final_resp.get('msg')}")
        elif final_resp and final_resp.get("status") == "CORRUPT":
            print(f"[CORRUPTION DETECTED BY SERVER]\n  {final_resp.get('msg')}")
            print("  The corrupted file was safely rejected and discarded by the server.")
        else:
            print(f"[Upload Failed] {final_resp.get('msg') if final_resp else 'No response'}")

    def download(self, filename: str):
        send_msg(self.sock, {"action": "DOWNLOAD", "token": self.token, "filename": filename})
        resp = recv_msg(self.sock)
        if not resp or resp.get("status") != "OK":
            print(f"[Download Error] {resp.get('msg') if resp else 'File not available'}")
            return

        expected_checksum = resp.get("checksum")
        filesize = resp.get("filesize")
        dest_path = os.path.join(DOWNLOADS_DIR, filename)

        print(f"[*] Downloading '{filename}' ({filesize} bytes)...")
        print(f"[*] Expected SHA-256 Checksum: {expected_checksum}")

        hasher = hashlib.sha256()
        with open(dest_path, "wb") as f_out:
            while True:
                chunk_msg = recv_msg(self.sock)
                if not chunk_msg or chunk_msg.get("action") == "END":
                    break
                if chunk_msg.get("action") == "CHUNK":
                    chunk_bytes = base64.b64decode(chunk_msg.get("data", "").encode("ascii"))
                    f_out.write(chunk_bytes)
                    hasher.update(chunk_bytes)

        actual_checksum = hasher.hexdigest().lower()
        if actual_checksum == expected_checksum.lower():
            print(f"[DOWNLOAD VERIFIED] SHA-256 Checksum Matched: {actual_checksum}")
            print(f"[OK] File successfully saved to: {dest_path}")
        else:
            if os.path.exists(dest_path):
                os.remove(dest_path)
            print("[CORRUPTION DETECTED] Downloaded file checksum does not match server checksum!")
            print(f"  Expected: {expected_checksum}")
            print(f"  Actual  : {actual_checksum}")
            print("  Discarded corrupted download.")

    def view_logs(self):
        send_msg(self.sock, {"action": "LOGS", "token": self.token})
        resp = recv_msg(self.sock)
        if not resp or resp.get("status") != "OK":
            print(f"[Error] {resp.get('msg') if resp else 'Failed to load logs'}")
            return

        print("\n" + "=" * 90)
        print("                           SERVER ACTIVITY AUDIT LOG")
        print("=" * 90)
        for line in resp.get("logs", []):
            print(line.rstrip())
        print("=" * 90 + "\n")


def print_help():
    print(
        """
Available Commands:
  register <user> <pass>        Register a new user account
  login <user> <pass>           Authenticate user and start session
  list                          List stored files and their SHA-256 checksums
  upload <filepath>             Upload file with SHA-256 checksum verification
  upload-corrupt <filepath>     [DEMO] Upload file simulating corruption to test rejection
  download <filename>           Download file and verify SHA-256 checksum integrity
  logs                          View activity log entries
  help                          Show this command list
  quit / exit                   Exit the program
"""
    )


def main():
    client = FileShareClient()
    if not client.connect():
        sys.exit(1)

    print("=" * 65)
    print("        SECURE LOCAL FILE-SHARING SYSTEM - CLIENT")
    print("=" * 65)
    print("Type 'help' for available commands.\n")

    try:
        while True:
            u_prompt = client.username if client.username else "Unauthenticated"
            cmd_line = input(f"[{u_prompt}] > ").strip()
            if not cmd_line:
                continue

            parts = cmd_line.split()
            cmd = parts[0].lower()

            if cmd in ("exit", "quit"):
                break
            elif cmd == "help":
                print_help()
            elif cmd == "register":
                if len(parts) < 3:
                    print("Usage: register <username> <password>")
                else:
                    client.register(parts[1], parts[2])
            elif cmd == "login":
                if len(parts) < 3:
                    print("Usage: login <username> <password>")
                else:
                    client.login(parts[1], parts[2])
            elif not client.token:
                if cmd in ("list", "upload", "upload-corrupt", "download", "logs"):
                    print("[!] Please login first: login <user> <password>")
                else:
                    print(f"Unknown command: '{cmd}'. Type 'help' for list.")
            elif cmd == "list":
                client.list_files()
            elif cmd in ("upload", "upload-corrupt"):
                if len(parts) < 2:
                    print(f"Usage: {cmd} <path/to/file>")
                else:
                    client.upload(parts[1], simulate_corruption=(cmd == "upload-corrupt"))
            elif cmd == "download":
                if len(parts) < 2:
                    print("Usage: download <filename>")
                else:
                    client.download(parts[1])
            elif cmd == "logs":
                client.view_logs()
            else:
                print(f"Unknown command: '{cmd}'. Type 'help' for list.")

    except (KeyboardInterrupt, EOFError):
        print("\nExiting...")
    finally:
        client.close()


if __name__ == "__main__":
    main()
