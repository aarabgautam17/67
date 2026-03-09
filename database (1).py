import sqlite3
import pandas as pd
import bcrypt
import io
from datetime import datetime


class DatabaseManager:
    def __init__(self, db_path="school_portal.db"):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def _init_db(self):
        with self._get_connection() as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS users (
                student_id  TEXT PRIMARY KEY,
                password    BLOB,
                role        TEXT,
                name        TEXT
            )''')

            conn.execute('''CREATE TABLE IF NOT EXISTS activities (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id    TEXT,
                title         TEXT,
                summary       TEXT,
                skills        TEXT,
                date          TEXT,
                file_path     TEXT,
                grade_section TEXT,
                status        TEXT DEFAULT 'pending'
            )''')

            conn.execute('''CREATE TABLE IF NOT EXISTS grades (
                student_id TEXT,
                year       INTEGER,
                term       TEXT,
                subject    TEXT,
                mark       INTEGER
            )''')

            # Auto-migrate missing columns
            cursor = conn.execute("PRAGMA table_info(activities)")
            existing = [c[1] for c in cursor.fetchall()]
            for col, typ in [("status","TEXT DEFAULT 'pending'"), ("grade_section","TEXT"), ("file_path","TEXT")]:
                if col not in existing:
                    conn.execute(f"ALTER TABLE activities ADD COLUMN {col} {typ}")

            # Create default admin if none exists
            if not conn.execute("SELECT 1 FROM users WHERE role='Admin'").fetchone():
                hashed = bcrypt.hashpw("admin123".encode(), bcrypt.gensalt())
                conn.execute("INSERT INTO users VALUES (?,?,?,?)",
                             ("admin", hashed, "Admin", "System Administrator"))
            conn.commit()

    # ── Auth ────────────────────────────────────────────────
    def verify_login(self, sid, pwd):
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            user = conn.execute("SELECT * FROM users WHERE student_id=?", (sid,)).fetchone()
            if user and bcrypt.checkpw(pwd.encode(), user["password"]):
                return user
        return None

    def create_user(self, sid, name, password, role="Student"):
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
        try:
            with self._get_connection() as conn:
                conn.execute("INSERT INTO users (student_id, password, role, name) VALUES (?,?,?,?)",
                             (sid, hashed, role, name))
                conn.commit()
            return True, f"✅ User '{name}' created successfully!"
        except sqlite3.IntegrityError:
            return False, "❌ User ID already exists."

    def reset_password(self, sid, new_password):
        hashed = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt())
        try:
            with self._get_connection() as conn:
                conn.execute("UPDATE users SET password=? WHERE student_id=?", (hashed, sid))
                conn.commit()
            return True, "✅ Password updated."
        except Exception as e:
            return False, str(e)

    def delete_user(self, sid):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM users WHERE student_id=?", (sid,))
            conn.execute("DELETE FROM grades WHERE student_id=?", (sid,))
            conn.execute("DELETE FROM activities WHERE student_id=?", (sid,))
            conn.commit()

    # ── Portfolio ───────────────────────────────────────────
    def save_activity(self, sid, title, summary, skills, path=None, status="pending"):
        date_str = datetime.now().strftime("%Y-%m-%d")
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO activities (student_id,title,summary,skills,date,file_path,status) VALUES (?,?,?,?,?,?,?)",
                (sid, title, summary, skills, date_str, path, status)
            )
            conn.commit()

    def update_activity_status(self, activity_id, new_status):
        with self._get_connection() as conn:
            conn.execute("UPDATE activities SET status=? WHERE id=?", (new_status, activity_id))
            conn.commit()

    def delete_activity(self, activity_id):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM activities WHERE id=?", (activity_id,))
            conn.commit()

    def set_activity_grade(self, sid, title, grade_section):
        with self._get_connection() as conn:
            conn.execute("UPDATE activities SET grade_section=? WHERE student_id=? AND title=?",
                         (grade_section, sid, title))
            conn.commit()

    # ── Grades ──────────────────────────────────────────────
    def update_grade(self, sid, year, term, subject, mark):
        with self._get_connection() as conn:
            exists = conn.execute(
                "SELECT 1 FROM grades WHERE student_id=? AND year=? AND term=? AND subject=?",
                (sid, year, term, subject)
            ).fetchone()
            if exists:
                conn.execute(
                    "UPDATE grades SET mark=? WHERE student_id=? AND year=? AND term=? AND subject=?",
                    (mark, sid, year, term, subject)
                )
            else:
                conn.execute(
                    "INSERT INTO grades (student_id,year,term,subject,mark) VALUES (?,?,?,?,?)",
                    (sid, year, term, subject, mark)
                )
            conn.commit()

    # ── Data retrieval ──────────────────────────────────────
    def get_student_profile(self, sid):
        with self._get_connection() as conn:
            grades = pd.read_sql("SELECT * FROM grades WHERE student_id=?", conn, params=(sid,))
            activities = pd.read_sql(
                "SELECT * FROM activities WHERE student_id=? ORDER BY date DESC", conn, params=(sid,)
            )
        return grades, activities

    def get_all_data_for_export(self):
        with self._get_connection() as conn:
            users      = pd.read_sql("SELECT student_id, role, name FROM users", conn)
            grades     = pd.read_sql("SELECT * FROM grades", conn)
            activities = pd.read_sql("SELECT * FROM activities", conn)
        return users, grades, activities

    # ── Export ──────────────────────────────────────────────
    def export_to_excel(self):
        users, grades, activities = self.get_all_data_for_export()
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            users.to_excel(writer, sheet_name="Users", index=False)
            grades.to_excel(writer, sheet_name="Academic_Grades", index=False)
            activities.to_excel(writer, sheet_name="Portfolio_Activities", index=False)
        return output.getvalue()
