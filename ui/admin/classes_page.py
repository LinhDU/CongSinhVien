import tkinter as tk
import customtkinter as ctk
from config.database import DB_NAME, get_connection
from repositories import admin_repo as repo
from ui.admin.courses_page import _fetch_all_courses, _get_db
from .components import FormDialog, THEME
from tkinter import messagebox
from pymongo.errors import PyMongoError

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

PAGE_SIZE = 12

def _get_majors(row: dict) -> list[str]:
    majors = row.get("majors")
    if isinstance(majors, list) and majors:
        return [str(m).strip() for m in majors if str(m).strip()]
    old = str(row.get("major") or "").strip()
    return [old] if old else [DEFAULT_MAJOR]


def _load_teachers_map() -> dict[str, str]:
    out = {}
    try:
        db = _get_db()
        for t in db["teachers"].find({}, {"_id": 0}):
            code = str(t.get("teacher_code") or "").strip().upper()
            name = str(t.get("full_name") or t.get("name") or "").strip()
            if code and name:
                out[code] = name
        for u in db["users"].find({"role": "teacher"}, {"_id": 0}):
            code = str(u.get("username") or "").strip().upper()
            name = str(u.get("full_name") or u.get("name") or "").strip()
            if code and name and code not in out:
                out[code] = name
    except Exception:
        pass
    return out


class AddClassDialog(ctk.CTkToplevel):
    def __init__(self, parent, subject_code: str, teachers_map: dict[str, str], existing_codes: list[str], on_save):
        super().__init__(parent)
        self.subject_code = subject_code
        self.teachers_map = teachers_map
        self.existing_codes = {c.upper() for c in existing_codes}
        self.on_save = on_save

        self.title("Thêm lớp học")
        self.geometry("450x610")
        self.resizable(False, False)
        self.configure(fg_color=THEME["surface"])
        self.transient(parent.winfo_toplevel())
        self.grab_set()

        self._build_ui()

    def _build_ui(self):
        footer = ctk.CTkFrame(self, fg_color=THEME["surface"])
        footer.pack(side="bottom", fill="x", padx=24, pady=12)

        ctk.CTkButton(
            footer, text="Lưu", width=96, height=36, corner_radius=6,
            fg_color=THEME["primary"], hover_color="#6D0000",
            text_color="#FFFFFF", font=("Segoe UI", 13, "bold"),
            command=self._submit,
        ).pack(side="right")
        ctk.CTkButton(
            footer, text="Hủy", width=88, height=36, corner_radius=6,
            fg_color="#FFFFFF", hover_color="#F7E8E8",
            border_width=1, border_color=THEME["primary"],
            text_color=THEME["primary"], font=("Segoe UI", 13, "bold"),
            command=self.destroy,
        ).pack(side="right", padx=(0, 8))

        tk.Frame(self, height=1, bg=THEME["divider"]).pack(side="bottom", fill="x")

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=(20, 12))

        ctk.CTkLabel(
            body, text="Thêm lớp học",
            font=("Segoe UI", 16, "bold"), text_color=THEME["text_primary"],
        ).pack(anchor="w")
        ctk.CTkFrame(body, width=36, height=3, fg_color=THEME["primary"], corner_radius=2).pack(anchor="w", pady=(4, 12))

        # Mã học phần (khóa)
        ctk.CTkLabel(body, text="Mã học phần *", font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"]).pack(anchor="w")
        self.subject_entry = ctk.CTkEntry(
            body, height=36, corner_radius=6, font=("Consolas", 13),
            fg_color="#F0F0F2", border_color=THEME["border"], text_color=THEME["text_secondary"],
        )
        self.subject_entry.pack(fill="x", pady=(4, 10))
        self.subject_entry.insert(0, self.subject_code)
        self.subject_entry.configure(state="disabled")

        # Tên lớp
        ctk.CTkLabel(body, text="Tên lớp *", font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"]).pack(anchor="w")
        self.section_entry = ctk.CTkEntry(
            body, height=36, corner_radius=6, font=("Consolas", 13),
            fg_color="#F7F7F8", border_color=THEME["border"], text_color=THEME["text_primary"],
            placeholder_text=f"Ví dụ: {self.subject_code}03",
        )
        self.section_entry.pack(fill="x", pady=(4, 10))

        # Phòng học
        ctk.CTkLabel(body, text="Phòng học", font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"]).pack(anchor="w")
        self.room_entry = ctk.CTkEntry(
            body, height=36, corner_radius=6, font=("Consolas", 13),
            fg_color="#F7F7F8", border_color=THEME["border"], text_color=THEME["text_primary"],
            placeholder_text="Ví dụ: A1-302",
        )
        self.room_entry.pack(fill="x", pady=(4, 10))

        # Thứ học
        ctk.CTkLabel(
            body,
            text="Thứ học",
            font=("Segoe UI", 12, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w")
        self.day_menu = ctk.CTkOptionMenu(
            body,
            values=["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật", "-"],
            height=36,
            corner_radius=6,
            fg_color="#F7F7F8",
            button_color="#E5E7EB",
            button_hover_color="#D1D5DB",
            text_color=THEME["text_primary"],
            dropdown_fg_color=THEME["surface"],
            dropdown_text_color=THEME["text_primary"],
        )
        self.day_menu.set("-")
        self.day_menu.pack(fill="x", pady=(4, 10))

        # Giờ học
        ctk.CTkLabel(
            body,
            text="Giờ học",
            font=("Segoe UI", 12, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w")
        self.time_menu = ctk.CTkOptionMenu(
            body,
            values=["1-3", "4-6", "7-9", "10-12", "-"],
            height=36,
            corner_radius=6,
            fg_color="#F7F7F8",
            button_color="#E5E7EB",
            button_hover_color="#D1D5DB",
            text_color=THEME["text_primary"],
            dropdown_fg_color=THEME["surface"],
            dropdown_text_color=THEME["text_primary"],
        )
        self.time_menu.set("-")
        self.time_menu.pack(fill="x", pady=(4, 10))

        # Giảng viên (nhập mã GV -> tự hiện tên)
        ctk.CTkLabel(body, text="Giảng viên (mã GV)", font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"]).pack(anchor="w")
        self.teacher_entry = ctk.CTkEntry(
            body, height=36, corner_radius=6, font=("Consolas", 13),
            fg_color="#F7F7F8", border_color=THEME["border"], text_color=THEME["text_primary"],
            placeholder_text="Ví dụ: GV001",
        )
        self.teacher_entry.pack(fill="x", pady=(4, 4))
        self.teacher_entry.bind("<KeyRelease>", self._on_teacher_code_change)

        self.teacher_preview = ctk.CTkLabel(
            body, text="", height=24, anchor="w", font=("Segoe UI", 12, "bold"),
        )
        self.teacher_preview.pack(fill="x", pady=(0, 2))

    def _on_teacher_code_change(self, _event=None):
        code = self.teacher_entry.get().strip().upper()
        if not code:
            self.teacher_preview.configure(text="", text_color=THEME["text_secondary"])
            return
        full_name = self.teachers_map.get(code)
        if full_name:
            self.teacher_preview.configure(text=full_name, text_color="#166534")
        else:
            self.teacher_preview.configure(
                text=f"Không tìm thấy giảng viên với mã {code}",
                text_color="#C62828",
            )

    def _show_error(self, msg: str):
        messagebox.showwarning("Thông báo", msg, parent=self)

    def _submit(self):
        section_code = self.section_entry.get().strip().upper()
        classroom = self.room_entry.get().strip().upper() or "-"
        day = self.day_menu.get().strip()
        time_range = self.time_menu.get().strip()
        schedule = f"{day} ({time_range})" if day != "-" and time_range != "-" else "-"
        teacher_code = self.teacher_entry.get().strip().upper()

        if not section_code:
            return self._show_error("Vui lòng nhập tên lớp.")
        if section_code in self.existing_codes:
            return self._show_error(f"Lớp {section_code} đã tồn tại.")
        if teacher_code and teacher_code not in self.teachers_map:
            return self._show_error(f"Không tìm thấy giảng viên với mã {teacher_code}.")

        self.on_save({
            "class_id": section_code,
            "class_code": section_code,
            "section_code": section_code,
            "subject_code": self.subject_code,
            "class_name": section_code,
            "semester": "HK1 2026-2027",
            "schedule": schedule,
            "classroom": classroom,
            "room": classroom,
            "teacher_code": teacher_code,
            "student_codes": [],
        })
        self.destroy()


class ClassesPage(ctk.CTkFrame):
    def __init__(self, master, user: dict | None = None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.user = user or {}
        self.selected_year = "Tất cả năm"
        self.selected_term = "Tất cả kỳ"
        self.selected_major = DEFAULT_MAJOR
        self.search_var = tk.StringVar(value="")
        self.page = 1

        self.all_courses: list[dict] = []
        self.all_scores: list[dict] = []
        self.teachers_map: dict[str, str] = {}
        self.course_semesters: dict[str, set[str]] = {}
        self.active_course: dict | None = None
        self.active_section: str | None = None
        self.expanded_students: set[str] = set()

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True)

        self.reload()

    def reload(self):
        try:
            self.all_courses = _fetch_all_courses()
        except Exception as exc:
            print("[LỖI COURSES]", exc)
            self.all_courses = []
        try:
            self.all_scores = list(repo.list_scores())
        except Exception as exc:
            print("[LỖI SCORES]", exc)
            self.all_scores = []
        try:
            self.teachers_map = _load_teachers_map()
        except Exception as exc:
            print("[LỖI TEACHERS]", exc)
            self.teachers_map = {}

        self.course_semesters = {}
        for sc in self.all_scores:
            code = sc.get("subject_code")
            sem = str(sc.get("semester") or "").strip()
            if code and sem:
                self.course_semesters.setdefault(code, set()).add(sem)

        self._render_courses_list()

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _semester_matches(self, sem_str: str) -> bool:
        up = (sem_str or "").upper()
        if self.selected_year != "Tất cả năm" and self.selected_year not in up:
            return False
        term_code = TERM_MAP.get(self.selected_term, "")
        if term_code and term_code not in up:
            return False
        return True

    def _filtered_courses(self) -> list[dict]:
        q = self.search_var.get().strip().lower()
        out = []
        for row in self.all_courses:
            if self.selected_major != "Tất cả ngành" and self.selected_major not in _get_majors(row):
                continue
            if self.selected_year != "Tất cả năm" or self.selected_term != "Tất cả kỳ":
                sems = set(self.course_semesters.get(row.get("subject_code"), set()))
                rec = str(row.get("recommended_semester") or "").strip()
                if rec:
                    sems.add(rec)
                if not any(self._semester_matches(s) for s in sems):
                    continue
            if q:
                hay = f"{row.get('subject_code', '')} {row.get('subject_name', '')}".lower()
                if q not in hay:
                    continue
            out.append(row)
        return out

    # ---------- MÀN 1: DANH SÁCH MÔN HỌC ----------
    def _render_courses_list(self):
        self.active_course = None
        self.active_section = None
        self._clear_content()

        toolbar = ctk.CTkFrame(
            self.content, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        toolbar.pack(fill="x", pady=(0, 12))

        row_wrap = ctk.CTkFrame(toolbar, fg_color="transparent")
        row_wrap.pack(fill="x", padx=14, pady=10)

        search_entry = ctk.CTkEntry(
            row_wrap, width=210, height=36, corner_radius=6,
            placeholder_text="Tìm kiếm môn học...",
            font=("Segoe UI", 13),
            fg_color="#F7F7F8", border_color=THEME["border"],
            text_color=THEME["text_primary"],
        )
        search_entry.pack(side="left", padx=(0, 10))
        search_entry.bind("<KeyRelease>", lambda _e: (setattr(self, "page", 1), self._fill_courses_table()))

        year_menu = ctk.CTkOptionMenu(
            row_wrap, values=ACADEMIC_YEARS, width=126, height=32, corner_radius=6,
            fg_color=THEME["primary"], button_color=THEME["primary"],
            button_hover_color="#6D0000", text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            dropdown_fg_color=THEME["surface"], dropdown_text_color=THEME["text_primary"],
            command=lambda v: (setattr(self, "selected_year", v), setattr(self, "page", 1), self._fill_courses_table()),
        )
        year_menu.set(self.selected_year)
        year_menu.pack(side="left", padx=(0, 8))

        term_menu = ctk.CTkOptionMenu(
            row_wrap, values=list(TERM_MAP.keys()), width=164, height=32, corner_radius=6,
            fg_color=THEME["primary"], button_color=THEME["primary"],
            button_hover_color="#6D0000", text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            dropdown_fg_color=THEME["surface"], dropdown_text_color=THEME["text_primary"],
            command=lambda v: (setattr(self, "selected_term", v), setattr(self, "page", 1), self._fill_courses_table()),
        )
        term_menu.set(self.selected_term)
        term_menu.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(
            row_wrap, text="Ngành:",
            font=("Segoe UI", 12, "bold"), text_color=THEME["text_secondary"],
        ).pack(side="left", padx=(0, 6))

        major_menu = ctk.CTkOptionMenu(
            row_wrap, values=["Tất cả ngành"] + MAJORS, width=196, height=32, corner_radius=6,
            fg_color=THEME["primary"], button_color=THEME["primary"],
            button_hover_color="#6D0000", text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            dropdown_fg_color=THEME["surface"], dropdown_text_color=THEME["text_primary"],
            command=lambda v: (setattr(self, "selected_major", v), setattr(self, "page", 1), self._fill_courses_table()),
        )
        major_menu.set(self.selected_major)
        major_menu.pack(side="left")

        card = ctk.CTkFrame(
            self.content, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        card.pack(fill="both", expand=True)

        self.courses_scroll = ctk.CTkScrollableFrame(card, fg_color="transparent")
        self.courses_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        pager = ctk.CTkFrame(
            self.content, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        pager.pack(fill="x", pady=(12, 0))

        self.total_label = ctk.CTkLabel(
            pager, text="Tổng cộng: 0 môn học",
            font=("Segoe UI", 12), text_color=THEME["text_secondary"],
        )
        self.total_label.pack(side="left", padx=16, pady=10)

        nav = ctk.CTkFrame(pager, fg_color="transparent")
        nav.pack(side="right", padx=14, pady=8)

        self.prev_btn = ctk.CTkButton(
            nav, text="‹ Trước", width=78, height=32, corner_radius=6,
            fg_color="#FFFFFF", hover_color="#F7E8E8",
            border_width=1, border_color=THEME["primary"],
            text_color=THEME["primary"], font=("Segoe UI", 12, "bold"),
            command=lambda: (setattr(self, "page", max(1, self.page - 1)), self._fill_courses_table()),
        )
        self.prev_btn.pack(side="left")

        self.page_label = ctk.CTkLabel(
            nav, text="Trang 1 / 1",
            font=("Consolas", 12, "bold"), text_color=THEME["text_primary"], width=104,
        )
        self.page_label.pack(side="left", padx=6)

        self.next_btn = ctk.CTkButton(
            nav, text="Sau ›", width=78, height=32, corner_radius=6,
            fg_color="#FFFFFF", hover_color="#F7E8E8",
            border_width=1, border_color=THEME["primary"],
            text_color=THEME["primary"], font=("Segoe UI", 12, "bold"),
            command=lambda: (setattr(self, "page", self.page + 1), self._fill_courses_table()),
        )
        self.next_btn.pack(side="left")

        self._fill_courses_table()

    def _fill_courses_table(self):
        for w in self.courses_scroll.winfo_children():
            w.destroy()

        filtered = self._filtered_courses()
        total = len(filtered)
        total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        self.page = min(max(1, self.page), total_pages)
        start = (self.page - 1) * PAGE_SIZE
        page_rows = filtered[start : start + PAGE_SIZE]

        self.total_label.configure(text=f"Tổng cộng: {total} môn học")
        self.page_label.configure(text=f"Trang {self.page} / {total_pages}")
        self.prev_btn.configure(state="normal" if self.page > 1 else "disabled")
        self.next_btn.configure(state="normal" if self.page < total_pages else "disabled")

        for col_i, weight in enumerate([2, 6, 2]):
            self.courses_scroll.grid_columnconfigure(col_i, weight=weight)

        for col_i, (lbl, anchor) in enumerate([("MÃ MÔN", "w"), ("TÊN MÔN HỌC", "w"), ("SỐ TÍN CHỈ", "e")]):
            cell = tk.Frame(self.courses_scroll, bg=THEME["primary"])
            cell.grid(row=0, column=col_i, sticky="ew")
            ctk.CTkLabel(
                cell, text=lbl, font=("Segoe UI", 10, "bold"),
                text_color="#FFFFFF", anchor=anchor,
            ).pack(fill="x", padx=16, pady=10)

        tk.Frame(self.courses_scroll, height=1, bg=THEME["border"]).grid(
            row=1, column=0, columnspan=3, sticky="ew"
        )

        if not page_rows:
            ctk.CTkLabel(
                self.courses_scroll, text="Không tìm thấy môn học phù hợp.",
                font=("Segoe UI", 13), text_color=THEME["text_secondary"],
            ).grid(row=2, column=0, columnspan=3, pady=40)
            return

        link_font = ctk.CTkFont(family="Consolas", size=12, weight="bold", underline=True)
        grid_row = 2
        for idx, row in enumerate(page_rows):
            bg = "#FAFAFB" if idx % 2 == 1 else "#FFFFFF"

            c0 = tk.Frame(self.courses_scroll, bg=bg)
            c0.grid(row=grid_row, column=0, sticky="nsew")
            ctk.CTkButton(
                c0, text=str(row.get("subject_code", "")),
                font=link_font, text_color=THEME["primary"],
                fg_color="transparent", hover_color="#F7E8E8",
                anchor="w", width=0, height=28, corner_radius=4,
                command=lambda r=row: self._render_sections_list(r),
            ).pack(anchor="w", padx=12, pady=10)

            c1 = tk.Frame(self.courses_scroll, bg=bg)
            c1.grid(row=grid_row, column=1, sticky="nsew")
            ctk.CTkLabel(
                c1, text=str(row.get("subject_name", "")),
                font=("Segoe UI", 13), text_color=THEME["text_primary"], anchor="w",
            ).pack(fill="x", padx=16, pady=12)

            c2 = tk.Frame(self.courses_scroll, bg=bg)
            c2.grid(row=grid_row, column=2, sticky="nsew")
            ctk.CTkLabel(
                c2, text=str(row.get("credits", "")),
                font=("Consolas", 12), text_color=THEME["text_secondary"], anchor="e",
            ).pack(fill="x", padx=16, pady=12)

            grid_row += 1
            if idx < len(page_rows) - 1:
                tk.Frame(self.courses_scroll, height=1, bg=THEME["divider"]).grid(
                    row=grid_row, column=0, columnspan=3, sticky="ew"
                )
                grid_row += 1

    def _collect_sections(self, course_row: dict) -> dict[str, dict]:
        subject_code = course_row["subject_code"]
        students_map = {s["student_code"]: s for s in repo.list_students()}
        score_map = {}
        for sc in self.all_scores:
            if sc.get("subject_code") != subject_code:
                continue
            score_map[(sc["student_code"], str(sc.get("semester") or ""))] = sc

        sections: dict[str, dict] = {}
        for cls in _get_db()["class_sections"].find({"subject_code": subject_code}, {"_id": 0}):
            semester = str(cls.get("semester") or "HK1 2026-2027").strip()
            if not self._semester_matches(semester):
                continue
            sec_code = str(
                cls.get("section_code") or cls.get("class_code") or cls.get("class_id") or ""
            ).strip().upper()
            if not sec_code:
                continue

            info = {
                "section_code": sec_code,
                "classroom": str(
                    cls.get("room") or cls.get("classroom") or course_row.get("classroom") or "-"
                ),
                "teacher_code": str(
                    cls.get("teacher_code")
                    or cls.get("teacherCode")
                    or course_row.get("teacher_code")
                    or ""
                ),
                "students": {},
            }

            
            for sv_code in cls.get("student_codes") or cls.get("studentCodes") or []:
                sv_code = str(sv_code).strip().upper()
                if not sv_code:
                    continue
                student = students_map.get(sv_code, {})
                score = score_map.get((sv_code, semester), {})
                info["students"][sv_code] = {
                    "student_code": sv_code,
                    "full_name": student.get("full_name") or score.get("full_name") or "-",
                    "cohort": student.get("cohort") or "-",
                    "midterm_score": score.get("midterm_score"),
                    "final_score": score.get("final_score"),
                    "total_score": score.get("total_score"),
                }
            sections[sec_code] = info

        try:
            db = _get_db()
            existing_cols = set(db.list_collection_names())
            target_cols = [c for c in ("classes", "class_sections") if c in existing_cols]
            if not target_cols:
                print("[INFO] Các collection hiện có trong DB:", sorted(existing_cols))

            for col_name in target_cols:
                for cls in db[col_name].find({"subject_code": subject_code}, {"_id": 0}):
                    sem = str(cls.get("semester") or "").strip()
                    if sem and not self._semester_matches(sem):
                        continue

                    sec_code = str(
                        cls.get("section_code")
                        or cls.get("class_code")
                        or cls.get("class_id")
                        or ""
                    ).strip().upper()
                    if not sec_code:
                        continue

                    sch = str(cls.get("schedule") or "").strip()
                    room = str(
                        cls.get("room")
                        or cls.get("classroom")
                        or course_row.get("classroom")
                        or ""
                    ).strip()
                    t_code = str(
                        cls.get("teacher_code")
                        or cls.get("teacherCode")
                        or course_row.get("teacher_code")
                        or ""
                    ).strip()

                    if sec_code in sections:
                        if sem:
                            sections[sec_code]["semester"] = sem
                        if sch:
                            sections[sec_code]["schedule"] = sch
                        if room:
                            sections[sec_code]["classroom"] = room
                        if t_code:
                            sections[sec_code]["teacher_code"] = t_code
                    else:
                        sections[sec_code] = {
                            "section_code": sec_code,
                            "semester": sem or "-",
                            "schedule": sch or "-",
                            "classroom": room or "-",
                            "teacher_code": t_code,
                            "students": {},
                        }
        except Exception as exc:
            print("[LỖI LOAD CLASSES]", exc)

        return sections

        

    def _render_sections_list(self, course_row: dict):
        self.active_course = course_row
        self.active_section = None
        self._clear_content()

        sections = self._collect_sections(course_row)
        sorted_sections = sorted(sections.values(), key=lambda x: x["section_code"])

        top = ctk.CTkFrame(
            self.content, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        top.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            top, text="← Quản lý lớp học", width=148, height=36, corner_radius=6,
            fg_color="#FFFFFF", hover_color="#F7E8E8",
            border_width=1, border_color=THEME["primary"],
            text_color=THEME["primary"], font=("Segoe UI", 13, "bold"),
            command=self._render_courses_list,
        ).pack(side="left", padx=(14, 12), pady=10)

        ctk.CTkLabel(
            top,
            text=f"{course_row['subject_code']} - {course_row.get('subject_name', '')}",
            font=("Segoe UI", 14, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")

        ctk.CTkButton(
            top, text="+ Thêm lớp", width=112, height=36, corner_radius=6,
            fg_color=THEME["primary"], hover_color="#6D0000",
            text_color="#FFFFFF", font=("Segoe UI", 13, "bold"),
            command=lambda: self._open_add_class(course_row, list(sections.keys())),
        ).pack(side="right", padx=14, pady=10)

        card = ctk.CTkFrame(
            self.content, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        card.pack(fill="both", expand=True)

        scroll = ctk.CTkScrollableFrame(card, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=2, pady=2)

        for col_i, weight in enumerate([1, 2, 2, 2, 2, 4]):
            scroll.grid_columnconfigure(col_i, weight=weight)

        headers = [
            ("STT", "center"),
            ("MÃ LỚP", "center"),
            ("HỌC KỲ", "center"),
            ("LỊCH HỌC", "center"),
            ("PHÒNG HỌC", "center"),
            ("GIẢNG VIÊN", "w"),
        ]
        for col_i, (lbl, anchor) in enumerate(headers):
            cell = tk.Frame(scroll, bg=THEME["primary"])
            cell.grid(row=0, column=col_i, sticky="ew")
            ctk.CTkLabel(
                cell, text=lbl, font=("Segoe UI", 10, "bold"),
                text_color="#FFFFFF", anchor=anchor,
            ).pack(fill="x", padx=12, pady=12)

        tk.Frame(scroll, height=1, bg=THEME["primary_hover"]).grid(
            row=1, column=0, columnspan=6, sticky="ew"
        )

        if not sorted_sections:
            ctk.CTkLabel(
                scroll,
                text="Chưa có lớp học nào cho môn học này trong kỳ đã chọn.",
                font=("Segoe UI", 13), text_color=THEME["text_secondary"],
            ).grid(row=2, column=0, columnspan=6, pady=40)
            return

        link_font = ctk.CTkFont(family="Segoe UI", size=13, weight="bold")
        grid_row = 2
        for idx, sec in enumerate(sorted_sections):
            bg = "#FAFAFB" if idx % 2 == 1 else "#FFFFFF"
            t_code = str(sec.get("teacher_code") or "").strip().upper()
            full_name = self.teachers_map.get(t_code, "")
            t_name = f"{t_code} - {full_name}" if (t_code and full_name) else (t_code or "-")

            c0 = tk.Frame(scroll, bg=bg)
            c0.grid(row=grid_row, column=0, sticky="nsew")
            ctk.CTkLabel(
                c0, text=str(idx + 1), font=("Segoe UI", 13),
                text_color=THEME["text_primary"], anchor="center",
            ).pack(fill="x", padx=12, pady=12)

            c1 = tk.Frame(scroll, bg=bg)
            c1.grid(row=grid_row, column=1, sticky="nsew")
            ctk.CTkButton(
                c1, text=sec["section_code"],
                font=link_font, text_color=THEME["primary"],
                fg_color="transparent", hover_color="#F7E8E8",
                anchor="center", width=0, height=28, corner_radius=4,
                command=lambda s=sec: self._render_section_students(course_row, s),
            ).pack(anchor="center", padx=8, pady=10)

            c2 = tk.Frame(scroll, bg=bg)
            c2.grid(row=grid_row, column=2, sticky="nsew")
            ctk.CTkLabel(
                c2, text=sec.get("semester") or "-", font=("Segoe UI", 13),
                text_color=THEME["text_primary"], anchor="center",
            ).pack(fill="x", padx=12, pady=12)

            c3 = tk.Frame(scroll, bg=bg)
            c3.grid(row=grid_row, column=3, sticky="nsew")
            ctk.CTkLabel(
                c3, text=sec.get("schedule") or "-", font=("Segoe UI", 13),
                text_color=THEME["text_secondary"], anchor="center",
            ).pack(fill="x", padx=12, pady=12)

            c4 = tk.Frame(scroll, bg=bg)
            c4.grid(row=grid_row, column=4, sticky="nsew")
            ctk.CTkLabel(
                c4, text=sec.get("classroom") or "-", font=("Segoe UI", 13),
                text_color=THEME["text_primary"], anchor="center",
            ).pack(fill="x", padx=12, pady=12)

            c5 = tk.Frame(scroll, bg=bg)
            c5.grid(row=grid_row, column=5, sticky="nsew")
            ctk.CTkLabel(
                c5, text=t_name, font=("Segoe UI", 13),
                text_color=THEME["text_primary"], anchor="w",
            ).pack(fill="x", padx=12, pady=12)

            grid_row += 1
            if idx < len(sorted_sections) - 1:
                tk.Frame(scroll, height=1, bg=THEME["divider"]).grid(
                    row=grid_row, column=0, columnspan=6, sticky="ew"
                )
                grid_row += 1

    def _open_add_class(self, course_row: dict, existing_codes: list[str]):
        AddClassDialog(
            self,
            course_row["subject_code"],
            self.teachers_map,
            existing_codes,
            lambda payload: self._save_new_class(course_row, payload),
        )

    def _save_new_class(self, course_row: dict, payload: dict):
        try:
            _get_db()["class_sections"].insert_one(payload)
        except PyMongoError as error:
            messagebox.showerror("Lỗi cơ sở dữ liệu", str(error), parent=self)
            return
        self._render_sections_list(course_row)

    # ---------- MÀN 3: DANH SÁCH SINH VIÊN TRONG LỚP ----------
    def _render_section_students(self, course_row: dict, sec_info: dict):
        self.active_section = sec_info["section_code"]
        self.expanded_students.clear()
        self._clear_content()

        top = ctk.CTkFrame(
            self.content, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        top.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            top, text="← Danh sách lớp", width=136, height=36, corner_radius=6,
            fg_color="#FFFFFF", hover_color="#F7E8E8",
            border_width=1, border_color=THEME["primary"],
            text_color=THEME["primary"], font=("Segoe UI", 13, "bold"),
            command=lambda: self._render_sections_list(course_row),
        ).pack(side="left", padx=(14, 12), pady=10)

        ctk.CTkLabel(
            top,
            text=f"Lớp {sec_info['section_code']}",
            font=("Consolas", 14, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")

        ctk.CTkButton(
            top,
            text="+ Thêm sinh viên",
            width=150,
            height=36,
            corner_radius=6,
            fg_color=THEME["primary"],
            hover_color=THEME["primary_hover"],
            text_color="#FFFFFF",
            font=("Segoe UI", 13, "bold"),
            command=lambda: self._open_add_student(course_row, sec_info),
        ).pack(side="right", padx=(0, 14), pady=10)

        card = ctk.CTkFrame(
            self.content, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        card.pack(fill="both", expand=True)

        self.students_scroll = ctk.CTkScrollableFrame(card, fg_color="transparent")
        self.students_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        self._fill_students_table(sec_info)

    def _open_add_student(self, course_row: dict, sec_info: dict):
        options = [
            f"{s['student_code']} - {s.get('full_name', '')}"
            for s in repo.list_students()
        ]
        if not options:
            messagebox.showwarning("Thông báo", "Chưa có sinh viên để thêm.")
            return
        FormDialog(
            self,
            "Thêm sinh viên vào lớp",
            [{"key": "student_code", "label": "Sinh viên *", "options": options}],
            {},
            lambda data: self._save_section_student(course_row, sec_info, data),
        )

    def _save_section_student(self, course_row: dict, sec_info: dict, data: dict):
        code = str(data.get("student_code") or "").strip().upper()
        if not code:
            raise ValueError("Vui lòng chọn sinh viên.")

        section_code = sec_info["section_code"]
        result = _get_db()["class_sections"].update_one(
            {
                "subject_code": course_row["subject_code"],
                "$or": [
                    {"section_code": section_code},
                    {"class_code": section_code},
                    {"class_id": section_code},
                ],
            },
            {"$addToSet": {"student_codes": code}},
        )
        if result.matched_count == 0:
            raise ValueError(f"Không tìm thấy lớp {section_code}.")

        sections = self._collect_sections(course_row)
        updated = sections.get(section_code)
        if updated is None:
            raise ValueError(f"Không thể tải lại lớp {section_code}.")
        self._render_section_students(course_row, updated)

    def _fill_students_table(self, sec_info: dict):
        for w in self.students_scroll.winfo_children():
            w.destroy()

        enrolled = sorted(sec_info["students"].values(), key=lambda x: x["student_code"])
        for col_i, weight in enumerate([1, 2, 5, 2, 1]):
            self.students_scroll.grid_columnconfigure(col_i, weight=weight)

        headers = [("STT", "center"), ("MÃ SINH VIÊN", "w"), ("HỌ VÀ TÊN", "w"), ("KHÓA", "w"), ("", "center")]
        for col_i, (lbl, anchor) in enumerate(headers):
            cell = tk.Frame(self.students_scroll, bg=THEME["primary"])
            cell.grid(row=0, column=col_i, sticky="ew")
            ctk.CTkLabel(
                cell, text=lbl, font=("Segoe UI", 10, "bold"),
                text_color="#FFFFFF", anchor=anchor,
            ).pack(fill="x", padx=12, pady=10)

        tk.Frame(self.students_scroll, height=1, bg=THEME["border"]).grid(
            row=1, column=0, columnspan=5, sticky="ew"
        )

        if not enrolled:
            ctk.CTkLabel(
                self.students_scroll, text="Chưa có sinh viên trong lớp này.",
                font=("Segoe UI", 13), text_color=THEME["text_secondary"],
            ).grid(row=2, column=0, columnspan=5, pady=40)
            return

        grid_row = 2
        for idx, sv in enumerate(enrolled):
            sv_code = sv["student_code"]
            is_open = sv_code in self.expanded_students
            bg = "#FAFAFB" if idx % 2 == 1 else "#FFFFFF"

            row_vals = [
                (str(idx + 1), "center", ("Consolas", 12), THEME["text_secondary"]),
                (sv_code, "w", ("Consolas", 12, "bold"), THEME["primary"]),
                (sv["full_name"], "w", ("Segoe UI", 13), THEME["text_primary"]),
                (sv["cohort"], "w", ("Segoe UI", 13), THEME["text_secondary"]),
            ]
            for col_i, (txt, anchor, fnt, color) in enumerate(row_vals):
                cell = tk.Frame(self.students_scroll, bg=bg)
                cell.grid(row=grid_row, column=col_i, sticky="nsew")
                ctk.CTkLabel(
                    cell, text=txt, font=fnt, text_color=color, anchor=anchor,
                ).pack(fill="x", padx=12, pady=12)

            toggle_cell = tk.Frame(self.students_scroll, bg=bg)
            toggle_cell.grid(row=grid_row, column=4, sticky="nsew")
            ctk.CTkButton(
                toggle_cell, text="▲" if is_open else "▼",
                width=28, height=28, corner_radius=6,
                fg_color="transparent", hover_color="#F7E8E8",
                text_color=THEME["primary"] if is_open else THEME["text_secondary"],
                font=("Segoe UI", 11, "bold"),
                command=lambda c=sv_code: self._toggle_student(sec_info, c),
            ).pack(pady=8)

            grid_row += 1
            if is_open:
                drawer = tk.Frame(self.students_scroll, bg="#FAFAFB")
                drawer.grid(row=grid_row, column=0, columnspan=5, sticky="ew")
                self._build_score_table(drawer, sv)
                grid_row += 1

            tk.Frame(self.students_scroll, height=1, bg=THEME["divider"]).grid(
                row=grid_row, column=0, columnspan=5, sticky="ew"
            )
            grid_row += 1

    def _toggle_student(self, sec_info: dict, sv_code: str):
        if sv_code in self.expanded_students:
            self.expanded_students.remove(sv_code)
        else:
            self.expanded_students.add(sv_code)
        self._fill_students_table(sec_info)

    def _build_score_table(self, parent: tk.Frame, sv: dict):
        # Dùng tk.Frame làm viền 1px sắc nét trên Windows CustomTkinter
        border = tk.Frame(parent, bg=THEME["border"])
        border.pack(fill="x", padx=20, pady=10)

        tbl = tk.Frame(border, bg=THEME["border"])
        tbl.pack(fill="x", padx=1, pady=1)

        col_weights = [1, 4, 2, 2, 2, 2]
        for i, w in enumerate(col_weights):
            tbl.grid_columnconfigure(i, weight=w)

        cols = ["STT", "Tên thành phần", "Trọng số", "Điểm lần 1", "Điểm lần 2", "Điểm lần 3"]
        for i, title in enumerate(cols):
            tk.Label(
                tbl, text=title, bg=THEME["primary"], fg="#FFFFFF",
                font=("Segoe UI", 10, "bold"), pady=8,
            ).grid(row=0, column=i, sticky="nsew", padx=(0, 1 if i < 5 else 0), pady=(0, 1))

        def fmt(v):
            return "" if v is None else str(v)

        rows = [
            ("1", "Điểm quá trình", "60%", fmt(sv.get("midterm_score")), False),
            ("2", "Cuối kỳ", "40%", fmt(sv.get("final_score")), False),
            ("3", "Tổng kết", "", fmt(sv.get("total_score")), True),
        ]
        for r_idx, (stt, name, weight, s1, is_total) in enumerate(rows, start=1):
            vals = [stt, name, weight, s1, "", ""]
            for c_idx, val in enumerate(vals):
                fnt = ("Segoe UI", 10, "bold") if is_total and c_idx in (1, 3) else ("Segoe UI", 10)
                fg = THEME["primary"] if is_total and c_idx == 3 else THEME["text_primary"]
                anchor = "w" if c_idx == 1 else "center"
                tk.Label(
                    tbl, text=val, bg="#FFFFFF", fg=fg,
                    font=fnt, anchor=anchor, padx=10, pady=7,
                ).grid(
                    row=r_idx, column=c_idx, sticky="nsew",
                    padx=(0, 1 if c_idx < 5 else 0),
                    pady=(0, 1 if r_idx < len(rows) else 0),
                )