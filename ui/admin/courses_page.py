from repositories import admin_repo as repo
from .crud_page import CrudPage
from .components import THEME
import customtkinter as ctk
import tkinter as tk

from .components import THEME, make_badge, make_button

ACADEMIC_YEARS = ["Tất cả năm", "2026-2027", "2025-2026", "2024-2025"]
TERM_MAP = {
    "Tất cả kỳ": "",
    "Học kỳ 1": "HK1",
    "Học kỳ 2": "HK2",
    "Học kỳ 3": "HK3",
    "HKHE": "HKHE",
    "Học kỳ tăng cường": "HKTC",
}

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
    selected_year = "Tất cả năm"
    selected_term = "Tất cả kỳ"
    _course_semesters = {}
    columns = [
        {"key": "subject_code", "label": "MÃ MÔN", "weight": 2, "align": "w", "role": "code", "link": "open_course_classes"},
        {"key": "subject_name", "label": "TÊN MÔN HỌC", "weight": 4, "align": "w", "role": "normal", "wrap": 185},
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

    def open_course_classes(self, course_row):
        subject_code = course_row["subject_code"]
        subject_name = course_row.get("subject_name", "")

        # Ẩn bảng danh mục môn học
        self.toolbar.pack_forget()
        self.toast_frame.pack_forget()
        self.pager.pack_forget()
        self.table_card.pack_forget()

        self.class_view = ctk.CTkFrame(self, fg_color="transparent")
        self.class_view.pack(fill="both", expand=True)

        # Lấy khóa học của từng sinh viên từ collection students
        cohorts = {
            s["student_code"]: s.get("cohort") or "-"
            for s in repo.list_students()
        }

        # Gom sinh viên đăng ký theo lớp học phần (mặc định: {subject_code}01, vd CS30101)
        sections: dict[str, dict[str, dict]] = {}
        for sc in repo.list_scores():
            if sc.get("subject_code") != subject_code:
                continue
            if not self._semester_matches(str(sc.get("semester", ""))):
                continue
            sec_code = str(sc.get("section_code") or f"{subject_code}01").strip().upper()
            sv_code = sc["student_code"]
            sections.setdefault(sec_code, {})[sv_code] = {
                "student_code": sv_code,
                "full_name": sc.get("full_name") or "-",
                "cohort": cohorts.get(sv_code, "-"),
                "midterm_score": sc.get("midterm_score"),
                "final_score": sc.get("final_score"),
                "total_score": sc.get("total_score"),
            }

        # Thanh tiêu đề trên cùng
        top = ctk.CTkFrame(
            self.class_view,
            fg_color=THEME["surface"],
            border_width=1,
            border_color=THEME["border"],
            corner_radius=12,
        )
        top.pack(fill="x", pady=(0, 12))

        make_button(
            top, "← Danh mục môn", self._close_course_classes,
            width=142, height=34, outline=True, side="left", padx=(14, 12), pady=12,
        )
        ctk.CTkLabel(
            top,
            text=f"{subject_code} - {subject_name}",
            font=("Segoe UI", 14, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left", padx=(0, 10))
        make_badge(top, f"{len(sections)} lớp").pack(side="left")

        scroll = ctk.CTkScrollableFrame(
            self.class_view,
            fg_color="transparent",
            scrollbar_button_color="#D4D4D8",
            scrollbar_button_hover_color="#A1A1AA",
        )
        scroll.pack(fill="both", expand=True)

        if not sections:
            empty = ctk.CTkFrame(
                scroll,
                fg_color=THEME["surface"],
                border_width=1,
                border_color=THEME["border"],
                corner_radius=12,
            )
            empty.pack(fill="x")
            ctk.CTkLabel(
                empty,
                text="Chưa có lớp hoặc sinh viên đăng ký môn học này trong kỳ đã chọn.",
                font=("Segoe UI", 13),
                text_color=THEME["text_secondary"],
            ).pack(pady=40)
            return

        cols = [
            ("STT", 1, "center"),
            ("MÃ SINH VIÊN", 2, "w"),
            ("HỌ VÀ TÊN", 5, "w"),
            ("KHÓA", 2, "w"),
            ("", 1, "center"),
        ]
        for sec_code in sorted(sections.keys()):
            students = sorted(sections[sec_code].values(), key=lambda x: x["student_code"])
            card = ctk.CTkFrame(
                scroll,
                fg_color=THEME["surface"],
                border_width=1,
                border_color=THEME["border"],
                corner_radius=12,
            )
            card.pack(fill="x", pady=(0, 12))

            sec_bar = ctk.CTkFrame(card, fg_color="transparent")
            sec_bar.pack(fill="x", padx=16, pady=12)
            ctk.CTkLabel(
                sec_bar,
                text=f"Lớp {sec_code}",
                font=("Consolas", 14, "bold"),
                text_color=THEME["text_primary"],
            ).pack(side="left", padx=(0, 10))
            make_badge(sec_bar, f"{len(students)} sinh viên").pack(side="left")

            hdr = ctk.CTkFrame(card, fg_color=THEME["background"], corner_radius=0)
            hdr.pack(fill="x", padx=2)
            for i, (title, weight, align) in enumerate(cols):
                hdr.grid_columnconfigure(i, weight=weight, uniform="cls_sv")
                ctk.CTkLabel(
                    hdr, text=title,
                    font=("Segoe UI", 10, "bold"),
                    text_color=THEME["text_secondary"],
                    anchor=align,
                ).grid(row=0, column=i, padx=14, pady=9, sticky="ew")
            ctk.CTkFrame(card, height=1, fg_color=THEME["border"]).pack(fill="x")

            for idx, sv in enumerate(students, start=1):
                row = ctk.CTkFrame(
                    card,
                    fg_color=THEME["surface"] if idx % 2 else THEME["row_alt"],
                    corner_radius=0,
                )
                row.pack(fill="x", padx=2)
                for i, (_, weight, _) in enumerate(cols):
                    row.grid_columnconfigure(i, weight=weight, uniform="cls_sv")

                ctk.CTkLabel(
                    row, text=str(idx),
                    font=("Consolas", 12), text_color=THEME["text_secondary"], anchor="center",
                ).grid(row=0, column=0, padx=14, pady=10, sticky="ew")
                ctk.CTkLabel(
                    row, text=sv["student_code"],
                    font=("Consolas", 12, "bold"), text_color=THEME["primary"], anchor="w",
                ).grid(row=0, column=1, padx=14, pady=10, sticky="ew")
                ctk.CTkLabel(
                    row, text=sv["full_name"],
                    font=("Segoe UI", 12), text_color=THEME["text_primary"], anchor="w",
                ).grid(row=0, column=2, padx=14, pady=10, sticky="ew")
                ctk.CTkLabel(
                    row, text=sv["cohort"],
                    font=("Segoe UI", 12), text_color=THEME["text_secondary"], anchor="w",
                ).grid(row=0, column=3, padx=14, pady=10, sticky="ew")

                detail = ctk.CTkFrame(card, fg_color=THEME["row_alt"], corner_radius=0)

                # Khung viền ngoài 1px sắc nét bằng tk.Frame
                table_wrap = tk.Frame(detail, bg="#D4D4D8")
                table_wrap.pack(fill="x", padx=(36, 20), pady=12)

                sub_cols = [
                    ("STT", 1, "center"),
                    ("Tên thành phần", 4, "w"),
                    ("Trọng số", 2, "center"),
                    ("Điểm lần 1", 2, "center"),
                    ("Điểm lần 2", 2, "center"),
                    ("Điểm lần 3", 2, "center"),
                ]

                # Hàng tiêu đề đỏ + vạch kẻ dọc mảnh màu #A83232
                hdr_sub = tk.Frame(table_wrap, bg="#A83232")
                hdr_sub.pack(fill="x", padx=1, pady=(1, 0))
                for ci, (t, w, al) in enumerate(sub_cols):
                    hdr_sub.grid_columnconfigure(ci, weight=w, uniform=f"sub_{sec_code}_{idx}")
                    cell = tk.Frame(hdr_sub, bg=THEME["primary"], height=36)
                    cell.grid(row=0, column=ci, sticky="ew", padx=(1 if ci else 0, 0))
                    cell.pack_propagate(False)
                    tk.Label(
                        cell, text=t,
                        bg=THEME["primary"], fg="#FFFFFF",
                        font=("Segoe UI", 10, "bold"),
                        anchor=al,
                    ).pack(fill="both", expand=True, padx=14 if al == "w" else 6)

                # Các hàng dữ liệu + kẻ ngang/dọc 1px màu #D4D4D8
                body_sub = tk.Frame(table_wrap, bg="#D4D4D8")
                body_sub.pack(fill="x", padx=1, pady=(0, 1))
                def _fmt(v):
                    return "" if v in (None, "") else str(v)

                sub_rows = [
                    ("1", "Điểm quá trình", "60%", _fmt(sv.get("midterm_score")), "", ""),
                    ("2", "Cuối kỳ", "40%", _fmt(sv.get("final_score")), "", ""),
                    ("3", "Tổng kết", "", _fmt(sv.get("total_score")), "", ""),
                ]
                for ci, (_, w, _) in enumerate(sub_cols):
                    body_sub.grid_columnconfigure(ci, weight=w, uniform=f"sub_{sec_code}_{idx}")
                for ri, vals in enumerate(sub_rows):
                    for ci, (_, _, al) in enumerate(sub_cols):
                        cell = tk.Frame(body_sub, bg=THEME["surface"], height=34)
                        cell.grid(
                            row=ri, column=ci, sticky="ew",
                            padx=(1 if ci else 0, 0), pady=(1, 0),
                        )
                        cell.pack_propagate(False)
                        tk.Label(
                            cell, text=vals[ci],
                            bg=THEME["surface"],
                            fg=THEME["primary"] if (ri == 2 and ci == 3) else THEME["text_primary"],
                            font=("Segoe UI", 10, "bold" if ri == 2 and ci in (1, 3) else "normal"),
                            anchor=al,
                        ).pack(fill="both", expand=True, padx=14 if al == "w" else 6)

                def _make_toggle(btn_ref, box_ref, sep_ref):
                    state = {"open": False}
                    def _toggle():
                        state["open"] = not state["open"]
                        if state["open"]:
                            box_ref.pack(fill="x", padx=2, before=sep_ref)
                            btn_ref.configure(text="▲", text_color=THEME["primary"])
                        else:
                            box_ref.pack_forget()
                            btn_ref.configure(text="▼", text_color=THEME["text_secondary"])
                    return _toggle

                toggle_btn = ctk.CTkButton(
                    row, text="▼", width=30, height=28,
                    corner_radius=6,
                    fg_color="transparent", hover_color=THEME["primary_light"],
                    text_color=THEME["text_secondary"], font=("Segoe UI", 11),
                )
                toggle_btn.grid(row=0, column=4, padx=10, pady=8)

                sep = ctk.CTkFrame(card, height=1, fg_color=THEME["divider"])
                sep.pack(fill="x")
                toggle_btn.configure(command=_make_toggle(toggle_btn, detail, sep))

    def _close_course_classes(self):
        if hasattr(self, "class_view") and self.class_view.winfo_exists():
            self.class_view.destroy()
        self.toolbar.pack(fill="x", pady=(0, 12))
        self.pager.pack(side="bottom", fill="x", pady=(10, 0))
        self.table_card.pack(fill="both", expand=True)

    def fetch(self):
        try:
            if hasattr(repo, "list_teachers"):
                teacher_docs = repo.list_teachers()
            else:
                from config.database import DB_NAME, get_connection
                conn = get_connection()
                if isinstance(conn, tuple):
                    db = conn[-1]
                elif hasattr(conn, "list_collection_names"):
                    db = conn
                else:
                    db = conn[DB_NAME]
                col = "teacher" if "teacher" in db.list_collection_names() else "teachers"
                teacher_docs = list(db[col].find())
        except Exception as err:
            print("Lỗi đọc bảng teacher:", err)
            teacher_docs = []

        teachers = {
            str(t.get("teacher_code") or t.get("username") or "").strip().upper(): (
                t.get("full_name") or t.get("name") or ""
            )
            for t in teacher_docs
        }
        self._course_semesters = {}
        for sc in repo.list_scores():
            self._course_semesters.setdefault(sc["subject_code"], set()).add(
                str(sc.get("semester", "")).strip()
            )
        rows = repo.list_courses()
        for r in rows:
            code = str(r.get("teacher_code", "")).strip().upper()
            name = teachers.get(code, "")
            r["teacher_display"] = f"{code} - {name}" if name else (code or "-")
        return rows

    def form_fields(self, row):
        year_choices = [y for y in ACADEMIC_YEARS if y != "Tất cả năm"]
        term_choices = [t for t, code in TERM_MAP.items() if code]

        rec_sem = str((row or {}).get("recommended_semester") or (row or {}).get("semester") or "").upper()
        default_year = next((y for y in year_choices if y in rec_sem), None)
        if not default_year:
            default_year = self.selected_year if self.selected_year in year_choices else year_choices[0]

        default_term = next((t for t in term_choices if TERM_MAP[t] in rec_sem), None)
        if not default_term:
            default_term = self.selected_term if self.selected_term in term_choices else term_choices[0]

        default_majors = _get_majors(row) if row else (
            [self.selected_major] if self.selected_major != "Tất cả ngành" else [DEFAULT_MAJOR]
        )
        return [
            {"key": "subject_code", "label": "Mã môn *"},
            {"key": "subject_name", "label": "Tên môn học *"},
            {"key": "total_periods", "label": "Số tiết *", "half": True},
            {"key": "credits", "label": "Số tín chỉ *", "half": True},
            {"key": "academic_year", "label": "Năm học *", "option_menu": year_choices, "default": default_year, "half": True},
            {"key": "term_label", "label": "Học kỳ *", "option_menu": term_choices, "default": default_term, "half": True},
            {"key": "classroom", "label": "Phòng học", "half": True},
            {"key": "teacher_code", "label": "Giảng viên (mã GV)", "half": True},
            {"key": "majors", "label": "Ngành học * (chọn nhiều)", "multi_check": MAJORS, "default": default_majors},
            {"key": "knowledge_block", "label": "Khối kiến thức"},
        ]

    def _make_filter_menu(self, parent, values, width, current, on_change):
        menu = ctk.CTkOptionMenu(
            parent,
            values=values,
            width=width,
            height=36,
            corner_radius=6,
            fg_color=THEME["primary"],
            button_color=THEME["primary"],
            button_hover_color=THEME["primary_hover"],
            text_color="#FFFFFF",
            dropdown_fg_color=THEME["surface"],
            dropdown_text_color=THEME["text_primary"],
            command=on_change,
        )
        menu.set(current)
        return menu

    def build_filters(self, toolbar):
        self.search_entry.configure(width=190)

        self.year_menu = self._make_filter_menu(
            toolbar, ACADEMIC_YEARS, 118, self.selected_year, self._on_year_change
        )
        self.year_menu.pack(side="left", padx=(0, 8), pady=12)

        self.term_menu = self._make_filter_menu(
            toolbar, list(TERM_MAP.keys()), 152, self.selected_term, self._on_term_change
        )
        self.term_menu.pack(side="left", padx=(0, 10), pady=12)

        ctk.CTkLabel(
            toolbar,
            text="Ngành:",
            font=("Segoe UI", 12, "bold"),
            text_color=THEME["text_secondary"],
        ).pack(side="left", padx=(0, 6), pady=12)

        self.major_menu = self._make_filter_menu(
            toolbar, ["Tất cả ngành", *MAJORS], 190, self.selected_major, self._on_major_change
        )
        self.major_menu.pack(side="left", pady=12)

    def _on_year_change(self, value):
        self.selected_year = value
        self.page = 1
        self.render()

    def _on_term_change(self, value):
        self.selected_term = value
        self.page = 1
        self.render()

    def _on_major_change(self, value):
        self.selected_major = value
        self.page = 1
        self.render()

    def _semester_matches(self, sem: str) -> bool:
        sem_up = (sem or "").upper()
        if self.selected_year != "Tất cả năm" and self.selected_year not in sem_up:
            return False
        term_code = TERM_MAP.get(self.selected_term, "")
        if term_code and term_code not in sem_up:
            return False
        return True

    def matches_filter(self, row):
        if self.selected_major != "Tất cả ngành" and self.selected_major not in _get_majors(row):
            return False
        if self.selected_year == "Tất cả năm" and self.selected_term == "Tất cả kỳ":
            return True
        sems = set(self._course_semesters.get(row["subject_code"], set()))
        for key in ("semester", "recommended_semester"):
            if row.get(key):
                sems.add(str(row[key]).strip())
        return any(self._semester_matches(s) for s in sems)

    def save(self, data, is_new):
        data = dict(data)
        if not data.get("majors"):
            raise ValueError("Vui lòng chọn ít nhất 1 ngành học.")
        year = str(data.pop("academic_year", "")).strip()
        term_label = str(data.pop("term_label", "")).strip()
        term_code = TERM_MAP.get(term_label, "")
        if year and term_code:
            data["recommended_semester"] = f"{term_code} {year}"
        data["classroom"] = data.get("classroom", "").strip().upper()
        data["teacher_code"] = data.get("teacher_code", "").strip().upper()
        repo.save_course(data, is_new)

    def delete(self, row):
        repo.delete_course(row["subject_code"])

    def delete_message(self, row):
        return f"Xóa môn {row['subject_code']} - {row.get('subject_name', '')}?"