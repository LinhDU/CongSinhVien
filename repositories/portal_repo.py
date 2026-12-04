from config.database import get_connection

def login_user(username: str, password: str):
    conn = get_connection()
    row = conn.execute(
        "SELECT username, full_name, role FROM users WHERE username = ? AND password = ?",
        (username.strip().upper(), password.strip()),
    ).fetchone()
    conn.close()
    return dict(row) if row else None

def get_scores(student_code: str | None = None):
    conn = get_connection()
    sql = """
        SELECT sc.*, st.full_name, c.subject_name, c.credits, c.total_periods
        FROM scores sc
        JOIN students st ON sc.student_code = st.student_code
        JOIN courses c ON sc.subject_code = c.subject_code
    """
    params = []
    if student_code:
        sql += " WHERE sc.student_code = ?"
        params.append(student_code)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]
    
def get_student_profile(student_code: str):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM students WHERE student_code = ?",
        (student_code,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None