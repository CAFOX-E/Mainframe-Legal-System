# ⚖️ Mainframe 3270 — Portable Legal Management System

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Protocol-TN3270-green" alt="TN3270">
  <img src="https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Dependencies-Zero-brightgreen" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/Portable-USB%20Drive-orange" alt="Portable">
</p>

A complete legal management system with an IBM 3270 mainframe terminal interface, built 100% in Python **without any external dependencies**. Designed to run directly from a USB flash drive with LAN access for multiple simultaneous terminals.

---

## 📋 Table of Contents

- [What is this?](#-what-is-this)
- [Features](#-features)
- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Installation and First Use](#-installation-and-first-use)
- [How to Use](#-how-to-use)
- [File Structure](#-file-structure)
- [How Each Component Works](#-how-each-component-works)
- [Network and Dynamic IP](#-network-and-dynamic-ip)
- [Security](#-security)
- [Customization](#-customization)
- [Troubleshooting](#-troubleshooting)
- [License](#-license)

---

## 🖥️ What is this?

This is a **TN3270 server** that emulates the classic IBM mainframe experience, but running locally. Users connect using 3270 terminal emulators (like [pw3270](https://github.com/PerryWerneck/pw3270)) and interact with a complete legal management system — all with the retro 80s green screen aesthetic.

### Why a mainframe?

- 🔒 **Security**: no browser, no JavaScript, no web vulnerabilities
- ⚡ **Performance**: pure text interface, instant response
- 🔌 **Zero dependencies**: runs with pure Python from the standard library
- 💾 **Portable**: fits on a flash drive, runs on any PC with Python
- 👥 **Multi-user**: multiple simultaneous terminals via local network

---

## ✨ Features

### System Modules

| Module | Description |
|--------|-----------|
| **👤 Clients** | Full registration (name, CPF/CNPJ, phone, email, address), query, edit, delete and search |
| **📋 Cases** | Opening, tracking, CNJ number, court/jurisdiction, case type, link with client |
| **💰 Financial** | Fees, costs, payments, installments, statements by client/case, consolidated summary |
| **📊 Reports** | Consolidated queries, audit and data export to CSV |
| **📅 Schedule** | Court deadlines, hearings, team appointments with automatic urgency alert (3 days) |

### Technical Resources

- **Executive Dashboard** on the main screen with operational status panel
- **Authentication** with PBKDF2-HMAC-SHA256 (260,000 iterations, OWASP 2023 standard)
- **Automatic alert** of urgent deadlines upon login
- **Pagination** in all lists
- **Search** by name, CPF/CNPJ, ID or CNJ number
- **Receipt generation** in plain text
- **CSV Export** of all reports
- **Dynamic IP** — automatically detects the local network address
- **Brazilian formatting** automatic for CPF, CNPJ, phone, CNJ, CEP and currency

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    3270 EMULATORS                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                  │
│  │  pw3270  │  │  pw3270  │  │  pw3270  │  ... (N clients) │
│  │ PC #1    │  │ PC #2    │  │ PC #3    │                   │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘                  │
│       │              │              │                        │
│       └──────────────┼──────────────┘                        │
│                      │ TCP/IP (port 2323)                    │
│                      │ Protocol TN3270                       │
│               ┌──────┴──────┐                                │
│               │   SERVER    │                                │
│               │  (main.py)  │                                │
│               └──────┬──────┘                                │
│                      │                                       │
│    ┌─────────┬───────┼───────┬──────────┐                    │
│    │         │       │       │          │                    │
│  ┌─┴──┐  ┌──┴──┐ ┌──┴──┐ ┌─┴───┐ ┌───┴───┐                │
│  │Auth│  │Scrn │ │Proto│ │ DB  │ │Receipt│                  │
│  │    │  │(22) │ │3270 │ │SQLite│ │ .txt │                  │
│  └────┘  └─────┘ └─────┘ └─────┘ └──────┘                  │
└─────────────────────────────────────────────────────────────┘
```

The system uses **asyncio** to manage multiple simultaneous connections. Each TN3270 connection is an independent coroutine with its own state machine (current screen, session data, etc.).

---

## 📦 Prerequisites

| Requirement | Version | Notes |
|-----------|--------|-------|
| **Python** | 3.10+ | Must be in the system PATH |
| **3270 Emulator** | Any | Recommended: [pw3270](https://github.com/PerryWerneck/pw3270) |

> ⚠️ **Zero external dependencies** — the system uses only the Python standard library (`asyncio`, `sqlite3`, `hashlib`, `socket`, `os`, etc.).

---

## 🚀 Installation and First Use

### Option 1: Portable USB Drive (recommended)

1. Clone or copy this repository to a USB drive:
   ```bash
   git clone https://github.com/YOUR_USER/mainframe3270-legal.git E:\mainframe3270
   ```

2. On the computer that will be the **server**, run the setup (first time only):
   ```
   Double click on: setup_portable.bat
   ```
   This script will:
   - ✅ Check if Python is installed
   - ✅ Allow port 2323 in Windows Firewall (requests Admin permission)

3. Start the server:
   ```
   Double click on: start_server.bat
   ```

4. Note the address displayed on the terminal:
   ```
   =================================================================
     MAINFRAME 3270 - LEGAL MANAGEMENT SYSTEM
     [ PORTABLE VERSION ]
   =================================================================
     [*] Listening on : 0.0.0.0:2323
     [*] Local Access : 127.0.0.1:2323
     [*] Local Network: 192.168.1.100:2323
   -----------------------------------------------------------------
     >>> ADDRESS FOR OTHER COMPUTERS: 192.168.1.100:2323
   -----------------------------------------------------------------
   ```

5. On any computer on the **same network**, open pw3270 and connect to the displayed address.

### Option 2: Local Installation

```bash
git clone https://github.com/YOUR_USER/mainframe3270-legal.git
cd mainframe3270-legal
python main.py
```

---

## 💻 How to Use

### First Login

On the first run, the system automatically creates an administrator user:

| Field | Value |
|-------|-------|
| **User** | `ADMIN` |
| **Password** | `Admin@2026` |

> ⚠️ **Change the password immediately** using the `manage_users.py` script.

### 3270 Terminal Navigation

| Key | Action |
|-------|------|
| **Enter** | Confirm / Submit |
| **Tab** | Next field |
| **PF3** | Back / Exit |
| **PF5** | Refresh / Reload |
| **PF7** | Previous page |
| **PF8** | Next page |

### User Management (command line)

```bash
# List all users
python manage_users.py list

# Create new user
python manage_users.py add JOHN pass123

# Create administrator
python manage_users.py add MARY pass456 admin

# Change password
python manage_users.py passwd JOHN newpassword

# Test login
python manage_users.py test JOHN pass123

# Remove user
python manage_users.py delete JOHN
```

---

## 📁 File Structure

```
mainframe3270-legal/
│
├── 📄 main.py                          # Server entry point
├── 📄 config.py                        # Central configurations (model, network, IP)
├── 📄 manage_users.py                  # CLI to manage users
│
├── 📂 network/
│   └── 📄 server.py                    # Main handler for TN3270 connections
│
├── 📂 protocol3270/
│   ├── 📄 constants.py                 # 3270 protocol bytes and constants
│   └── 📄 screen_builder.py            # Utility functions for building screens
│
├── 📂 screens/                         # All 22 system screens
│   ├── 📄 login.py                     # Authentication screen
│   ├── 📄 main_menu.py                 # Main menu with dashboard
│   ├── 📄 deadline_alert.py            # Urgent deadlines alert
│   ├── 📄 clients_menu.py              # Clients module menu
│   ├── 📄 clients_list.py              # Clients list (paginated)
│   ├── 📄 clients_form.py              # Registration/editing form
│   ├── 📄 client_detail.py             # Detailed client panel
│   ├── 📄 cases_menu.py                # Cases module menu
│   ├── 📄 cases_list.py                # Cases list (paginated)
│   ├── 📄 cases_form.py                # Registration/editing form
│   ├── 📄 financial_menu.py            # Financial module menu
│   ├── 📄 financial_form.py            # Entry form
│   ├── 📄 financial_statement.py       # Detailed statement
│   ├── 📄 financial_summary.py         # Consolidated summary
│   ├── 📄 payment_form.py              # Payment confirmation form
│   ├── 📄 payments_list.py             # Payments list
│   ├── 📄 installment_form.py          # Installment plan wizard
│   ├── 📄 schedule_menu.py             # Schedule menu
│   ├── 📄 schedule_list.py             # Appointments list
│   ├── 📄 schedule_form.py             # Appointment form
│   ├── 📄 reports_menu.py              # Reports and exports menu
│   └── 📄 search_form.py               # Generic search form
│
├── 📂 utils/
│   ├── 📄 auth.py                      # Authentication (PBKDF2 + SQLite)
│   ├── 📄 database.py                  # SQLite database access layer
│   └── 📄 receipt.py                   # Plain text receipt generator
│
├── 📂 data/                            # Runtime data (auto-generated)
│   ├── 📄 juridico.db                  # SQLite database (created on 1st run)
│   ├── 📄 server_ip.txt                # Detected IP (generated by server)
│   └── 📂 recibos/                     # Generated receipts in .txt
│
├── 🔧 start_server.bat                 # Starts the server (Windows)
├── 🔧 stop_server.bat                  # Stops the server (Windows)
├── 🔧 setup_portable.bat               # First use setup (Windows)
├── 🔧 allow_firewall_admin.bat         # Allows port in firewall (Admin)
├── 🔧 Connect_Mainframe.bat            # Opens pw3270 and connects to server
├── 🔧 Connect_Mainframe_Silent.vbs     # Silent version (no CMD window)
├── 🔧 start_server_background.vbs      # Server in background
├── 📄 Mainframe3270.pw3270             # pw3270 session (generated by server)
├── 📄 .gitignore                       # Ignores database, data and cache
└── 📄 README.md                        # This file
```

---

## 🔧 How Each Component Works

### `main.py` — Entry Point

The main server. Upon starting:
1. Automatically detects the local network IP (LAN)
2. Saves the IP in `data/server_ip.txt` for connection scripts
3. Regenerates `Mainframe3270.pw3270` with the correct IP
4. Starts the asyncio server on port 2323 (configurable via environment variables)
5. Displays a banner with all connection information

### `config.py` — Central Configurations

Contains all system configurations:

- **3270 Screen Models**: MODEL2 (24×80), MODEL3 (32×80), MODEL4 (43×80), MODEL5 (27×132), MODEL4_WIDE (43×132)
- **Codepage**: cp037 (Standard US/BR IBM-037 EBCDIC)
- **Network**: Host and port configurable via `MAINFRAME_HOST` and `MAINFRAME_PORT` environment variables
- **IP Detection**: Uses the UDP socket trick to find the real network interface (avoids virtual interfaces like VirtualBox/VMware/Docker)
- **Portable Management**: `save_server_ip()`, `load_server_ip()`, `generate_pw3270_session()`

### `network/server.py` — System Heart

The main handler that manages all logic for each connection:

1. **Telnet Handshake**: Negotiates TN3270 options with the emulator
2. **State Machine**: Each connection maintains its current screen (`LOGIN`, `MAIN_MENU`, `CLIENTS_LIST`, etc.)
3. **Event Loop**: Receives packets from the emulator, extracts typed data, processes commands and sends the next screen
4. **Field Extraction**: Decodes received EBCDIC bytes and identifies each field by its SBA (Set Buffer Address)

### `protocol3270/` — IBM 3270 Protocol

#### `constants.py`
Defines the fundamental bytes of the TN3270 protocol:
- `CMD_ERASE_WRITE` — Command to clear screen and write
- `WCC_UNLOCK_KB` — Unlock terminal keyboard
- `ORDER_SBA` — Set Buffer Address (position cursor)
- `ORDER_SF` — Start Field
- `ATTR_*` — Field attributes (protected, editable, hidden, intense)
- `TELNET_EOR` — End of Record (end of packet)

#### `screen_builder.py`
Utilities to build 3270 screens:
- `get_address(row, col)` — Converts position (row, column) to 2-byte SBA address
- `encode_ebcdic(text)` — Encodes text to EBCDIC (with automatic accent sanitization)
- `decode_ebcdic(data)` — Decodes EBCDIC bytes to text
- `format_currency()`, `format_cpf_cnpj()`, `format_telefone()`, `format_cnj()`, `format_cep()` — Brazilian formatters
- `make_header()`, `make_sep()`, `make_footer()` — Layout builders

### `screens/` — The 22 System Screens

Each Python file in this folder contains a `create_*_screen()` function that returns **bytes** ready to be sent to the 3270 emulator. A screen is built like this:

```python
def create_example_screen() -> bytes:
    pack = bytearray()
    pack.extend(CMD_ERASE_WRITE + WCC_UNLOCK_KB)                    # Clear and unlock
    pack.extend(ORDER_SBA + get_address(1, 1))                       # Position at row 1, col 1
    pack.extend(ORDER_SF + ATTR_PROTECTED_INTENSE)                   # Protected + bright field
    pack.extend(encode_ebcdic("SCREEN TITLE"))                       # Text in EBCDIC
    pack.extend(ORDER_SBA + get_address(5, 10) + ORDER_SF + ATTR_UNPROTECTED)  # Editable field
    pack.extend(ORDER_IC)                                            # Cursor here
    pack.extend(TELNET_EOR)                                          # End of packet
    return bytes(pack)
```

### `utils/auth.py` — Secure Authentication

- Passwords stored with **PBKDF2-HMAC-SHA256** (260,000 iterations)
- 256-bit random salt per user
- Constant-time comparison (`secrets.compare_digest`) against timing attacks
- Automatic creation of ADMIN user on first run

### `utils/database.py` — SQLite Database

Complete database access layer with CRUD functions for all entities:
- Clients, Cases, Financial (entries + payments + installments), Schedule
- IDs with alphanumeric prefix (`CLI-0001A`, `CASE-0001A`, `FIN-0001A`)
- Dashboard with consolidated statistics

### `utils/receipt.py` — Receipt Generator

Generates plain text receipts (`.txt`) with data from the entry, client and case. Receipts are saved in `data/recibos/`.

---

## 🌐 Network and Dynamic IP

### How it Works

The system **automatically detects** the local network IP at each startup:

```
Server starts
    ↓
Detects IP via UDP socket trick (connects UDP to 8.8.8.8:80 without sending data)
    ↓
Saves to data/server_ip.txt
    ↓
Regenerates Mainframe3270.pw3270 with the correct IP
    ↓
Connection scripts (.bat/.vbs) read the IP from the file
```

### IP Priority

1. **LAN** (192.168.x.x, 10.x.x.x, 172.x.x.x) — highest priority
2. **Tailscale** (100.64-127.x.x) — if detected
3. **Localhost** (127.0.0.1) — fallback

### Environment Variables

| Variable | Default | Description |
|----------|--------|-----------|
| `MAINFRAME_HOST` | `0.0.0.0` | Server listening address |
| `MAINFRAME_PORT` | `2323` | Server TCP port |

### Firewall

The script `allow_firewall_admin.bat` creates a rule in Windows Firewall to allow connections on port 2323. It must be run **as Administrator** the first time. The rule is idempotent (can be run multiple times without duplicating).

---

## 🔐 Security

- **Passwords**: PBKDF2-HMAC-SHA256, 260,000 iterations, 256-bit salt per user
- **Local Database**: SQLite stored only on the flash drive/local machine
- **No Internet**: The server works 100% offline (LAN only)
- **No External Dependencies**: Reduces attack surface (no pip install)
- **TN3270 Protocol**: No JavaScript, no cookies, no XSS — the interface is purely terminal

> ⚠️ The TN3270 protocol **is not encrypted**. In trusted networks (office) this is not a problem. For use in untrusted networks, consider using an SSH tunnel or VPN (e.g., Tailscale).

---

## ⚙️ Customization

### Change Screen Model

In `config.py`, change `DEFAULT_MODEL`:

```python
DEFAULT_MODEL = "MODEL2"      # 24x80  (classic small screen)
DEFAULT_MODEL = "MODEL5"      # 27x132 (standard — wide screen)
DEFAULT_MODEL = "MODEL4_WIDE" # 43x132 (extra large screen)
```

### Change Port

Via environment variable:
```bash
set MAINFRAME_PORT=3270
python main.py
```

### Change Codepage

In `config.py`:
```python
DEFAULT_CODEPAGE = "cp037"     # IBM-037 (US/BR Standard)
DEFAULT_CODEPAGE = "cp500"     # IBM-500 (International)
```

---

## 🔧 Troubleshooting

### "Python NOT found"
Install Python 3.10+ from [python.org](https://www.python.org/downloads/) and check **"Add Python to PATH"** during installation.

### "Port 2323 is already in use"
Another process is using the port. Run `stop_server.bat` or change the port:
```bash
set MAINFRAME_PORT=2324
python main.py
```

### "Cannot connect from another computer"
1. Run `allow_firewall_admin.bat` as Administrator on the server computer
2. Ensure both computers are on the **same WiFi/LAN network**
3. Confirm the IP displayed on the server banner

### "Screen appears cut off in pw3270"
Change the terminal model in pw3270 to **3279-5** (27x132) or adjust `DEFAULT_MODEL` in `config.py`.

### "Strange characters on screen"
Check if the pw3270 codepage is set to **CP037** (IBM-037).

---

## 📝 Utility Scripts

| Script | Usage | Needs Admin? |
|--------|-----|:-:|
| `setup_portable.bat` | First use on a new computer | Yes |
| `start_server.bat` | Starts the server with visible terminal | No |
| `start_server_background.vbs` | Starts server without window | No |
| `stop_server.bat` | Terminates the server (kills process) | No |
| `Connect_Mainframe.bat` | Opens pw3270 and connects to server | No |
| `Connect_Mainframe_Silent.vbs` | Connects without CMD window | No |
| `allow_firewall_admin.bat` | Allows port 2323 in firewall | Yes |

---

## 📄 License

MIT License — use, modify and distribute freely.
