from repositories import admin_repo as repo
from .crud_page import CrudPage


class ScoresPage(CrudPage):
    item_name = "bản ghi điểm"
    columns = [
        {"key": "student_code", "label": "MÃ SV", "weight": 2, "align": "w", "role": "code"},
        {"key": "full_name", "label": "HỌ VÀ TÊN", "weight": 3, "align": "w", "role": "title", "wrap": 150},
        {"key": "subject_code", "label": "MÃ MÔN", "weight": 2, "align": "w", "role": "mono_muted"},
        {"key": "subject_name", "label": "MÔN HỌC", "weight": 4, "align": "w", "role": "normal", "wrap": 190},
        {"key": "semester", "label": "HỌC KỲ", "weight": 2, "align": "w", "role": "mono_muted", "wrap": 95},
        {"key": "midterm_score", "label": "GIỮA KỲ", "weight": 2, "align": "e", "role": "mono_muted"},
        {"key": "final_score", "label": "CUỐI KỲ", "weight": 2, "align": "e", "role": "mono_muted"},
        {"key": "total_score", "label": "TỔNG KẾT", "weight": 2, "align": "e", "role": "metric"},
    ]

    def fetch(self):
        return repo.list_scores()

    def form_fields(self, row):
        students = [f"{s['student_code']} - {s.get('full_name', '')}" for s in repo.list_students()]
        courses = [f"{c['subject_code']} - {c.get('subject_name', '')}" for c in repo.list_courses()]
        locked = bool(row)
        return [
            {"key": "student_code", "label": "Sinh viên *", "options": students, "locked": locked},
            {"key": "subject_code", "label": "Môn học *", "options": courses, "locked": locked},
            {"key": "semester", "label": "Học kỳ * (ví dụ: HK1 2026-2027)", "locked": locked},
            {"key": "midterm_score", "label": "Điểm giữa kỳ (0 - 10) *"},
            {"key": "final_score", "label": "Điểm cuối kỳ (0 - 10) *"},
        ]

    def save(self, data, is_new):
        repo.save_score(data, is_new)

    def delete(self, row):
        repo.delete_score(row["student_code"], row["subject_code"], row["semester"])

    def delete_message(self, row):
        return f"Xóa điểm môn {row['subject_code']} ({row['semester']}) của {row['student_code']}?"