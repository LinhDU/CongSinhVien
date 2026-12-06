from config.database import get_connection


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


def get_scores(student_code: str | None = None):
    db = get_connection()
    pipeline = []

    if student_code:
        pipeline.append({
            "$match": {"student_code": student_code.strip().upper()}
        })

    pipeline.extend([
        {
            "$lookup": {
                "from": "students",
                "localField": "student_code",
                "foreignField": "student_code",
                "as": "student_info"
            }
        },
        {"$unwind": "$student_info"},
        {
            "$lookup": {
                "from": "courses",
                "localField": "subject_code",
                "foreignField": "subject_code",
                "as": "course_info"
            }
        },
        {"$unwind": "$course_info"},
        {
            "$project": {
                "_id": 0,
                "student_code": 1,
                "subject_code": 1,
                "semester": 1,
                "midterm_score": 1,
                "final_score": 1,
                "total_score": 1,
                "full_name": "$student_info.full_name",
                "subject_name": "$course_info.subject_name",
                "credits": "$course_info.credits",
                "total_periods": "$course_info.total_periods"
            }
        }
    ])

    return list(db.scores.aggregate(pipeline))


def get_student_profile(student_code: str):
    db = get_connection()
    student = db.students.find_one(
        {"student_code": student_code.strip().upper()},
        {"_id": 0}
    )
    return student