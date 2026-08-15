# config.py
# Central configuration for Mainframe 3270 Legal Management System

# Available standard 3270 screen models:
# "MODEL2":      24 rows x 80 cols  (Classic standard)
# "MODEL3":      32 rows x 80 cols  (Taller)
# "MODEL4":      43 rows x 80 cols  (Large vertical)
# "MODEL5":      27 rows x 132 cols (Classic wide - pw3270 standard)
# "MODEL4_WIDE": 43 rows x 132 cols (Spacious wide & tall)

DEFAULT_MODEL = "MODEL5"
CURRENT_MODEL = DEFAULT_MODEL

# Codepage: cp037 is the standard IBM-037 EBCDIC expected by pw3270 / x3270 / c3270
DEFAULT_CODEPAGE = "cp037"
CURRENT_CODEPAGE = DEFAULT_CODEPAGE

MODELS = {
    "MODEL2":      (24, 80),
    "MODEL3":      (32, 80),
    "MODEL4":      (43, 80),
    "MODEL5":      (27, 132),
    "MODEL4_WIDE": (43, 132),
}

# Active dimensions (27 rows x 132 cols)
SCREEN_ROWS, SCREEN_COLS = MODELS[DEFAULT_MODEL]


def set_screen_model(model_name: str):
    """Sets the active screen model dynamically."""
    global SCREEN_ROWS, SCREEN_COLS, DEFAULT_MODEL, CURRENT_MODEL
    if model_name in MODELS:
        DEFAULT_MODEL = model_name
        CURRENT_MODEL = model_name
        SCREEN_ROWS, SCREEN_COLS = MODELS[model_name]
    else:
        raise ValueError(f"Unknown 3270 model: {model_name}. Available: {list(MODELS.keys())}")


def set_custom_dimensions(rows: int, cols: int):
    """Sets custom rows and columns."""
    global SCREEN_ROWS, SCREEN_COLS, DEFAULT_MODEL, CURRENT_MODEL
    SCREEN_ROWS = rows
    SCREEN_COLS = cols
    DEFAULT_MODEL = "CUSTOM"
    CURRENT_MODEL = "CUSTOM"


# ── Network & Server Settings ────────────────────────────────────────────────
import socket
import os

SERVER_HOST = os.environ.get("MAINFRAME_HOST", "0.0.0.0")
SERVER_PORT = int(os.environ.get("MAINFRAME_PORT", "2323"))


def get_network_addresses() -> dict:
    """Returns detected IP addresses for Localhost, LAN, and Tailscale.
    Uses UDP socket trick to find the actual primary LAN IP (avoids virtual adapters).
    """
    addrs = {
        'localhost': '127.0.0.1',
        'lan': None,
        'tailscale': None,
        'all': []
    }

    # Method 1: UDP socket trick - finds the IP of the interface that would route to internet
    primary_lan = None
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(('8.8.8.8', 80))  # Does NOT actually send data
        primary_lan = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    # Method 2: Enumerate all IPs via hostname
    try:
        hostname = socket.gethostname()
        for ip in socket.gethostbyname_ex(hostname)[2]:
            if ip not in addrs['all']:
                addrs['all'].append(ip)
            parts = ip.split('.')
            if len(parts) == 4 and parts[0] == '100' and parts[1].isdigit() and (64 <= int(parts[1]) <= 127):
                addrs['tailscale'] = ip
    except Exception:
        pass

    # Use the primary LAN from UDP trick if available, otherwise first private IP from enumeration
    if primary_lan and primary_lan.startswith(('192.168.', '10.', '172.')):
        addrs['lan'] = primary_lan
        if primary_lan not in addrs['all']:
            addrs['all'].insert(0, primary_lan)
    else:
        # Fallback: first private IP from enumeration
        for ip in addrs['all']:
            if ip.startswith(('192.168.', '10.', '172.')) and ip != addrs.get('tailscale'):
                addrs['lan'] = ip
                break

    return addrs


# ── Portable IP Management ───────────────────────────────────────────────────

def _ip_file_path() -> str:
    """Returns the path to the server IP file."""
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(base, 'data', 'server_ip.txt'))


def save_server_ip(net: dict = None) -> str:
    """Detects and saves the server IP to data/server_ip.txt.
    Priority for portable: LAN > Tailscale > localhost.
    Returns the chosen IP.
    """
    if net is None:
        net = get_network_addresses()

    # Priority: LAN first (portable = any local network), then Tailscale, then localhost
    chosen_ip = net.get('lan') or net.get('tailscale') or '127.0.0.1'

    ip_path = _ip_file_path()
    os.makedirs(os.path.dirname(ip_path), exist_ok=True)
    with open(ip_path, 'w', encoding='utf-8') as f:
        f.write(chosen_ip)

    return chosen_ip


def load_server_ip() -> str:
    """Reads the server IP from data/server_ip.txt. Falls back to 127.0.0.1."""
    ip_path = _ip_file_path()
    try:
        with open(ip_path, 'r', encoding='utf-8') as f:
            ip = f.read().strip()
            return ip if ip else '127.0.0.1'
    except FileNotFoundError:
        return '127.0.0.1'


def generate_pw3270_session(ip: str, port: int = None):
    """Regenerates Mainframe3270.pw3270 with the current server IP."""
    if port is None:
        port = SERVER_PORT
    base = os.path.dirname(os.path.abspath(__file__))
    pw3270_path = os.path.join(base, 'Mainframe3270.pw3270')
    content = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Arquivo de Sessao do Emulador pw3270 - Sistema Juridico -->
<!-- IP atualizado automaticamente pelo servidor -->
<session>
    <host name="{ip}" port="{port}" />
    <terminal model="3279-5" codepage="cp037" />
    <options autoconnect="true" />
</session>
'''
    with open(pw3270_path, 'w', encoding='utf-8') as f:
        f.write(content)


# ── Firm Name Management ─────────────────────────────────────────────────────

def _firm_name_path() -> str:
    """Returns the path to the firm name file."""
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(base, 'data', 'firm_name.txt'))


def get_firm_name() -> str:
    """Reads the firm name from data/firm_name.txt. Returns empty string if not set."""
    path = _firm_name_path()
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


def set_firm_name(name: str):
    """Saves the firm name to data/firm_name.txt. If empty, deletes the file or empties it."""
    path = _firm_name_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not name or not name.strip():
        # Clean it up by writing empty string
        with open(path, 'w', encoding='utf-8') as f:
            f.write("")
    else:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(name.strip().upper())

