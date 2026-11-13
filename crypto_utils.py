"""
Secure LAN Chat & File Transfer - Cryptography & Protocol Utilities
Provides:
- AES-256-GCM Transport Encryption (framing over sockets)
- X25519 ECDH End-to-End Encryption (E2EE) for private messages and files
- PBKDF2-HMAC-SHA256 Key Derivation & HKDF session keys
- Streaming SHA-256 integrity verification & path sanitization
- UDP LAN server auto-discovery & Windows WinMM audio capture/playback
"""

import os
import json
import base64
import hashlib
import socket
import threading
import datetime
from typing import Optional, Tuple, Dict, Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

DEFAULT_SALT = b"lan-chat-fixed-salt-v2"
E2EE_SALT = b"lan-chat-e2ee-salt-v2"
DEFAULT_PASSPHRASE = "SecureLANChat2026"
DEFAULT_TCP_PORT = 5050
DEFAULT_UDP_PORT = 5051
UDP_DISCOVER_MSG = b"LANCHAT_DISCOVER"
CHUNK_SIZE = 64 * 1024
HISTORY_FILE = "chat_history.txt"
history_file_lock = threading.Lock()


def derive_transport_key(passphrase: str, salt: bytes = DEFAULT_SALT) -> bytes:
    """Derive 256-bit AES key from a passphrase using PBKDF2-HMAC-SHA256."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=200_000,
    )
    return kdf.derive(passphrase.encode("utf-8"))


def generate_ecdh_keypair() -> Tuple[x25519.X25519PrivateKey, str]:
    """Generate an X25519 private key and return (private_key, public_key_hex)."""
    priv_key = x25519.X25519PrivateKey.generate()
    pub_bytes = priv_key.public_key().public_bytes(
        encoding=Encoding.Raw,
        format=PublicFormat.Raw,
    )
    return priv_key, pub_bytes.hex()


def derive_e2ee_shared_key(my_private_key: x25519.X25519PrivateKey, peer_public_key_hex: str) -> bytes:
    """Perform ECDH key exchange and derive a 256-bit symmetric key using HKDF."""
    peer_pub_key = x25519.X25519PublicKey.from_public_bytes(bytes.fromhex(peer_public_key_hex))
    raw_shared_secret = my_private_key.exchange(peer_pub_key)
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=E2EE_SALT,
        info=b"lan-chat-e2ee-session-key",
    )
    return hkdf.derive(raw_shared_secret)


def resolve_peer_e2ee_key(
    my_priv_key: x25519.X25519PrivateKey,
    my_pubkey_hex: str,
    my_username: str,
    online_users: Dict[str, Dict[str, Any]],
    keys_cache: Dict[str, bytes],
    target_user: str,
    sender_pubkey: Optional[str] = None,
) -> Optional[bytes]:
    """Resolve and cache an E2EE shared key from packet pubkey, loopback, cache, or user list."""
    if sender_pubkey:
        try:
            shared = derive_e2ee_shared_key(my_priv_key, sender_pubkey)
            if target_user:
                keys_cache[target_user] = shared
            return shared
        except Exception:
            pass

    if not target_user:
        return None

    target_clean = target_user.lstrip("@").strip()
    if target_clean.lower() == my_username.lower():
        try:
            return derive_e2ee_shared_key(my_priv_key, my_pubkey_hex)
        except Exception:
            return None

    for name, key in keys_cache.items():
        if name.lower() == target_clean.lower():
            return key

    for name, user_info in online_users.items():
        if name.lower() == target_clean.lower() and user_info.get("pubkey"):
            try:
                shared = derive_e2ee_shared_key(my_priv_key, user_info["pubkey"])
                keys_cache[name] = shared
                return shared
            except Exception:
                return None
    return None


def e2ee_encrypt_bytes(shared_key: bytes, data: bytes) -> bytes:
    """Encrypt raw bytes using E2EE key."""
    nonce = os.urandom(12)
    return nonce + AESGCM(shared_key).encrypt(nonce, data, None)


def e2ee_decrypt_bytes(shared_key: bytes, encrypted_data: bytes) -> Optional[bytes]:
    """Decrypt raw bytes using E2EE key."""
    try:
        nonce, ct = encrypted_data[:12], encrypted_data[12:]
        return AESGCM(shared_key).decrypt(nonce, ct, None)
    except Exception:
        return None


def e2ee_encrypt_payload(shared_key: bytes, plaintext: str) -> str:
    """Encrypt a private text message with the peer's E2EE key."""
    return base64.b64encode(e2ee_encrypt_bytes(shared_key, plaintext.encode("utf-8"))).decode("ascii")


def e2ee_decrypt_payload(shared_key: bytes, b64_ciphertext: str) -> Optional[str]:
    """Decrypt an E2EE encrypted text message."""
    try:
        raw = base64.b64decode(b64_ciphertext.encode("ascii"))
    except Exception:
        return None
    pt = e2ee_decrypt_bytes(shared_key, raw)
    return pt.decode("utf-8", errors="replace") if pt is not None else None


def recv_exact(conn, n: int) -> Optional[bytes]:
    """Receive exactly n bytes from a socket, or return None on disconnect."""
    data = bytearray()
    while len(data) < n:
        try:
            chunk = conn.recv(min(4096, n - len(data)))
        except (OSError, ConnectionResetError):
            return None
        if not chunk:
            return None
        data.extend(chunk)
    return bytes(data)


def send_encrypted_frame(conn, plaintext_bytes: bytes, aesgcm_cipher: AESGCM) -> bool:
    """Encrypt and send a framed payload: [4-byte length][12-byte nonce][ciphertext + tag]."""
    try:
        nonce = os.urandom(12)
        payload = nonce + aesgcm_cipher.encrypt(nonce, plaintext_bytes, None)
        conn.sendall(len(payload).to_bytes(4, "big") + payload)
        return True
    except (OSError, BrokenPipeError, ConnectionResetError):
        return False


def recv_encrypted_frame(conn, aesgcm_cipher: AESGCM) -> Optional[bytes]:
    """Receive and decrypt a single frame from the socket."""
    hdr = recv_exact(conn, 4)
    if hdr is None:
        return None
    length = int.from_bytes(hdr, "big")
    if length <= 12 or length > 50 * 1024 * 1024:
        return None
    payload = recv_exact(conn, length)
    if payload is None:
        return None
    try:
        return aesgcm_cipher.decrypt(payload[:12], payload[12:], None)
    except Exception:
        return None


def send_json_packet(conn, packet_dict: Dict[str, Any], aesgcm_cipher: AESGCM) -> bool:
    """Send a dictionary as an encrypted JSON frame."""
    data = json.dumps(packet_dict, ensure_ascii=False).encode("utf-8")
    return send_encrypted_frame(conn, data, aesgcm_cipher)


def recv_json_packet(conn, aesgcm_cipher: AESGCM) -> Optional[Dict[str, Any]]:
    """Receive and parse an encrypted JSON frame into a dictionary."""
    data = recv_encrypted_frame(conn, aesgcm_cipher)
    if data is None:
        return None
    try:
        return json.loads(data.decode("utf-8"))
    except Exception:
        return None


def discover_lan_server(udp_port: int = DEFAULT_UDP_PORT, timeout: float = 3.0) -> Optional[Tuple[str, int]]:
    """Broadcast a UDP LAN discovery query and return (server_ip, tcp_port) if found."""
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    udp_sock.settimeout(timeout)
    try:
        udp_sock.sendto(UDP_DISCOVER_MSG, ("255.255.255.255", udp_port))
        data, addr = udp_sock.recvfrom(1024)
        text = data.decode("utf-8", errors="replace")
        if text.startswith("LANCHAT_SERVER:"):
            return addr[0], int(text.split(":")[1])
    except (socket.timeout, OSError, ValueError):
        return None
    finally:
        udp_sock.close()
    return None


def sanitize_filename(filename: str) -> str:
    """Prevent directory traversal and invalid filename characters."""
    base = os.path.basename(filename).strip()
    base = base.replace("\\", "_").replace("/", "_").replace("..", "_")
    return base or "downloaded_file"


def get_unique_filepath(directory: str, filename: str) -> str:
    """Return a unique filepath in the directory, appending (1), (2), etc. if needed."""
    os.makedirs(directory, exist_ok=True)
    clean_name = sanitize_filename(filename)
    target = os.path.join(directory, clean_name)
    if not os.path.exists(target):
        return target
    name, ext = os.path.splitext(clean_name)
    counter = 1
    while True:
        candidate = os.path.join(directory, f"{name} ({counter}){ext}")
        if not os.path.exists(candidate):
            return candidate
        counter += 1


def compute_file_sha256(filepath: str) -> Tuple[str, int]:
    """Compute SHA-256 and size of a file using streaming chunks."""
    hasher = hashlib.sha256()
    total_size = 0
    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
            total_size += len(chunk)
    return hasher.hexdigest(), total_size


def format_size(bytes_num: int) -> str:
    """Format a byte count into human-readable units."""
    if bytes_num < 1024:
        return f"{bytes_num} B"
    num = float(bytes_num)
    for unit in ("KB", "MB", "GB"):
        num /= 1024.0
        if num < 1024.0:
            return f"{num:.1f} {unit}"
    return f"{num:.1f} TB"


def open_path_in_os(path: str) -> bool:
    """Open a file or folder in the operating system's default handler."""
    if not os.path.exists(path):
        return False
    abs_path = os.path.abspath(path)
    if os.name == "nt":
        os.startfile(abs_path)
    else:
        os.system(f"xdg-open '{abs_path}'")
    return True


def _try_mci_record(mci, alias: str, extra_settings: Tuple[str, ...]) -> bool:
    mci(f"close {alias}", None, 0, None)
    if mci(f"open new type waveaudio alias {alias}", None, 0, None) != 0:
        return False
    mci(f"set {alias} time format ms", None, 0, None)
    for setting in extra_settings:
        mci(f"set {alias} {setting}", None, 0, None)
    return mci(f"record {alias}", None, 0, None) == 0


def start_voice_recording(alias: str = "lanchat_rec") -> bool:
    """Start microphone audio recording."""
    try:
        import ctypes
        if hasattr(ctypes, "windll") and hasattr(ctypes.windll, "winmm"):
            mci = ctypes.windll.winmm.mciSendStringW
            pcm_16k = ("bitspersample 16", "channels 1", "samplespersec 16000", "alignment 2")
            return _try_mci_record(mci, alias, pcm_16k) or _try_mci_record(mci, alias, ())
    except Exception:
        pass
    return False


def stop_voice_recording(output_wav_path: str, alias: str = "lanchat_rec") -> bool:
    """Stop microphone audio recording and save to WAV file."""
    try:
        import ctypes
        if hasattr(ctypes, "windll") and hasattr(ctypes.windll, "winmm"):
            mci = ctypes.windll.winmm.mciSendStringW
            os.makedirs(os.path.dirname(os.path.abspath(output_wav_path)), exist_ok=True)
            mci(f"stop {alias}", None, 0, None)
            rc = mci(f"save {alias} \"{output_wav_path}\"", None, 0, None)
            mci(f"close {alias}", None, 0, None)
            return rc == 0 and os.path.isfile(output_wav_path) and os.path.getsize(output_wav_path) > 44
    except Exception:
        pass
    return False


def play_audio_file(wav_path: str) -> bool:
    """Play a WAV audio file asynchronously."""
    try:
        if os.path.exists(wav_path):
            import winsound
            winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            return True
    except Exception:
        pass
    return False


def log_chat_history_to_file(entry: str, filepath: str = HISTORY_FILE):
    """Append a timestamped message or event to chat_history.txt."""
    try:
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with history_file_lock:
            with open(filepath, "a", encoding="utf-8") as f:
                f.write(f"[{ts}] {entry}\n")
    except Exception:
        pass
