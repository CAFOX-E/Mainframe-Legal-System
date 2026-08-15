# utils/auth.py
# Encrypted user authentication stored in SQLite.
# Uses PBKDF2-HMAC-SHA256 with a random salt per user — no external dependencies.

import hashlib
import secrets
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'juridico.db')


def _get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(os.path.normpath(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_users_table():
    """Create the users table if it doesn't exist."""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT UNIQUE NOT NULL COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                salt          TEXT NOT NULL,
                role          TEXT NOT NULL DEFAULT 'user',
                criado_em     TEXT NOT NULL DEFAULT (DATE('now'))
            )
        """)
        conn.commit()


def _hash_password(password: str, salt: str) -> str:
    """PBKDF2-HMAC-SHA256, 260_000 iterations (OWASP 2023 recommendation)."""
    dk = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        iterations=260_000,
    )
    return dk.hex()


def create_user(username: str, password: str, role: str = 'user') -> bool:
    """
    Create a new user. Returns True on success, False if username already exists.
    """
    salt      = secrets.token_hex(32)   # 256-bit random salt
    pw_hash   = _hash_password(password, salt)
    try:
        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, salt, role) VALUES (?, ?, ?, ?)",
                (username.upper(), pw_hash, salt, role),
            )
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def verify_password(username: str, password: str) -> bool:
    """Returns True if credentials are correct."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT password_hash, salt FROM users WHERE username = ? COLLATE NOCASE",
            (username.upper(),),
        ).fetchone()
    if not row:
        return False
    expected = _hash_password(password, row['salt'])
    # Constant-time comparison to prevent timing attacks
    return secrets.compare_digest(expected, row['password_hash'])


def change_password(username: str, old_password: str, new_password: str) -> bool:
    """Change password after verifying the old one. Returns True on success."""
    if not verify_password(username, old_password):
        return False
    salt    = secrets.token_hex(32)
    pw_hash = _hash_password(new_password, salt)
    with _get_conn() as conn:
        conn.execute(
            "UPDATE users SET password_hash = ?, salt = ? WHERE username = ? COLLATE NOCASE",
            (pw_hash, salt, username.upper()),
        )
        conn.commit()
    return True


def list_users() -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute("SELECT id, username, role, criado_em FROM users").fetchall()
    return [dict(r) for r in rows]


def ensure_default_admin():
    """
    If no users exist, create the default ADMIN account.
    Prints the temporary password to the server console.
    This should be changed immediately via the system.
    """
    init_users_table()
    with _get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count == 0:
        temp_pw = "Admin@2026"
        create_user("ADMIN", temp_pw, role="admin")
        print("=" * 60)
        print("[AUTH] First access detected.")
        print("[AUTH] Default user created:")
        print(f"[AUTH]   Username : ADMIN")
        print(f"[AUTH]   Password : {temp_pw}")
        print("[AUTH] CHANGE THE PASSWORD AS SOON AS POSSIBLE!")
        print("=" * 60)
