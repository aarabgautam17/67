"""
EduTrack 360 — User Checker Utility
Run from the project root:
    python check_users.py
"""

import sqlite3
import argparse

DEFAULT_DB = "school_portal.db"


def list_users(db_path: str) -> None:
    try:
        conn = sqlite3.connect(db_path)
        rows = conn.execute(
            "SELECT student_id, role, name FROM users ORDER BY role, name"
        ).fetchall()
        conn.close()
    except sqlite3.OperationalError as e:
        print(f"❌  Could not open database '{db_path}': {e}")
        return

    if not rows:
        print("⚠️  No users found — the database is empty.")
        return

    print(f"\n{'─'*50}")
    print(f"  EduTrack 360 — Registered Users ({len(rows)} total)")
    print(f"{'─'*50}")
    for sid, role, name in rows:
        tag = "👑 Admin  " if role == "Admin" else "🎓 Student"
        print(f"  {tag} │ ID: {sid:<12} │ {name}")
    print(f"{'─'*50}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="List all EduTrack 360 users.")
    parser.add_argument("--db", default=DEFAULT_DB, help="SQLite database file path")
    args = parser.parse_args()
    list_users(args.db)
