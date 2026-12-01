# 📁 Secure Local File-Sharing System

A clean, standalone local file-sharing system built strictly according to the required specification:
> **"Provide authenticated file upload/download with checksums to detect corruption and an activity log."**

No chat, no rooms, and no unrelated features. Standard library only (`hashlib`, `socket`, `json`, `os`, `threading`).

---

## 🌟 Core Features

1. **User Authentication**:
   - User Registration (`register <username> <password>`)
   - User Login (`login <username> <password>`) generating an authenticated session token. Unauthenticated users cannot upload or download files.
2. **Authenticated File Upload with Checksum**:
   - Computes SHA-256 checksum pre-transmission and streams chunks to the server.
   - The server validates the SHA-256 checksum upon receipt. If the checksum matches, the file is saved to `shared_files/`.
   - **Corruption Detection**: If the checksum does not match, the server detects the corruption, discards the file, and flags the incident.
3. **Authenticated File Download with Checksum**:
   - Streams requested files from server storage.
   - Validates the received file against the expected server SHA-256 checksum before saving to `client_downloads/`.
4. **Activity Log**:
   - Persistent timestamped log (`activity_log.txt`) recording all registrations, logins, uploads, downloads, and corruption detection events.
   - Viewable remotely via the `logs` command.

---

## 🚀 How to Run

### Step 1: Start the Server
Open a terminal in `secure_file_sharing_system/`:
```bash
python server.py
```

### Step 2: Run the Client
Open another terminal in `secure_file_sharing_system/`:
```bash
python client.py
```

---

## 📋 Command Reference

Inside the client prompt:

```text
  register <user> <pass>        Register a new user account
  login <user> <pass>           Authenticate user and start session
  list                          List stored files and their SHA-256 checksums
  upload <filepath>             Upload file with SHA-256 checksum verification
  upload-corrupt <filepath>     Upload file simulating corruption to test rejection
  download <filename>           Download file and verify SHA-256 checksum integrity
  logs                          View activity log entries
  quit                          Exit the client
```
