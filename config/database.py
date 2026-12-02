import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "temp_portal.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_temp_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('student', 'teacher', 'admin'))
    );

    CREATE TABLE IF NOT EXISTS students (
        student_code TEXT PRIMARY KEY,
        full_name TEXT NOT NULL,
        class_name TEXT NOT NULL,
        email TEXT,
        phone TEXT
    );

    CREATE TABLE IF NOT EXISTS courses (
        subject_code TEXT PRIMARY KEY,
        subject_name TEXT NOT NULL,
        total_periods INTEGER NOT NULL DEFAULT 45,
        credits INTEGER NOT NULL DEFAULT 3,
        knowledge_block TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS scores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_code TEXT NOT NULL,
        subject_code TEXT NOT NULL,
        semester TEXT NOT NULL,
        midterm_score REAL DEFAULT 0.0,
        final_score REAL DEFAULT 0.0,
        total_score REAL DEFAULT 0.0,
        UNIQUE(student_code, subject_code, semester),
        FOREIGN KEY (student_code) REFERENCES students(student_code) ON DELETE CASCADE,
        FOREIGN KEY (subject_code) REFERENCES courses(subject_code) ON DELETE CASCADE
    );
    """)

    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO users (username, password, full_name, role) VALUES (?, ?, ?, ?)",
            [
                ("A47183", "123456", "Dư Khánh Linh", "student"),
                ("GV001", "123456", "ThS. Nguyễn Văn Minh", "teacher"),
                ("ADMIN", "123456", "Quản trị viên Đào tạo", "admin"),
            ],
        )
        cur.execute(
            "INSERT INTO students VALUES (?, ?, ?, ?, ?)",
            ("A47183", "Dư Khánh Linh", "TT3601", "dulinh205@gmail.com", "0989162418"),
        )
        cur.executemany(
            "INSERT INTO courses VALUES (?, ?, ?, ?, ?)",
            [
                ("CS301", "Lập trình Python ứng dụng", 60, 3, "Kiến thức chuyên ngành"),
                ("DB204", "Hệ quản trị CSDL MySQL", 45, 3, "Kiến thức cơ sở ngành"),
            ],
        )
        cur.execute(
            "INSERT INTO scores (student_code, subject_code, semester, midterm_score, final_score, total_score) VALUES (?, ?, ?, ?, ?, ?)",
            ("A47183", "CS301", "HK1 2026-2027", 8.5, 9.0, 8.8),
        )

    conn.commit()
    conn.close()