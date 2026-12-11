# Secure LAN Chat & File Transfer — Encrypted Local Communication Suite

A high-performance, local area network (LAN) communication and file-transfer suite built with **Python, Tkinter, Raw TCP/UDP Sockets, SQLite, and AES-256-GCM / X25519 Cryptography**. It unifies multi-channel room chat, zero-knowledge end-to-end encrypted direct messaging, multiplexed streaming file transfers, and voice notes without external server or internet dependencies.

---

## Project Overview (For Non-Technical Readers)

Teams, classrooms, and labs operating on a local network often rely on external cloud messengers or unencrypted file shares that expose sensitive traffic, stall on large binary transfers, or require manual IP configuration. Secure LAN Chat & File Transfer replaces those fragmented tools with a self-contained, encrypted local suite tailored to four core workflows:

- **Channel Chat Users** communicate in real time across shared rooms (`#general`, `#dev`, `#random`, or custom rooms via `/join`), complete with live user presence (`Online`, `Away`, `Busy`), typing indicators, unread message counters, and replayed room history.
- **Private Messaging (E2EE) Users** exchange 1-to-1 Direct Messages and private files protected by X25519 Elliptic-Curve Diffie-Hellman (ECDH) key exchange so the relay server acts purely as a zero-knowledge forwarder and cannot decrypt private payloads.
- **File & Voice Note Senders** stream files of any size directly from disk in 64 KB chunks with live progress meters, transfer history audit logs, SHA-256 integrity verification, and inline WAV microphone voice note recording and playback.
- **Network & System Administrators** run a zero-configuration LAN relay server featuring automatic UDP subnet discovery, a 15-second heartbeat watchdog for dead-client pruning, SQLite persistence (`lan_chat.db`), and human-readable text logs (`chat_history.txt`).

---

## Architecture (For Technical Reviewers)

The suite follows a **Modular Zero-Knowledge Relay & Client Architecture** separating cryptographic primitives, socket framing, relay routing, database persistence, and dual presentation clients:

1. **Cryptographic, Discovery & Utility Engine (`crypto_utils.py`)**: Implements PBKDF2-HMAC-SHA256 transport key derivation (200,000 iterations), AES-256-GCM length-prefixed framing (`[4-byte length][12-byte nonce][ciphertext + tag]`), X25519 ECDH + HKDF session key derivation, UDP LAN discovery (`discover_lan_server`), streaming 64 KB SHA-256 hashing (`compute_file_sha256`), directory-traversal sanitization (`sanitize_filename`), Windows WinMM voice capture/playback, and thread-safe transcript logging (`log_chat_history_to_file`).
2. **Zero-Knowledge Relay Server (`server.py`)**: Multi-threaded TCP listener (default port `5050`), UDP broadcast discovery responder (port `5051`), X25519 public key directory, room and DM packet router, heartbeat watchdog (`heartbeat_watchdog`), and SQLite storage (`lan_chat.db`).
3. **Desktop GUI Client (`gui_client.py`)**: Dark-themed Tkinter desktop application (`SecureChatGUI`) featuring isolated room/DM tabs, unread badges, cross-tab incoming DM quick-switch banners, inline voice note players, file transfer progress bar, and a `Treeview` transfer audit modal.
4. **Asynchronous CLI Client (`client.py`)**: Non-blocking terminal client with ANSI mutex prompt redraw (`\r\033[K`), live transfer speed/progress bars, slash-command parser, and UDP auto-discovery.
5. **Standalone File-Sharing Module (`secure_file_sharing_system/`)**: Independent standard-library-only authenticated file upload/download server and client on port `6500` (`server.py`, `client.py`, `protocol.py`) with SHA-256 corruption detection and `activity_log.txt` auditing.

### Directory Structure

```text
Secure-LAN-Chat-File-Transfer-System/
├── crypto_utils.py                 # AES-256-GCM framing, X25519 ECDH, HKDF, UDP discovery, WinMM audio
├── server.py                       # Multi-threaded TCP relay, UDP discovery & SQLite persistence
├── gui_client.py                   # Dark-themed Tkinter desktop GUI with E2EE DMs & voice notes
├── client.py                       # Asynchronous ANSI CLI client with slash commands
├── requirements.txt                # Python dependency specification (cryptography)
├── README.md                       # Project overview, architecture & screenshots
├── SETUP.md                        # Installation, CLI reference, LAN setup & Wireshark guide
├── .gitignore                      # Excludes databases, logs, downloads, voice notes & venv
├── screenshots/                    # Live GUI & CLI demonstration captures
├── secure_file_sharing_system/     # Standalone authenticated file-sharing module (port 6500)
│   ├── protocol.py                 # Shared framing & SHA-256 checksum helpers
│   ├── server.py                   # Authenticated file server with corruption detection
│   ├── client.py                   # Interactive file-sharing CLI client
│   └── README.md                   # Module-specific documentation
├── build_deck_pptx.py              # Project presentation deck generator
├── generate_presentation.py        # Oral exam manual & slide generator
└── generate_report.py              # Technical project report generator
```

### Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    MESSAGES {
        integer id PK
        text timestamp
        text room
        text sender
        text target
        text content
        integer is_private
    }
    FILE_TRANSFERS {
        integer id PK
        text timestamp
        text sender
        text target
        text room
        text filename
        integer filesize
        text filehash
        text status
    }
    AUDIT_LOGS {
        integer id PK
        text timestamp
        text event
        text details
    }
    CLIENT_SESSION {
        string username
        string pubkey
        string status
        set rooms
        float last_seen
    }

    CLIENT_SESSION ||--o{ MESSAGES : "sends / receives"
    CLIENT_SESSION ||--o{ FILE_TRANSFERS : "streams / verifies"
    CLIENT_SESSION ||--o{ AUDIT_LOGS : "triggers"
```

### Protocol & Encryption Flow Architecture

```mermaid
classDiagram
    class CryptoUtils {
        +derive_transport_key(passphrase)
        +generate_ecdh_keypair()
        +resolve_peer_e2ee_key(...)
        +discover_lan_server(udp_port)
        +send_json_packet(conn, packet, cipher)
        +recv_json_packet(conn, cipher)
        +compute_file_sha256(filepath)
    }
    class LanChatServer {
        +init_database()
        +handle_client(conn, addr, cipher)
        +udp_discovery_responder(udp_port, tcp_port)
        +heartbeat_watchdog(cipher)
        +broadcast_to_room(room, packet, cipher)
    }
    class SecureChatGUI {
        +_do_auto_discover()
        +_do_connect()
        +_send_message()
        +_send_file_worker(filepath, is_voice)
        +_toggle_voice_record()
        +_receiver_thread()
    }
    class LanChatCLI {
        +send_file_stream(filepath, target, is_voice)
        +record_and_send_voice(target, duration)
        +receiver_loop()
    }
    class SQLiteDatabase {
        +lan_chat.db
        +db_log_message()
        +db_log_file_transfer()
        +db_get_room_history()
    }

    LanChatServer --> CryptoUtils : frames & verifies
    LanChatServer --> SQLiteDatabase : persists rooms & transfers
    SecureChatGUI --> CryptoUtils : E2EE, discovery & transport AES-GCM
    LanChatCLI --> CryptoUtils : E2EE, discovery & transport AES-GCM
    SecureChatGUI --> LanChatServer : TCP 5050 / UDP 5051
    LanChatCLI --> LanChatServer : TCP 5050 / UDP 5051
```

---

## Technology Stack

- **Backend & Networking**: Python 3.8+, `socket` (TCP `5050` / UDP `5051`), `threading`
- **Cryptography**: `cryptography>=41.0.0` (`AESGCM` 256-bit transport & payload encryption, `PBKDF2HMAC` SHA-256 with 200k iterations, `X25519` ECDH + `HKDF` E2EE session keys), streaming `hashlib.sha256`
- **Client Interfaces**: `tkinter` / `ttk` dark-themed desktop GUI (`gui_client.py`) and asynchronous ANSI terminal CLI (`client.py`)
- **Persistence & Audit**: SQLite 3 (`lan_chat.db`) for room history and transfer records, plus timestamped flat-file transcripts (`chat_history.txt`)
- **Audio & Inspection**: Native Windows WinMM (`winmm.dll`) & `winsound` for 16 kHz WAV voice notes; Wireshark-inspectable binary framing

---

## Execution & LAN Deployment

Install dependencies and launch the server and clients across machines on the same LAN:

- **1. Install Dependencies & Start the Server**:
  ```powershell
  pip install -r requirements.txt
  python server.py
  ```
  `server.py` initializes `lan_chat.db`, starts the UDP auto-discovery responder on port `5051`, starts the 15-second heartbeat watchdog, and accepts encrypted TCP connections on port `5050`.

- **2. Launch Desktop GUI or CLI Clients**:
  ```powershell
  python gui_client.py
  ```
  Or for the terminal client:
  ```powershell
  python client.py
  ```
  Click **Auto-Discover** in the GUI (or allow automatic UDP discovery in the CLI) to locate the server on the LAN without typing an IP address.

- **3. Standalone File-Sharing Module (Optional)**:
  ```powershell
  cd secure_file_sharing_system
  python server.py
  ```

---

## Screenshots

| Desktop GUI — Channels, Unread Badges & DM Quick-Switch | Desktop GUI — E2EE Direct Voice Note Player |
| :---: | :---: |
| ![GUI General & DM Alerts](./screenshots/gui_general_dm_alerts.jpg) | ![GUI E2EE Voice Note DM](./screenshots/gui_e2ee_voice_dm.png) |

| Desktop GUI — `#dev` & `#random` Multi-Channel Sync | Interactive CLI — Startup & Auto-Discovery |
| :---: | :---: |
| ![GUI Dev Channel](./screenshots/gui_dev_channel.png) | ![CLI Startup & Discovery](./screenshots/cli_startup_discovery.jpg) |

| Interactive CLI — E2EE File Transfer, Voice Notes & Presence | Interactive CLI — Multi-Room Routing & SHA-256 Verification |
| :---: | :---: |
| ![CLI E2EE File & Voice Session](./screenshots/cli_e2ee_file_voice_session.jpg) | ![CLI Rooms, Voice & Whoami](./screenshots/cli_rooms_voice_whoami.jpg) |

---

## Documentation & Setup

- **[Installation, Setup & Wireshark Guide](./SETUP.md)** — Prerequisites, custom ports/passphrases (`LANCHAT_KEY`), firewall rules, standalone file-sharing instructions, and Wireshark packet inspection steps.

### CLI Command & Default Configuration Reference

| Command / Setting | Scope / Default | Description |
| :--- | :--- | :--- |
| `<message>` | Active Room | Broadcast encrypted message to the active room (`#general`, `#dev`, `#random`, etc.) |
| `/msg <user> <message>` | Zero-Knowledge E2EE | Send an X25519 + AES-256-GCM private direct message to `@user` |
| `/file <filepath>` | Active Room | Stream disk-to-disk 64 KB chunks to the active room with SHA-256 verification |
| `/fileto <user> <filepath>` | Zero-Knowledge E2EE | Stream an E2EE-encrypted private file directly to `@user` |
| `/voice [sec]` / `/voiceto <user> [sec]` | Room / E2EE DM | Record microphone WAV audio (default `5s`) and stream it; play via `/play <file>` |
| `/join <#room>` / `/leave <#room>` / `/rooms` | Channels | Join, switch, or leave chat rooms (`#general` stays joined) |
| `/status <online\|away\|busy>` / `/users` / `/whoami` | Presence & Keys | Update live presence, inspect online users, or view your X25519 key fingerprint |
| `TCP 5050` / `UDP 5051` / `LANCHAT_KEY` | Network & Transport | Default chat/file TCP port, UDP discovery port, and transport passphrase (`SecureLANChat2026`) |
