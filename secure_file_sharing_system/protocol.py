"""
Shared protocol framing and SHA-256 checksum utilities for Secure Local File-Sharing System.
"""

import hashlib
import json
from typing import Dict, Any, Optional, Tuple

CHUNK_SIZE = 64 * 1024


def compute_file_checksum(filepath: str) -> Tuple[str, int]:
    hasher = hashlib.sha256()
    size = 0
    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
            size += len(chunk)
    return hasher.hexdigest(), size


def send_msg(conn, data: Dict[str, Any]) -> bool:
    try:
        payload = json.dumps(data).encode("utf-8")
        conn.sendall(len(payload).to_bytes(4, "big") + payload)
        return True
    except Exception:
        return False


def recv_msg(conn) -> Optional[Dict[str, Any]]:
    try:
        raw_hdr = conn.recv(4)
        if not raw_hdr or len(raw_hdr) < 4:
            return None
        length = int.from_bytes(raw_hdr, "big")
        buf = bytearray()
        while len(buf) < length:
            chunk = conn.recv(min(4096, length - len(buf)))
            if not chunk:
                return None
            buf.extend(chunk)
        return json.loads(buf.decode("utf-8"))
    except Exception:
        return None
