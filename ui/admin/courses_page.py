from repositories import admin_repo as repo
from .crud_page import CrudPage
from .components import THEME
import customtkinter as ctk

DEFAULT_MAJOR = "Công nghệ thông tin"
MAJORS = [
    "Công nghệ thông tin",
    "Khoa học máy tính",
    "Kỹ thuật phần mềm",
    "Hệ thống thông tin",
    "An toàn thông tin",
    "Trí tuệ nhân tạo",
    "Khoa học dữ liệu",
]

def _get_majors(row) -> list[str]:
    majors = row.get("majors")
    if isinstance(majors, list) and majors:
        return [str(m).strip() for m in majors if str(m).strip()]
    old = str(row.get("major") or "").strip()
    return [old] if old else [DEFAULT_MAJOR]

class CoursesPage(CrudPage):
    item_name = "môn học"
    selected_major = DEFAULT_MAJOR
    columns = [
        {"key": "subject_code", "label": "MÃ MÔN", "weight": 2, "align": "w", "role": "code"},
        {"key": "subject_name", "label": "TÊN MÔN HỌC", "weight": 4, "align": "w", "role": "title", "wrap": 185},
        {
            "key": "total_periods",
            "label": "SỐ TIẾT\nHỌC",
            "weight": 2,
            "align": "e",
            "role": "metric",
            "format": lambda v, _r: f"{v}" if v not in (None, "") else "-",
        },
        {"key": "credits", "label": "TÍN\nCHỈ", "weight": 1, "align": "e", "role": "mono_muted"},
        {"key": "classroom", "label": "PHÒNG\nHỌC", "weight": 2, "align": "w", "role": "mono_muted"},
        {"key": "teacher_display", "label": "GIẢNG VIÊN", "weight": 3, "align": "w", "role": "normal", "wrap": 135},
        {"key": "knowledge_block", "label": "KHỐI KIẾN THỨC", "weight": 3, "align": "w", "role": "muted", "wrap": 135},
    ]

    def fetch(self):
        teachers = {
            u["username"]: u.get("full_name", "")
            for u in repo.list_users()
            if u.get("role") == "teacher"
        }
        rows = repo.list_courses()
        for r in rows:
            code = str(r.get("teacher_code", "")).strip().upper()
            name = teachers.get(code, "")
            r["teacher_display"] = f"{code} - {name}" if name else (code or "-")
        return rows

    def form_fields(self, row):
        default_majors = _get_majors(row) if row else (
            [self.selected_major] if self.selected_major != "Tất cả ngành" else [DEFAULT_MAJOR]
        )
        return [
            {"key": "subject_code", "label": "Mã môn *", "locked": bool(row)},
            {"key": "subject_name", "label": "Tên môn học *"},
            {"key": "total_periods", "label": "Số tiết *"},
            {"key": "credits", "label": "Số tín chỉ *"},
            {"key": "classroom", "label": "Phòng học"},
            {"key": "teacher_code", "label": "Giảng viên (mã giảng viên)"},
            {"key": "majors", "label": "Ngành học * (chọn nhiều)", "multi_check": MAJORS, "default": default_majors},
            {"key": "knowledge_block", "label": "Khối kiến thức"},
        ]

    def build_filters(self, toolbar):
        ctk.CTkLabel(
            toolbar,
            text="Ngành:",
            font=("Segoe UI", 12, "bold"),
            text_color=THEME["text_secondary"],
        ).pack(side="left", padx=(6, 6), pady=12)

        self.major_menu = ctk.CTkOptionMenu(
            toolbar,
            values=["Tất cả ngành", *MAJORS],
            width=210,
            height=36,
            corner_radius=6,
            fg_color=THEME["background"],
            button_color=THEME["primary"],
            button_hover_color=THEME["primary_hover"],
            text_color=THEME["text_primary"],
            dropdown_fg_color=THEME["surface"],
            dropdown_text_color=THEME["text_primary"],
            command=self._on_major_change,
        )
        self.major_menu.set(self.selected_major)
        self.major_menu.pack(side="left", pady=12)

    def _on_major_change(self, value):
        self.selected_major = value
        self.page = 1
        self.render()

    def matches_filter(self, row):
        if self.selected_major == "Tất cả ngành":
            return True
        return self.selected_major in _get_majors(row)

    def save(self, data, is_new):
        data = dict(data)
        if not data.get("majors"):
            raise ValueError("Vui lòng chọn ít nhất 1 ngành học.")
        data["classroom"] = data.get("classroom", "").strip().upper()
        data["teacher_code"] = data.get("teacher_code", "").strip().upper()
        repo.save_course(data, is_new)

    def delete(self, row):
        repo.delete_course(row["subject_code"])

    def delete_message(self, row):
        return f"Xóa môn {row['subject_code']} - {row.get('subject_name', '')}?"