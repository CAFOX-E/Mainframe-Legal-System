"""
manage_users.py — Mainframe system user management
Usage: python manage_users.py [command] [args]

Commands:
  list                        List all users
  add  <username> <password>  Create new user (role=user)
  add  <username> <password> admin  Create admin user
  passwd <username> <new_password>  Reset password (without asking for the old one)
  delete <username>            Remove user
  test <username> <password>  Test if login works
"""

import sys
import os
import sqlite3
import hashlib
import secrets

# Database path
BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.normpath(os.path.join(BASE, 'data', 'juridico.db'))


# ── helpers ──────────────────────────────────────────────────────────────────

def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _hash(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'),
                               salt.encode('utf-8'), iterations=260_000)
    return dk.hex()


# ── commands ─────────────────────────────────────────────────────────────────

def cmd_list():
    with _conn() as conn:
        rows = conn.execute(
            "SELECT id, username, role, criado_em FROM users ORDER BY id"
        ).fetchall()
    if not rows:
        print("(No users registered)")
        return
    print(f"{'ID':<4} {'USERNAME':<20} {'ROLE':<10} {'CREATED AT'}")
    print("-" * 50)
    for r in rows:
        print(f"{r['id']:<4} {r['username']:<20} {r['role']:<10} {r['criado_em']}")


def cmd_add(username: str, password: str, role: str = 'user'):
    salt    = secrets.token_hex(32)
    pw_hash = _hash(password, salt)
    try:
        with _conn() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, salt, role) VALUES (?,?,?,?)",
                (username.upper(), pw_hash, salt, role)
            )
        print(f"[OK] User '{username.upper()}' created with role='{role}'.")
    except sqlite3.IntegrityError:
        print(f"[ERROR] User '{username.upper()}' already exists.")


def cmd_passwd(username: str, new_password: str):
    salt    = secrets.token_hex(32)
    pw_hash = _hash(new_password, salt)
    with _conn() as conn:
        cur = conn.execute(
            "UPDATE users SET password_hash=?, salt=? WHERE username=? COLLATE NOCASE",
            (pw_hash, salt, username.upper())
        )
    if cur.rowcount:
        print(f"[OK] Password for '{username.upper()}' changed successfully.")
    else:
        print(f"[ERROR] User '{username.upper()}' not found.")


def cmd_delete(username: str):
    if username.upper() == 'ADMIN':
        confirm = input("Are you sure you want to remove the ADMIN user? (y/N): ").strip().lower()
        if confirm != 'y':
            print("[CANCELLED]")
            return
    with _conn() as conn:
        cur = conn.execute(
            "DELETE FROM users WHERE username=? COLLATE NOCASE", (username.upper(),)
        )
    if cur.rowcount:
        print(f"[OK] User '{username.upper()}' removed.")
    else:
        print(f"[ERROR] User '{username.upper()}' not found.")


def cmd_test(username: str, password: str):
    with _conn() as conn:
        row = conn.execute(
            "SELECT password_hash, salt FROM users WHERE username=? COLLATE NOCASE",
            (username.upper(),)
        ).fetchone()
    if not row:
        print(f"[FAIL] User '{username.upper()}' not found.")
        return
    expected = _hash(password, row['salt'])
    if secrets.compare_digest(expected, row['password_hash']):
        print(f"[OK] Login for '{username.upper()}' would succeed.")
    else:
        print(f"[FAIL] Incorrect password for '{username.upper()}'.")


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    if not os.path.exists(DB_PATH):
        print(f"[ERROR] Database not found: {DB_PATH}")
        print("        Run the server at least once to create the database.")
        sys.exit(1)

    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(0)

    cmd = args[0].lower()

    if cmd == 'list':
        cmd_list()

    elif cmd == 'add':
        if len(args) < 3:
            print("Usage: python manage_users.py add <username> <password> [admin]")
            sys.exit(1)
        role = args[3] if len(args) >= 4 and args[3].lower() == 'admin' else 'user'
        cmd_add(args[1], args[2], role)

    elif cmd == 'passwd':
        if len(args) < 3:
            print("Usage: python manage_users.py passwd <username> <new_password>")
            sys.exit(1)
        cmd_passwd(args[1], args[2])

    elif cmd == 'delete':
        if len(args) < 2:
            print("Usage: python manage_users.py delete <username>")
            sys.exit(1)
        cmd_delete(args[1])

    elif cmd == 'test':
        if len(args) < 3:
            print("Usage: python manage_users.py test <username> <password>")
            sys.exit(1)
        cmd_test(args[1], args[2])

    else:
        print(f"[ERROR] Unknown command: '{cmd}'")
        print(__doc__)
        sys.exit(1)


if __name__ == '__main__':
    main()
