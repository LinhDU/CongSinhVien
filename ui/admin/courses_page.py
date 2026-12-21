from repositories import admin_repo as repo
from .crud_page import CrudPage


class CoursesPage(CrudPage):
    item_name = "môn học"
    columns = [
        {"key": "subject_code", "label": "MÃ MÔN", "weight": 2, "align": "w", "role": "code"},
        {"key": "subject_name", "label": "TÊN MÔN HỌC", "weight": 5, "align": "w", "role": "title", "wrap": 250},
        {
            "key": "total_periods",
            "label": "SỐ TIẾT\nHỌC",
            "weight": 2,
            "align": "e",
            "role": "metric",
            "format": lambda v, _r: f"{v}" if v not in (None, "") else "-",
        },
        {"key": "credits", "label": "TÍN\nCHỈ", "weight": 1, "align": "e", "role": "mono_muted"},
        {"key": "knowledge_block", "label": "KHỐI KIẾN THỨC", "weight": 4, "align": "w", "role": "muted", "wrap": 210},
    ]

    def fetch(self):
        return repo.list_courses()

    def form_fields(self, row):
        return [
            {"key": "subject_code", "label": "Mã môn *", "locked": bool(row)},
            {"key": "subject_name", "label": "Tên môn học *"},
            {"key": "total_periods", "label": "Số tiết *"},
            {"key": "credits", "label": "Số tín chỉ *"},
            {"key": "knowledge_block", "label": "Khối kiến thức"},
        ]

    def save(self, data, is_new):
        repo.save_course(data, is_new)

    def delete(self, row):
        repo.delete_course(row["subject_code"])

    def delete_message(self, row):
        return f"Xóa môn {row['subject_code']} - {row.get('subject_name', '')}?"