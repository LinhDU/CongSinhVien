import certifi
from pymongo import MongoClient, ASCENDING

MONGO_URI = "mongodb+srv://hoangthuong0615_db_user:88888888@cluster0.iztcvwy.mongodb.net/?retryWrites=true&w=majority"
DB_NAME = "cong_sinh_vien"

_client = None


def get_connection():
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI, tlsCAFile=certifi.where(), tlsAllowInvalidCertificates=True)
    return _client[DB_NAME]


def init_temp_db():
    db = get_connection()

    # Tạo Unique Index
    db.users.create_index([("username", ASCENDING)], unique=True)
    db.students.create_index([("student_code", ASCENDING)], unique=True)
    db.courses.create_index([("subject_code", ASCENDING)], unique=True)
    db.scores.create_index(
        [("student_code", ASCENDING), ("subject_code", ASCENDING), ("semester", ASCENDING)],
        unique=True
    )

    # 1. Khởi tạo tài khoản đăng nhập nếu chưa có
    if db.users.count_documents({}) == 0:
        db.users.insert_many([
            {"username": "A47183", "password": "123456", "full_name": "Dư Khánh Linh", "role": "student"},
            {"username": "A48701", "password": "123456", "full_name": "Hoàng Thị Thương", "role": "student"},
            {"username": "GV001", "password": "123456", "full_name": "ThS. Nguyễn Văn Minh", "role": "teacher"},
            {"username": "ADMIN", "password": "123456", "full_name": "Quản trị viên Đào tạo", "role": "admin"},
        ])

    # 2. Khởi tạo hồ sơ sinh viên mẫu nếu chưa có (không ghi đè hồ sơ đã sửa)
    students_data = [
        {
            "student_code": "A47183",
            "full_name": "Dư Khánh Linh",
            "citizen_id": "033305005371",
            "class_name": "TT3601",
            "cohort": "Khóa 36",
            "position": "-",
            "target_group": "-",
            "youth_union": "-",
            "union_date": "-",
            "party": "-",
            "party_date": "-",
            "training_type": "Chính quy",
            "advisor": "-",
            "advisor_contact": "-",
            "ethnicity": "-",
            "religion": "-",
            "country": "Việt Nam",
            "province": "Hưng Yên",
            "ward": "Đường Hào",
            "mobile": "0989162418",
            "phone": "0989162418",
            "email": "dulinh205@gmail.com",
        },
        {
            "student_code": "A48701",
            "full_name": "Hoàng Thị Thương",
            "citizen_id": "-",
            "class_name": "TT3601",
            "cohort": "Khóa 36",
            "position": "-",
            "target_group": "-",
            "youth_union": "-",
            "union_date": "-",
            "party": "-",
            "party_date": "-",
            "training_type": "Chính quy",
            "advisor": "-",
            "advisor_contact": "-",
            "ethnicity": "-",
            "religion": "-",
            "country": "Việt Nam",
            "province": "Thanh Hóa",
            "ward": "Hoằng Thanh",
            "mobile": "0912345678",
            "phone": "0912345678",
            "email": "thuonght.sv@thanglong.edu.vn",
        },
    ]

    for sv in students_data:
        db.students.update_one(
            {"student_code": sv["student_code"]},
            {"$setOnInsert": sv},
            upsert=True
        )

    # 3. Khởi tạo danh mục môn học nếu chưa có
    if db.courses.count_documents({}) == 0:
        db.courses.insert_many([
            {
                "subject_code": "CS301",
                "subject_name": "Lập trình Python ứng dụng",
                "total_periods": 60,
                "credits": 3,
                "knowledge_block": "Kiến thức chuyên ngành",
            },
            {
                "subject_code": "DB204",
                "subject_name": "Hệ quản trị CSDL NoSQL",
                "total_periods": 45,
                "credits": 3,
                "knowledge_block": "Kiến thức cơ sở ngành",
            },
            {
                "subject_code": "SE302",
                "subject_name": "Kiểm thử và Đảm bảo chất lượng phần mềm",
                "total_periods": 45,
                "credits": 3,
                "knowledge_block": "Kiến thức chuyên ngành",
            },
        ])

    # 4. Khởi tạo bảng điểm mẫu nếu chưa có
    if db.scores.count_documents({}) == 0:
        db.scores.insert_many([
            {
                "student_code": "A47183",
                "subject_code": "CS301",
                "semester": "HK1 2026-2027",
                "midterm_score": 8.5,
                "final_score": 9.0,
                "total_score": 8.8,
            },
            {
                "student_code": "A47183",
                "subject_code": "DB204",
                "semester": "HK1 2026-2027",
                "midterm_score": 8.0,
                "final_score": 8.5,
                "total_score": 8.3,
            },
        ])

    # 5. Khởi tạo hồ sơ giảng viên nếu chưa có (không ghi đè hồ sơ đã sửa)
    db.teachers.create_index([("teacher_code", ASCENDING)], unique=True)
    db.teachers.update_one(
        {"teacher_code": "GV001"},
        {"$setOnInsert": {
            "teacher_code": "GV001",
            "full_name": "ThS. Nguyễn Văn Minh",
            "department": "Công nghệ thông tin",
            "position": "Giảng viên",
            "degree": "Thạc sĩ",
            "academic_rank": "-",
            "specialization": "Công nghệ phần mềm",
            "contract_type": "Cơ hữu",
            "start_date": "01/09/2018",
            "office": "P.A701",
            "dob": "15/03/1985",
            "gender": "Nam",
            "mobile": "0900000001",
            "email": "minhnv@example.com",
            "province": "Hà Nội",
            "country": "Việt Nam",
        }},
        upsert=True,
    )
        # 6. Khởi tạo lớp học phần mẫu cho giảng viên nếu chưa có
    db.class_sections.create_index([("class_code", ASCENDING)], unique=True)
    if db.class_sections.count_documents({}) == 0:
        db.class_sections.insert_many([
            {
                "class_id": "CLS001",
                "class_code": "CS30101",
                "section_code": "CS30101",
                "subject_code": "CS301",
                "class_name": "TT3601",
                "semester": "HK1 2026-2027",
                "schedule": "Thứ 2 (1-3)",
                "room": "A1-302",
                "classroom": "A1-302",
                "teacher_code": "GV001",
                "student_codes": ["A47183", "A48701"],
            },
            {
                "class_id": "CLS002",
                "class_code": "DB20401",
                "section_code": "DB20401",
                "subject_code": "DB204",
                "class_name": "TT3601",
                "semester": "HK1 2026-2027",
                "schedule": "Thứ 4 (4-6)",
                "room": "A2-205",
                "classroom": "A2-205",
                "teacher_code": "GV001",
                "student_codes": ["A47183", "A48701"],
            },
        ])

    print("✅ Đã đồng bộ dữ liệu MongoDB Atlas thành công!")