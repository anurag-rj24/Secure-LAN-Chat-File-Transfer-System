# Installation & Setup Guide

This guide covers installing dependencies, configuring environment variables and custom ports, running the Desktop GUI, CLI, and standalone file-sharing module across a LAN, and inspecting encrypted frames in Wireshark.

---

## 1. Prerequisites

- **Python**: 3.8 or higher (`tkinter` included for the desktop GUI)
- **Operating System**: Windows, macOS, or Linux (microphone voice note recording/playback uses native Windows WinMM/WinSound APIs)
- **Dependency**: `cryptography>=41.0.0`

---

## 2. Local Installation

```powershell
git clone https://github.com/Prats1729/Secure-LAN-Chat-and-File-Transfer.git
cd Secure-LAN-Chat-and-File-Transfer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## 3. Configuration & Environment Variables

| Variable / Argument | Default | Description |
| :--- | :--- | :--- |
| `LANCHAT_KEY` | `SecureLANChat2026` | Shared transport passphrase used by `PBKDF2HMAC` (200,000 iterations) to derive the AES-256-GCM transport key. Set the same value on the server and all CLI clients (or enter it in the GUI login screen). |
| `tcp_port` (`sys.argv[1]` on `server.py`) | `5050` | TCP port for multiplexed encrypted chat, presence, and file streams. |
| `udp_port` (`sys.argv[2]` on `server.py`) | `5051` | UDP broadcast port used by clients for zero-config server discovery. |

Example with custom passphrase and ports:

```powershell
$env:LANCHAT_KEY = "MyLabSecret2026"
python server.py 6000 6001
```

Connect a CLI client manually to a specific host and port:

```powershell
$env:LANCHAT_KEY = "MyLabSecret2026"
python client.py 192.168.1.100 6000
```

---

## 4. Running the Suite

### Start the Server
```powershell
python server.py
```

### Start the Desktop GUI Client (Recommended)
```powershell
python gui_client.py
```
- Click **Auto-Discover** to locate the server via UDP broadcast (`255.255.255.255:5051`), or enter the server IP manually.
- Switch between `#general`, `#dev`, `#random`, join custom rooms with **+ Join Room**, or click any online user under **DIRECT MESSAGES (E2EE 🔒)** to open an end-to-end encrypted chat.
- Use **📎 File** to stream files with SHA-256 verification and **🎙️ Voice Note** to record and send WAV voice messages.

### Start the Interactive CLI Client
```powershell
python client.py
```
Full CLI command list:
```text
  <text>                            Send message to active room
  /msg <user> <text>                Send zero-knowledge E2EE private message to @user
  /file <path>                      Stream file upload to current room
  /fileto <user> <path>             Send zero-knowledge E2EE private file to @user
  /voice [sec]                      Record & send Voice Note to room (default: 5s)
  /voiceto <user> [sec]             Send E2EE encrypted Voice Note to @user
  /play <filename/path>             Play a downloaded voice note or WAV file
  /join <#room>                     Join or switch to a chat room
  /leave <#room>                    Leave a chat room
  /rooms                            List active joined rooms
  /status <online|away|busy>        Change your presence status
  /list or /users                   View online users, statuses, and E2EE readiness
  /whoami                           Show your username, key fingerprint & active room
  /clear                            Clear terminal screen
  /help                             Show command list
  /quit                             Disconnect and exit
```

---

## 5. Standalone Authenticated File-Sharing Module

Inside `secure_file_sharing_system/` is a standalone, standard-library-only authenticated file server and CLI client (port `6500`) built for checksum-verified upload/download demos and corruption rejection testing:

```powershell
cd secure_file_sharing_system
python server.py
```
In a second terminal:
```powershell
cd secure_file_sharing_system
python client.py
```
Commands: `register <user> <pass>`, `login <user> <pass>`, `list`, `upload <filepath>`, `upload-corrupt <filepath>`, `download <filename>`, `logs`, `quit`.

---

## 6. Wireshark Network Inspection Guide

1. **UDP Discovery (`udp.port == 5051`)**: Observe client broadcast packets containing `LANCHAT_DISCOVER` and server replies `LANCHAT_SERVER:<tcp_port>:SecureServer`.
2. **AES-256-GCM Framing (`tcp.port == 5050`)**: Inspect raw TCP segments to verify every frame carries `[4-byte big-endian length][12-byte random nonce][AES-GCM ciphertext + 16-byte tag]` with no plaintext chat or file bytes on the wire.
3. **Zero-Knowledge E2EE Payloads**: Even with the transport passphrase, `PMSG`, `PFILE_START`, and private `FILE_CHUNK` payloads contain nested AES-256-GCM ciphertext encrypted with the sender/recipient X25519 + HKDF shared secret.
