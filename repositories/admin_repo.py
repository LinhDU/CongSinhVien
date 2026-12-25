"""Truy vấn dữ liệu dành riêng cho trang quản trị.

Các hàm lưu/xóa raise ValueError kèm thông báo tiếng Việt khi dữ liệu không hợp lệ.
"""
from pymongo import ASCENDING

from config.database import get_connection

DEFAULT_PASSWORD = "123456"
ROLES = ["student", "teacher", "admin"]

# Điểm tổng kết = 30% giữa kỳ + 70% cuối kỳ
MIDTERM_WEIGHT = 0.3
FINAL_WEIGHT = 0.7


def _require(data: dict, fields: dict):
    for key, label in fields.items():
        if not data.get(key):
            raise ValueError(f"Vui lòng nhập {label}.")


def _list(collection: str, *sort_keys: str):
    cursor = get_connection()[collection].find({}, {"_id": 0})
    return list(cursor.sort([(k, ASCENDING) for k in sort_keys]))


def count_all() -> dict:
    db = get_connection()
    return {name: db[name].count_documents({}) for name in ("students", "courses", "scores", "users")}


# ---------- Sinh viên ----------
def list_students():
    return _list("students", "student_code")


def save_student(data: dict, is_new: bool, create_account: bool = False):
    db = get_connection()
    data = dict(data)
    data["student_code"] = data.get("student_code", "").upper()
    _require(data, {"student_code": "mã sinh viên", "full_name": "họ và tên"})
    code = data["student_code"]

    if is_new:
        if db.students.find_one({"student_code": code}):
            raise ValueError(f"Mã sinh viên {code} đã tồn tại.")
        db.students.insert_one(data)
        if create_account and not db.users.find_one({"username": code}):
            db.users.insert_one({
                "username": code,
                "password": DEFAULT_PASSWORD,
                "full_name": data["full_name"],
                "role": "student",
            })
    else:
        db.students.update_one({"student_code": code}, {"$set": data})
        db.users.update_one(
            {"username": code, "role": "student"},
            {"$set": {"full_name": data["full_name"]}},
        )


def delete_student(student_code: str):
    """Xóa hồ sơ, kèm bảng điểm và tài khoản sinh viên tương ứng."""
    db = get_connection()
    db.scores.delete_many({"student_code": student_code})
    db.users.delete_one({"username": student_code, "role": "student"})
    db.students.delete_one({"student_code": student_code})


# ---------- Môn học ----------
def list_courses():
    return _list("courses", "subject_code")


def save_course(data: dict, is_new: bool):
    db = get_connection()
    data = dict(data)
    data["subject_code"] = data.get("subject_code", "").upper()
    _require(data, {"subject_code": "mã môn", "subject_name": "tên môn học"})

    for key, label in (("total_periods", "Số tiết"), ("credits", "Số tín chỉ")):
        try:
            data[key] = int(data.get(key, ""))
        except ValueError:
            raise ValueError(f"{label} phải là số nguyên.") from None
        if data[key] <= 0:
            raise ValueError(f"{label} phải lớn hơn 0.")

    code = data["subject_code"]
    if is_new:
        if db.courses.find_one({"subject_code": code}):
            raise ValueError(f"Mã môn {code} đã tồn tại.")
        db.courses.insert_one(data)
    else:
        db.courses.update_one({"subject_code": code}, {"$set": data})
        metadata = {
            "subject_name": data["subject_name"],
            "credits": data["credits"],
            "knowledge_block": data.get("knowledge_block", ""),
        }
        db.scores.update_many({"subject_code": code}, {"$set": metadata})


def delete_course(subject_code: str):
    db = get_connection()
    used = db.scores.count_documents({"subject_code": subject_code})
    if used:
        raise ValueError(f"Môn {subject_code} đang có {used} bản ghi điểm, không thể xóa.")
    db.courses.delete_one({"subject_code": subject_code})


# ---------- Điểm ----------
def list_scores():
    names = {s["student_code"]: s.get("full_name", "") for s in list_students()}
    subjects = {c["subject_code"]: c.get("subject_name", "") for c in list_courses()}
    rows = _list("scores", "student_code", "semester", "subject_code")
    for row in rows:
        row["full_name"] = names.get(row["student_code"], "-")
        row["subject_name"] = subjects.get(row["subject_code"], "-")
    return rows


def _parse_score(value: str, label: str) -> float:
    try:
        score = float(str(value).replace(",", "."))
    except ValueError:
        raise ValueError(f"{label} phải là số.") from None
    if not 0 <= score <= 10:
        raise ValueError(f"{label} phải nằm trong khoảng 0 đến 10.")
    return score


def save_score(data: dict, is_new: bool):
    db = get_connection()
    _require(data, {"student_code": "sinh viên", "subject_code": "môn học", "semester": "học kỳ"})
    key = {k: data[k] for k in ("student_code", "subject_code", "semester")}
    course = db.courses.find_one(
        {"subject_code": key["subject_code"]},
        {"_id": 0, "subject_name": 1, "credits": 1, "knowledge_block": 1},
    )
    if course is None:
        raise ValueError(f"Không tìm thấy môn học {key['subject_code']}.")
    midterm = _parse_score(data.get("midterm_score", ""), "Điểm giữa kỳ")
    final = _parse_score(data.get("final_score", ""), "Điểm cuối kỳ")
    values = {
        "subject_name": course.get("subject_name", key["subject_code"]),
        "credits": course.get("credits", 3),
        "knowledge_block": course.get("knowledge_block", ""),
        "midterm_score": midterm,
        "final_score": final,
        "total_score": round(midterm * MIDTERM_WEIGHT + final * FINAL_WEIGHT, 1),
    }

    if is_new:
        if db.scores.find_one(key):
            raise ValueError("Sinh viên đã có điểm môn này trong học kỳ đã chọn.")
        db.scores.insert_one({**key, **values})
    else:
        db.scores.update_one(key, {"$set": values})


def delete_score(student_code: str, subject_code: str, semester: str):
    get_connection().scores.delete_one(
        {"student_code": student_code, "subject_code": subject_code, "semester": semester}
    )


# ---------- Tài khoản ----------
def list_users():
    cursor = get_connection().users.find({}, {"_id": 0, "password": 0})
    return list(cursor.sort([("username", ASCENDING)]))


def save_user(data: dict, is_new: bool, current_username: str):
    db = get_connection()
    data = dict(data)
    data["username"] = data.get("username", "").upper()
    _require(data, {"username": "tài khoản", "full_name": "họ và tên", "role": "vai trò"})
    if data["role"] not in ROLES:
        raise ValueError("Vai trò không hợp lệ.")
    username = data["username"]

    if is_new:
        _require(data, {"password": "mật khẩu"})
        if db.users.find_one({"username": username}):
            raise ValueError(f"Tài khoản {username} đã tồn tại.")
        db.users.insert_one(data)
        return

    if username == current_username and data["role"] != "admin":
        raise ValueError("Bạn không thể tự bỏ quyền admin của chính mình.")
    if not data.get("password"):
        data.pop("password", None)  # để trống = giữ mật khẩu cũ
    db.users.update_one({"username": username}, {"$set": data})
    if data["role"] == "student":
        db.students.update_one({"student_code": username}, {"$set": {"full_name": data["full_name"]}})


def delete_user(username: str, current_username: str):
    if username == current_username:
        raise ValueError("Không thể xóa tài khoản đang đăng nhập.")
    get_connection().users.delete_one({"username": username})
