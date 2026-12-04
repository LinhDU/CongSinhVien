import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "temp_portal.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

STUDENT_EXTRA_COLUMNS = {
    "citizen_id": "'-'",
    "cohort": "'Khóa 36'",
    "position": "'-'",
    "target_group": "'-'",
    "youth_union": "'-'",
    "union_date": "'-'",
    "party": "'-'",
    "party_date": "'-'",
    "training_type": "'Chính quy'",
    "advisor": "'-'",
    "advisor_contact": "'-'",
    "ethnicity": "'-'",
    "religion": "'-'",
    "country": "'Việt Nam'",
    "province": "'-'",
    "ward": "'-'",
    "mobile": "'-'",
    "phone": "'-'",
    "email": "'-'",
}


def _migrate_students_table(cur):
    existing = {r[1] for r in cur.execute("PRAGMA table_info(students)").fetchall()}
    added = False
    for col, default in STUDENT_EXTRA_COLUMNS.items():
        if col not in existing:
            cur.execute(f"ALTER TABLE students ADD COLUMN {col} TEXT DEFAULT {default}")
            added = True
    if added:
        # Bổ sung dữ liệu mẫu cho sinh viên A47183 đã có sẵn trong DB cũ
        cur.execute(
            """UPDATE students SET citizen_id = ?, province = ?, ward = ?, mobile = ?
               WHERE student_code = ?""",
            ("033305005371", "Hưng Yên", "Đường Hào", "0989162418", "A47183"),
        )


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
        citizen_id TEXT DEFAULT '-',
        class_name TEXT NOT NULL,
        cohort TEXT DEFAULT 'Khóa 36',
        position TEXT DEFAULT '-',
        target_group TEXT DEFAULT '-',
        youth_union TEXT DEFAULT '-',
        union_date TEXT DEFAULT '-',
        party TEXT DEFAULT '-',
        party_date TEXT DEFAULT '-',
        training_type TEXT DEFAULT 'Chính quy',
        advisor TEXT DEFAULT '-',
        advisor_contact TEXT DEFAULT '-',
        ethnicity TEXT DEFAULT '-',
        religion TEXT DEFAULT '-',
        country TEXT DEFAULT 'Việt Nam',
        province TEXT DEFAULT '-',
        ward TEXT DEFAULT '-',
        mobile TEXT DEFAULT '-',
        phone TEXT DEFAULT '-',
        email TEXT DEFAULT '-'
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

    # Migration: DB cũ được tạo với schema students ít cột hơn -> bổ sung cột còn thiếu
    _migrate_students_table(cur)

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
            """INSERT INTO students (
                student_code, full_name, citizen_id, class_name, cohort,
                training_type, country, province, ward, mobile, phone, email
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                "A47183", "Dư Khánh Linh", "033305005371", "TT3601", "Khóa 36",
                "Chính quy", "Việt Nam", "Hưng Yên", "Đường Hào",
                "0989162418", "0989162418", "dulinh205@gmail.com",
            ),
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