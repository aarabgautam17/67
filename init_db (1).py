"""
EduTrack 360 — Database Initialiser
Run this once before launching the app:
    python init_db.py
"""

import sqlite3
import bcrypt
import argparse

DEFAULT_DB   = "school_portal.db"
DEFAULT_ID   = "owner"
DEFAULT_PW   = "1234567890"
DEFAULT_NAME = "Head Admin"


def create_admin(db_path: str, user_id: str, password: str, name: str) -> None:
    conn = sqlite3.connect(db_path)
    cur  = conn.cursor()

    # Ensure the users table exists
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            student_id TEXT PRIMARY KEY,
            password   BLOB,
            role       TEXT,
            name       TEXT
        )
    ''')

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())

    try:
        cur.execute(
            "INSERT INTO users (student_id, password, role, name) VALUES (?, ?, ?, ?)",
            (user_id, hashed, "Admin", name),
        )
        conn.commit()
        print(f"✅  Admin account created.")
        print(f"    Login ID : {user_id}")
        print(f"    Password : {password}")
    except sqlite3.IntegrityError:
        print(f"⚠️  Account '{user_id}' already exists — no changes made.")
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialise EduTrack 360 database.")
    parser.add_argument("--db",       default=DEFAULT_DB,   help="SQLite database file path")
    parser.add_argument("--id",       default=DEFAULT_ID,   help="Admin user ID")
    parser.add_argument("--password", default=DEFAULT_PW,   help="Admin password")
    parser.add_argument("--name",     default=DEFAULT_NAME, help="Admin display name")
    args = parser.parse_args()

    create_admin(args.db, args.id, args.password, args.name)
