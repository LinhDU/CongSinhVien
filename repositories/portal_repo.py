import re

from bson import ObjectId
from pymongo import ASCENDING

from config.database import get_connection


def _semester_key(semester: str) -> tuple[int, int]:
    """Khóa sắp xếp theo thời gian: "HK1 2026-2027" -> (2026, 1)."""
    m = re.search(r"HK\s*(\d+)\D+(\d{4})", semester or "", re.IGNORECASE)
    return (int(m.group(2)), int(m.group(1))) if m else (0, 0)


def login_user(username: str, password: str):
    db = get_connection()
    user = db.users.find_one(
        {
            "username": username.strip().upper(),
            "password": password.strip()
        },
        {"_id": 0, "username": 1, "full_name": 1, "role": 1}
    )
    return user


def get_student_profile(student_code: str):
    db = get_connection()
    student = db.students.find_one(
        {"student_code": student_code.strip().upper()},
        {"_id": 0}
    )
    return student

def get_all_students():
    db = get_connection()
    return list(db.students.find({}, {"_id": 0}).sort("student_code", ASCENDING))

def get_all_courses():
    db = get_connection()
    courses = list(db.courses.find({}, {"_id": 0}).sort("subject_code", ASCENDING))
    for c in courses:
        c.setdefault("course_type", "Bắt buộc")
        c.setdefault("recommended_semester", "HK1 2026-2027")
    return courses


def save_course(
    code: str,
    name: str,
    periods: int,
    credits: int,
    block: str,
    ctype: str = "Bắt buộc",
    sem: str = "HK1 2026-2027",
):
    db = get_connection()
    db.courses.update_one(
        {"subject_code": code.strip().upper()},
        {
            "$set": {
                "subject_code": code.strip().upper(),
                "subject_name": name.strip(),
                "total_periods": int(periods),
                "credits": int(credits),
                "knowledge_block": block,
                "course_type": ctype,
                "recommended_semester": sem,
            }
        },
        upsert=True,
    )


def delete_course(code: str):
    db = get_connection()
    db.courses.delete_one({"subject_code": code.strip().upper()})


def get_scores(student_code: str | None = None, semester: str | None = None):
    db = get_connection()
    query: dict = {}
    if student_code:
        query["student_code"] = student_code.strip().upper()
    if semester and semester != "Tất cả học kỳ":
        query["semester"] = semester

    # Học kỳ mới nhất trước, cùng học kỳ thì theo mã môn
    score_docs = list(db.scores.find(query).sort("subject_code", ASCENDING))
    score_docs.sort(key=lambda sc: _semester_key(sc["semester"]), reverse=True)

    students_map = {s["student_code"]: s for s in db.students.find({}, {"_id": 0})}
    courses_map = {c["subject_code"]: c for c in db.courses.find({}, {"_id": 0})}

    results = []
    for sc in score_docs:
        st = students_map.get(sc["student_code"], {})
        c = courses_map.get(sc["subject_code"], {})
        results.append({
            "id": str(sc["_id"]),
            "student_code": sc["student_code"],
            "subject_code": sc["subject_code"],
            "semester": sc["semester"],
            "midterm_score": float(sc.get("midterm_score", 0.0)),
            "final_score": float(sc.get("final_score", 0.0)),
            "total_score": float(sc.get("total_score", 0.0)),
            "full_name": st.get("full_name", ""),
            "class_name": st.get("class_name", ""),
            "subject_name": c.get("subject_name", sc["subject_code"]),
            "credits": int(c.get("credits", 3)),
            "total_periods": int(c.get("total_periods", 45)),
            "knowledge_block": c.get("knowledge_block", ""),
        })
    return results


def get_student_curriculum_scores(student_code: str):
    db = get_connection()
    courses = list(
        db.courses.find({}, {"_id": 0}).sort(
            [("knowledge_block", ASCENDING), ("subject_code", ASCENDING)]
        )
    )
    # Môn học lại: xếp cũ -> mới để điểm của học kỳ mới nhất được giữ lại
    student_scores = sorted(
        db.scores.find({"student_code": student_code.strip().upper()}),
        key=lambda sc: _semester_key(sc["semester"]),
    )
    scores_map = {sc["subject_code"]: sc for sc in student_scores}

    results = []
    for c in courses:
        sc = scores_map.get(c["subject_code"])
        results.append({
            "subject_code": c["subject_code"],
            "subject_name": c["subject_name"],
            "total_periods": int(c.get("total_periods", 45)),
            "credits": int(c.get("credits", 3)),
            "knowledge_block": c.get("knowledge_block", "Kiến thức chuyên ngành"),
            "course_type": c.get("course_type", "Bắt buộc"),
            "recommended_semester": c.get("recommended_semester", "HK1 2026-2027"),
            "studied_semester": sc["semester"] if sc else None,
            "midterm_score": float(sc["midterm_score"]) if sc else None,
            "final_score": float(sc["final_score"]) if sc else None,
            "total_score": float(sc["total_score"]) if sc else None,
        })
    return results


def upsert_score(student_code: str, subject_code: str, semester: str, midterm: float, final: float):
    db = get_connection()
    total = round(float(midterm) * 0.3 + float(final) * 0.7, 1)
    db.scores.update_one(
        {
            "student_code": student_code.strip().upper(),
            "subject_code": subject_code.strip().upper(),
            "semester": semester.strip(),
        },
        {
            "$set": {
                "midterm_score": float(midterm),
                "final_score": float(final),
                "total_score": total,
            }
        },
        upsert=True,
    )


def delete_score(score_id: str):
    db = get_connection()
    db.scores.delete_one({"_id": ObjectId(score_id)})


def get_teacher_profile(teacher_code: str):
    db = get_connection()
    return db.teachers.find_one(
        {"teacher_code": teacher_code.strip().upper()}, {"_id": 0}
    )
