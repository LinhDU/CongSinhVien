import csv
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

from config.theme import COLORS
from config.database import get_connection
from repositories.portal_repo import get_all_courses, get_all_students, get_scores

try:
    import openpyxl
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


def calc_total(midterm: float, final: float) -> float:
    return round((midterm * 0.3 + final * 0.7), 2)


def to_letter_grade(score10: float) -> tuple[str, float]:
    if score10 >= 8.5:
        return ("A", 4.0)
    if score10 >= 8.0:
        return ("B+", 3.5)
    if score10 >= 7.0:
        return ("B", 3.0)
    if score10 >= 6.5:
        return ("C+", 2.5)
    if score10 >= 5.5:
        return ("C", 2.0)
    if score10 >= 5.0:
        return ("D+", 1.5)
    if score10 >= 4.0:
        return ("D", 1.0)
    return ("F", 0.0)


def _parse_score(raw: str):
    """Trả về (float | None, is_invalid: bool)."""
    s = raw.strip().replace(",", ".")
    if s == "":
        return None, False
    try:
        val = float(s)
        if 0.0 <= val <= 10.0:
            return val, False
        return None, True
    except ValueError:
        return None, True


def _pick(doc: dict, *keys, default=""):
    """Lấy giá trị an toàn dù MongoDB lưu snake_case hay camelCase."""
    for k in keys:
        if k in doc and doc[k] is not None:
            return doc[k]
    return default


class TeacherEntryView(ctk.CTkFrame):
    def __init__(self, master, role: str = "teacher", teacher_code: str = "GV001"):
        super().__init__(master, fg_color=COLORS["background"], corner_radius=0)
        self.role = role
        self.teacher_code = teacher_code

        # Điều hướng: None = Trang 1 (Danh sách lớp), dict = Trang 2 (Chi tiết lớp & Nhập điểm)
        self.selected_class = None
        self.active_tab = "datagrid"  # "datagrid" | "students"

        # Cache dữ liệu
        self.course_map = {}
        self.all_classes = []
        self.class_students = []
        self.drafts = {}
        self.row_widgets = {}

        # Bộ lọc
        self.class_search_var = tk.StringVar()
        self.subject_filter_var = tk.StringVar(value="Tất cả môn học")
        self.semester_filter_var = tk.StringVar(value="Tất cả học kỳ")
        self.student_search_var = tk.StringVar()

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=24, pady=20)

        self._load_base_data()
        self.render_class_list()

 
    def _db(self):
        return get_connection()

    def _load_base_data(self):
        courses = get_all_courses()
        self.course_map = {c["subject_code"]: c for c in courses}

        db = self._db()
        query = {}
        if self.teacher_code:
            query = {"$or": [{"teacher_code": self.teacher_code}, {"teacherCode": self.teacher_code}]}
        raw_classes = list(db["class_sections"].find(query, {"_id": 0}))
        self.all_classes = [self._normalize_class(c) for c in raw_classes]
        self.all_classes.sort(key=lambda x: x["class_code"])

    def _normalize_class(self, doc: dict) -> dict:
        return {
            "class_id": _pick(doc, "class_id", "classId"),
            "class_code": _pick(doc, "class_code", "classCode"),
            "subject_code": _pick(doc, "subject_code", "subjectCode"),
            "class_name": _pick(doc, "class_name", "className"),
            "semester": _pick(doc, "semester"),
            "schedule": _pick(doc, "schedule", default="—"),
            "room": _pick(doc, "room", default="—"),
            "teacher_code": _pick(doc, "teacher_code", "teacherCode"),
            "student_codes": list(_pick(doc, "student_codes", "studentCodes", default=[])),
        }

    def _get_class_grades_map(self, cls: dict) -> dict:
        db = self._db()
        docs = list(db["grades"].find({
            "$and": [
                {"$or": [{"subject_code": cls["subject_code"]}, {"subjectCode": cls["subject_code"]}]},
                {"semester": cls["semester"]},
            ]
        }, {"_id": 0}))
        result = {}
        for d in docs:
            sc = _pick(d, "student_code", "studentCode")
            if sc:
                result[sc] = {
                    "student_code": sc,
                    "student_name": _pick(d, "student_name", "studentName"),
                    "class_name": _pick(d, "class_name", "className"),
                    "midterm_score": _pick(d, "midterm_score", "midterm", default=""),
                    "final_score": _pick(d, "final_score", "final", default=""),
                }
        return result

    def _load_class_students(self, cls: dict):
        grade_map = self._get_class_grades_map(cls)
        codes = set(cls["student_codes"])
        for sc, g in grade_map.items():
            if g["class_name"] == cls["class_name"]:
                codes.add(sc)

        roster_map = {s["student_code"]: s for s in get_all_students()}
        students = []
        for code in sorted(codes):
            if code in roster_map:
                students.append(roster_map[code])
            else:
                g = grade_map.get(code, {})
                students.append({
                    "student_code": code,
                    "full_name": g.get("student_name") or f"Sinh viên {code}",
                    "class_name": cls["class_name"],
                    "dob": "—",
                    "email": f"{code.lower()}@thanglong.edu.vn",
                    "phone": "—",
                })
        return students, grade_map

    def _save_batch_to_db(self, cls: dict, records: list):
        if self.role != "teacher":
            raise PermissionError("Bạn không có quyền try cập chức năng này.")
        db = self._db()
        course = self.course_map.get(cls["subject_code"], {})
        for rec in records:
            total = calc_total(rec["midterm"], rec["final"])
            db["grades"].update_one(
                {
                    "student_code": rec["student_code"],
                    "subject_code": cls["subject_code"],
                    "semester": cls["semester"],
                },
                {
                    "$set": {
                        "student_code": rec["student_code"],
                        "student_name": rec["full_name"],
                        "class_name": cls["class_name"],
                        "subject_code": cls["subject_code"],
                        "subject_name": course.get("subject_name", cls["subject_code"]),
                        "credits": course.get("credits", 3),
                        "semester": cls["semester"],
                        "knowledge_block": course.get("knowledge_block", ""),
                        "midterm_score": rec["midterm"],
                        "final_score": rec["final"],
                        "total_score": total,
                    }
                },
                upsert=True,
            )

    def _clear_container(self):
        for w in self.container.winfo_children():
            w.destroy()

   #Danh sach giang day
    def render_class_list(self):
        self._clear_container()
        self.selected_class = None
        self._load_base_data()

        ctk.CTkLabel(
            self.container,
            text="DANH SÁCH LỚP HỌC GIẢNG DẠY",
            font=("Segoe UI", 18, "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")
        ctk.CTkFrame(
            self.container, width=44, height=3, fg_color=COLORS["primary"], corner_radius=0
        ).pack(anchor="w", pady=(4, 6))
        ctk.CTkLabel(
            self.container,
            text="Chọn một lớp học phần để xem danh sách sinh viên và nhập điểm. Việc mở lớp mới do Quản trị viên thực hiện.",
            font=("Segoe UI", 12),
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=(0, 14))

        # Thanh tìm kiếm & bộ lọc
        toolbar = ctk.CTkFrame(
            self.container,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        toolbar.pack(fill="x", pady=(0, 14))

        # KHÔNG dùng textvariable để placeholder_text hiển thị bình thường
        self.class_search_entry = ctk.CTkEntry(
            toolbar,
            placeholder_text="Tìm mã lớp, tên môn học, phòng học...",
            width=300,
            height=34,
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
        )
        self.class_search_entry.pack(side="left", padx=(14, 8), pady=12)
        self.class_search_entry.bind("<Return>", lambda _e: self._populate_class_table(table_scroll))

        ctk.CTkButton(
            toolbar,
            text="Tìm",
            width=68,
            height=34,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self._populate_class_table(table_scroll),
        ).pack(side="left", pady=12)

        subject_opts = ["Tất cả môn học"] + sorted(self.course_map.keys())
        ctk.CTkComboBox(
            toolbar,
            variable=self.subject_filter_var,
            values=subject_opts,
            width=165,
            height=34,
            state="readonly",
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            command=lambda _v: self._populate_class_table(table_scroll),
        ).pack(side="right", padx=(6, 14), pady=12)
        ctk.CTkLabel(
            toolbar, text="Môn học:", text_color=COLORS["text_secondary"], font=("Segoe UI", 12, "bold")
        ).pack(side="right")

        semesters = sorted({c["semester"] for c in self.all_classes if c["semester"]}, reverse=True)
        ctk.CTkComboBox(
            toolbar,
            variable=self.semester_filter_var,
            values=["Tất cả học kỳ"] + semesters,
            width=160,
            height=34,
            state="readonly",
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            command=lambda _v: self._populate_class_table(table_scroll),
        ).pack(side="right", padx=(6, 14), pady=12)
        ctk.CTkLabel(
            toolbar, text="Học kỳ:", text_color=COLORS["text_secondary"], font=("Segoe UI", 12, "bold")
        ).pack(side="right")

        table_scroll = ctk.CTkScrollableFrame(
            self.container,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=0,
        )
        table_scroll.pack(fill="both", expand=True)
        self._populate_class_table(table_scroll)
        self._clear_container()
        self.selected_class = None
        self._load_base_data()

        ctk.CTkLabel(
            self.container,
            text="DANH SÁCH LỚP HỌC GIẢNG DẠY",
            font=("Segoe UI", 18, "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")
        ctk.CTkFrame(
            self.container, width=44, height=3, fg_color=COLORS["primary"], corner_radius=0
        ).pack(anchor="w", pady=(4, 6))
        
        # Thanh tìm kiếm & bộ lọc
        toolbar = ctk.CTkFrame(
            self.container,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        toolbar.pack(fill="x", pady=(0, 14))

        search_entry = ctk.CTkEntry(
            toolbar,
            textvariable=self.class_search_var,
            placeholder_text="Tìm mã lớp, tên môn học, phòng học...",
            width=280,
            height=34,
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
        )
        search_entry.pack(side="left", padx=(14, 8), pady=12)
        search_entry.bind("<Return>", lambda _e: self._populate_class_table(table_scroll))

        ctk.CTkButton(
            toolbar,
            text="Tìm",
            width=68,
            height=34,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self._populate_class_table(table_scroll),
        ).pack(side="left", pady=12)

        subject_opts = ["Tất cả môn học"] + sorted(self.course_map.keys())
        ctk.CTkComboBox(
            toolbar,
            variable=self.subject_filter_var,
            values=subject_opts,
            width=165,
            height=34,
            state="readonly",
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            command=lambda _v: self._populate_class_table(table_scroll),
        ).pack(side="right", padx=(6, 14), pady=12)
        ctk.CTkLabel(
            toolbar, text="Môn học:", text_color=COLORS["text_secondary"], font=("Segoe UI", 12, "bold")
        ).pack(side="right")

        semesters = sorted({c["semester"] for c in self.all_classes if c["semester"]}, reverse=True)
        ctk.CTkComboBox(
            toolbar,
            variable=self.semester_filter_var,
            values=["Tất cả học kỳ"] + semesters,
            width=160,
            height=34,
            state="readonly",
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            command=lambda _v: self._populate_class_table(table_scroll),
        ).pack(side="right", padx=(6, 14), pady=12)
        ctk.CTkLabel(
            toolbar, text="Học kỳ:", text_color=COLORS["text_secondary"], font=("Segoe UI", 12, "bold")
        ).pack(side="right")

        table_scroll = ctk.CTkScrollableFrame(
            self.container,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        table_scroll.pack(fill="both", expand=True)
        self._populate_class_table(table_scroll)

    def _populate_class_table(self, table_frame):
        for w in table_frame.winfo_children():
            w.destroy()

        headers = [
            ("STT", 1, "center"),
            ("Mã lớp HP", 2, "w"),
            ("Môn học", 3, "w"),
            ("Lớp HC", 2, "center"),
            ("Học kỳ", 2, "center"),
            ("Lịch học", 2, "w"),
            ("Phòng học", 2, "center"),
            ("Sĩ số", 1, "center"),
            ("Đã chấm", 1, "center"),
            ("ĐTB lớp", 1, "center"),
            ("Xem lớp", 2, "center"),
        ]

        
        hdr_row = ctk.CTkFrame(table_frame, fg_color=COLORS["primary"], corner_radius=0)
        hdr_row.pack(fill="x")
        for col, (title, weight, anchor) in enumerate(headers):
            hdr_row.columnconfigure(col, weight=weight, uniform="cls_tbl")
            ctk.CTkLabel(
                hdr_row,
                text=title,
                fg_color="transparent",
                text_color="#FFFFFF",
                font=("Segoe UI", 12, "bold"),
                anchor=anchor,
            ).grid(row=0, column=col, sticky="ew", padx=8, pady=10)

        kw = self.class_search_entry.get().strip().lower()
        sub_f = self.subject_filter_var.get()
        sem_f = self.semester_filter_var.get()

        filtered = []
        for cls in self.all_classes:
            if sub_f != "Tất cả môn học" and cls["subject_code"] != sub_f:
                continue
            if sem_f != "Tất cả học kỳ" and cls["semester"] != sem_f:
                continue
            if kw:
                cname = self.course_map.get(cls["subject_code"], {}).get("subject_name", "")
                blob = f"{cls['class_code']} {cls['subject_code']} {cname} {cls['class_name']} {cls['room']}".lower()
                if kw not in blob:
                    continue
            filtered.append(cls)

        if not filtered:
            ctk.CTkLabel(
                table_frame,
                text="Không tìm thấy lớp học phần nào phù hợp.",
                fg_color="transparent",
                text_color=COLORS["text_secondary"],
                font=("Segoe UI", 13),
            ).pack(fill="x", pady=36)
            return

        for idx, cls in enumerate(filtered, start=1):
            course = self.course_map.get(cls["subject_code"], {})
            grade_map = self._get_class_grades_map(cls)
            codes = cls["student_codes"]
            scored = [
                calc_total(float(grade_map[c]["midterm_score"]), float(grade_map[c]["final_score"]))
                for c in codes
                if c in grade_map
                and grade_map[c]["midterm_score"] != ""
                and grade_map[c]["final_score"] != ""
            ]
            avg_txt = f"{(sum(scored) / len(scored)):.2f}" if scored else "—"
            row_bg = COLORS["surface"] if idx % 2 == 1 else COLORS["background"]

            row_f = ctk.CTkFrame(table_frame, fg_color=row_bg, corner_radius=0)
            row_f.pack(fill="x")

            vals = [
                (str(idx), COLORS["text_primary"], "normal", "center"),
                (cls["class_code"], COLORS["primary"], "bold", "w"),
                (f"{course.get('subject_name', cls['subject_code'])}\n{cls['subject_code']} · {course.get('credits', 3)} TC", COLORS["text_primary"], "normal", "w"),
                (cls["class_name"], COLORS["text_primary"], "normal", "center"),
                (cls["semester"], COLORS["text_primary"], "normal", "center"),
                (cls["schedule"], COLORS["text_secondary"], "normal", "w"),
                (cls["room"], COLORS["text_primary"], "normal", "center"),
                (str(len(codes)), COLORS["text_primary"], "normal", "center"),
                (f"{len(scored)}/{len(codes)}", COLORS["success"], "bold", "center"),
                (avg_txt, COLORS["primary"], "bold", "center"),
            ]
            for col, (val, color, weight, anchor) in enumerate(vals):
                row_f.columnconfigure(col, weight=headers[col][1], uniform="cls_tbl")
                lbl = ctk.CTkLabel(
                    row_f,
                    text=val,
                    text_color=color,
                    fg_color="transparent",
                    font=("Segoe UI", 12, weight),
                    anchor=anchor,
                    justify="left",
                )
                lbl.grid(row=0, column=col, sticky="ew", padx=8, pady=8)
                lbl.bind("<Button-1>", lambda _e, c=cls: self.open_class_detail(c))

            row_f.columnconfigure(9, weight=headers[9][1], uniform="cls_tbl")
            ctk.CTkButton(
                row_f,
                text="Danh sách SV →",
                width=112,
                height=28,
                fg_color=COLORS["primary_light"],
                hover_color=COLORS["border"],
                text_color=COLORS["primary"],
                font=("Segoe UI", 12, "bold"),
                command=lambda c=cls: self.open_class_detail(c),
            ).grid(row=0, column=9, padx=6, pady=8)

            ctk.CTkFrame(table_frame, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")
        for w in table_frame.winfo_children():
            w.destroy()

        headers = [
            ("STT", 0), ("Mã lớp HP", 1), ("Môn học", 3), ("Lớp HC", 1),
            ("Học kỳ", 1), ("Lịch học · Phòng", 2), ("Sĩ số", 0),
            ("Đã chấm", 0), ("ĐTB lớp", 0), ("Xem lớp", 1),
        ]
        for col, (title, weight) in enumerate(headers):
            table_frame.grid_columnconfigure(col, weight=weight)
            ctk.CTkLabel(
                table_frame,
                text=title,
                fg_color=COLORS["primary"],
                text_color=COLORS["surface"],
                font=("Segoe UI", 12, "bold"),
                anchor="w",
                padx=10,
                pady=9,
            ).grid(row=0, column=col, sticky="ew")

        kw = self.class_search_var.get().strip().lower()
        sub_f = self.subject_filter_var.get()
        sem_f = self.semester_filter_var.get()

        filtered = []
        for cls in self.all_classes:
            if sub_f != "Tất cả môn học" and cls["subject_code"] != sub_f:
                continue
            if sem_f != "Tất cả học kỳ" and cls["semester"] != sem_f:
                continue
            if kw:
                cname = self.course_map.get(cls["subject_code"], {}).get("subject_name", "")
                blob = f"{cls['class_code']} {cls['subject_code']} {cname} {cls['class_name']} {cls['room']}".lower()
                if kw not in blob:
                    continue
            filtered.append(cls)

        if not filtered:
            ctk.CTkLabel(
                table_frame,
                text="Không tìm thấy lớp học phần nào phù hợp.",
                text_color=COLORS["text_secondary"],
                font=("Segoe UI", 13),
                pady=32,
            ).grid(row=1, column=0, columnspan=len(headers), sticky="ew")
            return

        for idx, cls in enumerate(filtered, start=1):
            course = self.course_map.get(cls["subject_code"], {})
            grade_map = self._get_class_grades_map(cls)
            codes = cls["student_codes"]
            scored = [
                calc_total(float(grade_map[c]["midterm_score"]), float(grade_map[c]["final_score"]))
                for c in codes
                if c in grade_map
                and grade_map[c]["midterm_score"] != ""
                and grade_map[c]["final_score"] != ""
            ]
            avg_txt = f"{(sum(scored) / len(scored)):.2f}" if scored else "—"
            row_bg = COLORS["surface"] if idx % 2 == 1 else COLORS["background"]

            vals = [
                (str(idx), COLORS["text_primary"], "normal"),
                (cls["class_code"], COLORS["primary"], "bold"),
                (f"{course.get('subject_name', cls['subject_code'])}\n{cls['subject_code']} · {course.get('credits', 3)} TC", COLORS["text_primary"], "normal"),
                (cls["class_name"], COLORS["text_primary"], "normal"),
                (cls["semester"], COLORS["text_primary"], "normal"),
                (f"{cls['schedule']} · {cls['room']}", COLORS["text_secondary"], "normal"),
                (str(len(codes)), COLORS["text_primary"], "normal"),
                (f"{len(scored)}/{len(codes)}", COLORS["success"], "bold"),
                (avg_txt, COLORS["primary"], "bold"),
            ]
            for col, (val, color, weight) in enumerate(vals):
                lbl = ctk.CTkLabel(
                    table_frame,
                    text=val,
                    text_color=color,
                    fg_color=row_bg,
                    font=("Segoe UI", 12, weight),
                    anchor="w",
                    justify="left",
                    padx=10,
                    pady=8,
                )
                lbl.grid(row=idx, column=col, sticky="nsew")
                lbl.bind("<Button-1>", lambda _e, c=cls: self.open_class_detail(c))

            btn_cell = ctk.CTkFrame(table_frame, fg_color=row_bg, corner_radius=0)
            btn_cell.grid(row=idx, column=9, sticky="nsew")
            ctk.CTkButton(
                btn_cell,
                text="Danh sách SV →",
                width=116,
                height=28,
                fg_color=COLORS["primary_light"],
                hover_color=COLORS["border"],
                text_color=COLORS["primary"],
                font=("Segoe UI", 12, "bold"),
                command=lambda c=cls: self.open_class_detail(c),
            ).pack(padx=8, pady=8)

   
    def open_class_detail(self, cls: dict):
        self.selected_class = cls
        self.active_tab = "datagrid"
        self.student_search_var.set("")
        self.class_students, grade_map = self._load_class_students(cls)

        self.drafts = {}
        for sv in self.class_students:
            g = grade_map.get(sv["student_code"])
            self.drafts[sv["student_code"]] = {
                "midterm": str(g["midterm_score"]) if g and g["midterm_score"] != "" else "",
                "final": str(g["final_score"]) if g and g["final_score"] != "" else "",
            }
        self.render_class_detail()

    def render_class_detail(self, banner_msg: str = "", banner_type: str = "success"):
        self._clear_container()
        cls = self.selected_class
        course = self.course_map.get(cls["subject_code"], {})

        ctk.CTkButton(
            self.container,
            text="← Quay lại danh sách lớp học",
            width=220,
            height=30,
            fg_color="transparent",
            hover_color=COLORS["primary_light"],
            text_color=COLORS["text_secondary"],
            anchor="w",
            font=("Segoe UI", 13, "bold"),
            command=self.render_class_list,
        ).pack(anchor="w", pady=(0, 8))

        header = ctk.CTkFrame(self.container, fg_color="transparent", height=0)
        header.pack(fill="x", pady=(0, 10))

        left_h = ctk.CTkFrame(header, fg_color="transparent", height=0)
        left_h.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            left_h,
            text=f"LỚP {cls['class_code']} · {course.get('subject_name', cls['subject_code'])}",
            font=("Segoe UI", 18, "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")
        ctk.CTkFrame(
            left_h, width=44, height=3, fg_color=COLORS["primary"], corner_radius=0
        ).pack(anchor="w", pady=(4, 4))
        ctk.CTkLabel(
            left_h,
            text=f"{cls['subject_code']} · {course.get('credits', 3)} TC · Lớp {cls['class_name']} · {cls['semester']} · {cls['schedule']} · {cls['room']}",
            font=("Segoe UI", 12),
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w")

        actions = ctk.CTkFrame(header, fg_color="transparent", height=0)
        actions.pack(side="right")

        ctk.CTkButton(
            actions, text="Nhập Excel/CSV", width=120, height=34,
            fg_color=COLORS["surface"], hover_color=COLORS["primary_light"],
            text_color=COLORS["primary"], border_width=1, border_color=COLORS["primary"],
            font=("Segoe UI", 12, "bold"),
            command=self.handle_import_file,
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            actions, text="Xuất Excel/CSV", width=120, height=34,
            fg_color=COLORS["surface"], hover_color=COLORS["primary_light"],
            text_color=COLORS["text_primary"], border_width=1, border_color=COLORS["border"],
            font=("Segoe UI", 12, "bold"),
            command=self.handle_export_file,
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            actions, text="+ Thêm SV", width=95, height=34,
            fg_color=COLORS["surface"], hover_color=COLORS["primary_light"],
            text_color=COLORS["text_primary"], border_width=1, border_color=COLORS["border"],
            font=("Segoe UI", 12, "bold"),
            command=self.open_add_student_modal,
        ).pack(side="left", padx=4)

        if self.active_tab == "datagrid":
            ctk.CTkButton(
                actions, text="Lưu bảng điểm", width=125, height=34,
                fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                text_color=COLORS["surface"], font=("Segoe UI", 12, "bold"),
                command=self.handle_save_all_grades,
            ).pack(side="left", padx=(4, 0))

        self.banner_frame = ctk.CTkFrame(self.container, fg_color="transparent", height=0)
        self.banner_frame.pack(fill="x")
        if banner_msg:
            self._show_banner(banner_msg, banner_type)

        card = ctk.CTkFrame(
            self.container,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        card.pack(fill="both", expand=True, pady=(8, 0))

        tab_bar = ctk.CTkFrame(card, fg_color=COLORS["surface"], corner_radius=0, height=0)
        tab_bar.pack(fill="x", padx=14, pady=(10, 6))

        for key, label in [
            ("datagrid", f"Danh sách điểm sinh viên · {cls['class_code']} ({len(self.class_students)})"),
            ("students", "Thông tin sinh viên"),
        ]:
            is_active = self.active_tab == key
            wrap = ctk.CTkFrame(tab_bar, fg_color="transparent", height=0)
            wrap.pack(side="left", padx=(0, 8))
            ctk.CTkButton(
                wrap,
                text=label,
                height=32,
                fg_color="transparent",
                hover_color=COLORS["primary_light"],
                text_color=COLORS["primary"] if is_active else COLORS["text_secondary"],
                font=("Segoe UI", 13, "bold"),
                command=lambda k=key: self._switch_tab(k),
            ).pack()
            if is_active:
                ctk.CTkFrame(wrap, height=2, fg_color=COLORS["primary"], corner_radius=0).pack(fill="x")

        s_entry = ctk.CTkEntry(
            tab_bar,
            textvariable=self.student_search_var,
            placeholder_text="Lọc mã SV, họ tên...",
            width=210,
            height=30,
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
        )
        s_entry.pack(side="right")
        s_entry.bind("<KeyRelease>", lambda _e: self._render_active_table(table_scroll))

        summary_bar = ctk.CTkFrame(
            card, fg_color=COLORS["background"], corner_radius=0, border_width=1, border_color=COLORS["border"]
        )
        summary_bar.pack(fill="x")
        self.summary_label = ctk.CTkLabel(
            summary_bar, text="", font=("Segoe UI", 12, "bold"),
            text_color=COLORS["text_secondary"], anchor="w", padx=16, pady=8,
        )
        self.summary_label.pack(side="left")

        table_scroll = ctk.CTkScrollableFrame(card, fg_color=COLORS["surface"], corner_radius=0)
        table_scroll.pack(fill="both", expand=True, padx=2, pady=2)
        self._render_active_table(table_scroll)
        self._update_summary()

    def _show_banner(self, msg: str, kind: str = "success"):
        for w in self.banner_frame.winfo_children():
            w.destroy()
        tc = COLORS["success"] if kind == "success" else COLORS["error"]
        box = ctk.CTkFrame(
            self.banner_frame, fg_color=COLORS["surface"], corner_radius=8, border_width=1, border_color=tc
        )
        box.pack(fill="x", pady=(4, 0))
        ctk.CTkLabel(
            box, text=msg, text_color=tc, font=("Segoe UI", 12, "bold"), anchor="w", padx=14, pady=8
        ).pack(fill="x")

    def _switch_tab(self, tab_key: str):
        self.active_tab = tab_key
        self.render_class_detail()

    def _get_filtered_students(self):
        q = self.student_search_var.get().strip().lower()
        if not q:
            return self.class_students
        return [
            s for s in self.class_students
            if q in s["student_code"].lower()
            or q in s.get("full_name", "").lower()
            or q in s.get("email", "").lower()
        ]

    def _render_active_table(self, table_frame):
        for w in table_frame.winfo_children():
            w.destroy()
        self.row_widgets = {}
        if self.active_tab == "datagrid":
            self._build_datagrid(table_frame)
        else:
            self._build_student_info_table(table_frame)

    def _build_datagrid(self, table_frame):
        headers = [
            ("STT", 0), ("Mã SV", 1), ("Họ và tên sinh viên", 3), ("Lớp HC", 1),
            ("Điểm quá trình (30%)", 1), ("Điểm cuối kỳ (70%)", 1),
            ("Điểm tổng kết", 1), ("Điểm chữ", 1), ("Kết quả", 1), ("Hồ sơ", 1),
        ]
        for col, (title, weight) in enumerate(headers):
            table_frame.grid_columnconfigure(col, weight=weight)
            ctk.CTkLabel(
                table_frame, text=title, fg_color=COLORS["primary"], text_color=COLORS["surface"],
                font=("Segoe UI", 12, "bold"), anchor="center", padx=8, pady=9,
            ).grid(row=0, column=col, sticky="ew")

        students = self._get_filtered_students()
        if not students:
            ctk.CTkLabel(
                table_frame, text="Chưa có sinh viên nào trong lớp.",
                text_color=COLORS["text_secondary"], pady=28,
            ).grid(row=1, column=0, columnspan=10)
            return

        for idx, sv in enumerate(students, start=1):
            code = sv["student_code"]
            draft = self.drafts.setdefault(code, {"midterm": "", "final": ""})
            row_bg = COLORS["surface"] if idx % 2 == 1 else COLORS["background"]

            ctk.CTkLabel(table_frame, text=str(idx), fg_color=row_bg, text_color=COLORS["text_secondary"], pady=6).grid(row=idx, column=0, sticky="nsew")
            ctk.CTkLabel(table_frame, text=code, fg_color=row_bg, text_color=COLORS["text_primary"], font=("Segoe UI", 12, "bold"), pady=6).grid(row=idx, column=1, sticky="nsew")
            ctk.CTkLabel(table_frame, text=sv.get("full_name", ""), fg_color=row_bg, text_color=COLORS["text_primary"], font=("Segoe UI", 12), anchor="w", padx=10, pady=6).grid(row=idx, column=2, sticky="nsew")
            ctk.CTkLabel(table_frame, text=sv.get("class_name", ""), fg_color=row_bg, text_color=COLORS["text_primary"], pady=6).grid(row=idx, column=3, sticky="nsew")

            mid_cell = ctk.CTkFrame(table_frame, fg_color=row_bg, corner_radius=0)
            mid_cell.grid(row=idx, column=4, sticky="nsew")
            mid_entry = ctk.CTkEntry(mid_cell, width=76, height=30, justify="center", fg_color=COLORS["surface"], border_color=COLORS["border"])
            mid_entry.insert(0, draft["midterm"])
            mid_entry.pack(padx=6, pady=5)

            fin_cell = ctk.CTkFrame(table_frame, fg_color=row_bg, corner_radius=0)
            fin_cell.grid(row=idx, column=5, sticky="nsew")
            fin_entry = ctk.CTkEntry(fin_cell, width=76, height=30, justify="center", fg_color=COLORS["surface"], border_color=COLORS["border"])
            fin_entry.insert(0, draft["final"])
            fin_entry.pack(padx=6, pady=5)

            total_lbl = ctk.CTkLabel(table_frame, text="—", fg_color=row_bg, text_color=COLORS["primary"], font=("Segoe UI", 12, "bold"))
            total_lbl.grid(row=idx, column=6, sticky="nsew")

            letter_lbl = ctk.CTkLabel(table_frame, text="—", fg_color=row_bg, text_color=COLORS["text_primary"], font=("Segoe UI", 12, "bold"))
            letter_lbl.grid(row=idx, column=7, sticky="nsew")

            result_lbl = ctk.CTkLabel(table_frame, text="—", fg_color=row_bg, text_color=COLORS["text_secondary"], font=("Segoe UI", 12, "bold"))
            result_lbl.grid(row=idx, column=8, sticky="nsew")

            btn_cell = ctk.CTkFrame(table_frame, fg_color=row_bg, corner_radius=0)
            btn_cell.grid(row=idx, column=9, sticky="nsew")
            ctk.CTkButton(
                btn_cell, text="Xem", width=56, height=26,
                fg_color="transparent", hover_color=COLORS["primary_light"],
                text_color=COLORS["primary"], font=("Segoe UI", 11, "bold"),
                command=lambda s=sv: self.open_student_profile_modal(s),
            ).pack(padx=4, pady=6)

            self.row_widgets[code] = {
                "mid": mid_entry, "fin": fin_entry,
                "total": total_lbl, "letter": letter_lbl, "result": result_lbl,
            }
            mid_entry.bind("<KeyRelease>", lambda _e, c=code: self._on_score_change(c))
            fin_entry.bind("<KeyRelease>", lambda _e, c=code: self._on_score_change(c))
            self._refresh_row(code)

    def _build_student_info_table(self, table_frame):
        headers = [("STT", 0), ("Mã SV", 1), ("Họ và tên", 2), ("Lớp HC", 1), ("Ngày sinh", 1), ("Email", 2), ("SĐT", 1)]
        for col, (title, weight) in enumerate(headers):
            table_frame.grid_columnconfigure(col, weight=weight)
            ctk.CTkLabel(
                table_frame, text=title, fg_color=COLORS["primary"], text_color=COLORS["surface"],
                font=("Segoe UI", 12, "bold"), anchor="w", padx=10, pady=9,
            ).grid(row=0, column=col, sticky="ew")

        for idx, sv in enumerate(self._get_filtered_students(), start=1):
            row_bg = COLORS["surface"] if idx % 2 == 1 else COLORS["background"]
            vals = [
                str(idx), sv["student_code"], sv.get("full_name", ""),
                sv.get("class_name", ""), sv.get("dob", "—"),
                sv.get("email", "—"), sv.get("phone", "—"),
            ]
            for col, val in enumerate(vals):
                ctk.CTkLabel(
                    table_frame, text=val, fg_color=row_bg, text_color=COLORS["text_primary"],
                    font=("Segoe UI", 12), anchor="w", padx=10, pady=8,
                ).grid(row=idx, column=col, sticky="nsew")

    def _on_score_change(self, student_code: str):
        w = self.row_widgets.get(student_code)
        if not w:
            return
        self.drafts[student_code] = {
            "midterm": w["mid"].get(),
            "final": w["fin"].get(),
        }
        self._refresh_row(student_code)
        self._update_summary()

    def _refresh_row(self, student_code: str):
        w = self.row_widgets.get(student_code)
        d = self.drafts.get(student_code, {"midterm": "", "final": ""})
        if not w:
            return

        m, bad_m = _parse_score(d["midterm"])
        f, bad_f = _parse_score(d["final"])
        w["mid"].configure(border_color=COLORS["error"] if bad_m else COLORS["border"])
        w["fin"].configure(border_color=COLORS["error"] if bad_f else COLORS["border"])

        if m is not None and f is not None:
            total = calc_total(m, f)
            letter, _ = to_letter_grade(total)
            w["total"].configure(text=f"{total:.2f}")
            w["letter"].configure(text=letter)
            if total >= 5.5:
                w["result"].configure(text="✓ Đạt", text_color=COLORS["success"])
            elif total >= 4.0:
                w["result"].configure(text="! Đạt (TB yếu)", text_color=COLORS["warning"])
            else:
                w["result"].configure(text="✕ Học lại", text_color=COLORS["error"])
        else:
            w["total"].configure(text="—")
            w["letter"].configure(text="—")
            w["result"].configure(text="Chưa đủ điểm", text_color=COLORS["text_secondary"])

    def _update_summary(self):
        entered, passed, total_sum = 0, 0, 0.0
        for sv in self.class_students:
            d = self.drafts.get(sv["student_code"], {"midterm": "", "final": ""})
            m, bad_m = _parse_score(d["midterm"])
            f, bad_f = _parse_score(d["final"])
            if not bad_m and not bad_f and m is not None and f is not None:
                t = calc_total(m, f)
                entered += 1
                total_sum += t
                if t >= 4.0:
                    passed += 1
        pass_rate = round((passed / entered) * 100) if entered else 0
        avg = (total_sum / entered) if entered else 0.0
        self.summary_label.configure(
            text=f"Đã chấm: {entered}/{len(self.class_students)}   ·   Tỷ lệ đạt: {pass_rate}%   ·   ĐTB tổng kết: {avg:.2f}"
        )

    
    def handle_save_all_grades(self):
        cls = self.selected_class
        records = []
        for sv in self.class_students:
            code = sv["student_code"]
            d = self.drafts.get(code, {"midterm": "", "final": ""})
            has_m = d["midterm"].strip() != ""
            has_f = d["final"].strip() != ""
            if not has_m and not has_f:
                continue
            if has_m != has_f:
                self._show_banner(f"Sinh viên {code} ({sv['full_name']}) cần nhập đủ cả điểm quá trình và điểm cuối kỳ.", "error")
                return
            m, bad_m = _parse_score(d["midterm"])
            f, bad_f = _parse_score(d["final"])
            if bad_m or bad_f:
                self._show_banner(f"Điểm của sinh viên {code} phải nằm trong khoảng 0.0 đến 10.0.", "error")
                return
            records.append({"student_code": code, "full_name": sv["full_name"], "midterm": m, "final": f})

        try:
            self._save_batch_to_db(cls, records)
            self._show_banner(f"Đã lưu bảng điểm lớp {cls['class_code']} ({cls['class_name']}) cho {len(records)} sinh viên.", "success")
        except Exception as e:
            self._show_banner(str(e), "error")

    def open_add_student_modal(self):
        cls = self.selected_class
        modal = ctk.CTkToplevel(self)
        modal.title("Thêm sinh viên vào lớp")
        modal.geometry("380x320")
        modal.grab_set()

        entries = {}
        for key, label in [
            ("student_code", "Mã sinh viên (VD: A48999)"),
            ("full_name", "Họ và tên sinh viên"),
            ("email", "Email (không bắt buộc)"),
            ("phone", "Số điện thoại (không bắt buộc)"),
        ]:
            ctk.CTkLabel(modal, text=label, text_color=COLORS["text_primary"]).pack(anchor="w", padx=20, pady=(10, 2))
            e = ctk.CTkEntry(modal, border_color=COLORS["border"])
            e.pack(fill="x", padx=20)
            entries[key] = e

        def submit():
            code = entries["student_code"].get().strip().upper()
            name = entries["full_name"].get().strip()
            if not code or not name:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập Mã SV và Họ tên.")
                return
            db = self._db()
            db["students"].update_one(
                {"student_code": code},
                {"$setOnInsert": {
                    "student_code": code,
                    "full_name": name,
                    "class_name": cls["class_name"],
                    "email": entries["email"].get().strip() or f"{code.lower()}@thanglong.edu.vn",
                    "phone": entries["phone"].get().strip() or "—",
                    "dob": "—",
                }},
                upsert=True,
            )
            db["class_sections"].update_one(
                {"$or": [{"class_id": cls["class_id"]}, {"classId": cls["class_id"]}]},
                {"$addToSet": {"student_codes": code}},
            )
            if code not in cls["student_codes"]:
                cls["student_codes"].append(code)
            modal.destroy()
            self.open_class_detail(cls)

        ctk.CTkButton(
            modal, text="Thêm vào lớp",
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            text_color=COLORS["surface"], command=submit,
        ).pack(fill="x", padx=20, pady=18)

    def open_student_profile_modal(self, sv: dict):
        modal = ctk.CTkToplevel(self)
        modal.title(f"Hồ sơ sinh viên - {sv['student_code']}")
        modal.geometry("460x420")
        modal.grab_set()

        ctk.CTkLabel(
            modal, text=f"{sv['full_name']} ({sv['student_code']})",
            font=("Segoe UI", 16, "bold"), text_color=COLORS["primary"],
        ).pack(anchor="w", padx=20, pady=(16, 4))
        ctk.CTkLabel(
            modal, text=f"Lớp: {sv.get('class_name', '—')} · Email: {sv.get('email', '—')} · SĐT: {sv.get('phone', '—')}",
            text_color=COLORS["text_secondary"], font=("Segoe UI", 12),
        ).pack(anchor="w", padx=20, pady=(0, 12))

        grades = get_scores(sv["student_code"], "Tất cả học kỳ")
        box = ctk.CTkScrollableFrame(modal, fg_color=COLORS["background"], corner_radius=8)
        box.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        if not grades:
            ctk.CTkLabel(box, text="Chưa có lịch sử điểm.", text_color=COLORS["text_secondary"]).pack(pady=20)
        else:
            for g in grades:
                total = float(g["total_score"])
                letter, _ = to_letter_grade(total)
                ctk.CTkLabel(
                    box,
                    text=f"{g['subject_code']} ({g['semester']}): QT {g['midterm_score']} · CK {g['final_score']} → {total:.2f} ({letter})",
                    anchor="w", text_color=COLORS["text_primary"], font=("Segoe UI", 12), padx=10, pady=6,
                ).pack(fill="x")

    def handle_export_file(self):
        if self.role not in ("teacher", "admin"):
            messagebox.showwarning("Từ chối", "Sinh viên không có quyền xuất file.")
            return
        cls = self.selected_class
        ext = ".xlsx" if HAS_OPENPYXL else ".csv"
        filetypes = [("Excel Workbook", "*.xlsx"), ("CSV", "*.csv")] if HAS_OPENPYXL else [("CSV", "*.csv")]
        path = filedialog.asksaveasfilename(
            defaultextension=ext,
            filetypes=filetypes,
            initialfile=f"BangDiem_{cls['class_code']}_{cls['class_name']}{ext}",
        )
        if not path:
            return

        headers = ["STT", "Mã sinh viên", "Họ và tên", "Lớp", "Điểm quá trình (30%)", "Điểm cuối kỳ (70%)", "Điểm tổng kết", "Điểm chữ"]
        rows = []
        for idx, sv in enumerate(self.class_students, start=1):
            d = self.drafts.get(sv["student_code"], {"midterm": "", "final": ""})
            m, bm = _parse_score(d["midterm"])
            f, bf = _parse_score(d["final"])
            if not bm and not bf and m is not None and f is not None:
                total = calc_total(m, f)
                letter, _ = to_letter_grade(total)
                rows.append([idx, sv["student_code"], sv["full_name"], sv["class_name"], m, f, f"{total:.2f}", letter])
            else:
                rows.append([idx, sv["student_code"], sv["full_name"], sv["class_name"], d["midterm"], d["final"], "", ""])

        if path.lower().endswith(".xlsx") and HAS_OPENPYXL:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "BangDiemLop"
            ws.append(headers)
            for r in rows:
                ws.append(r)
            wb.save(path)
        else:
            with open(path, "w", newline="", encoding="utf-8-sig") as fp:
                w = csv.writer(fp)
                w.writerow(headers)
                w.writerows(rows)

        self._show_banner(f"Đã xuất bảng điểm ra file: {path}", "success")

    def handle_import_file(self):
        filetypes = [("Excel / CSV", "*.xlsx *.csv")] if HAS_OPENPYXL else [("CSV", "*.csv")]
        path = filedialog.askopenfilename(filetypes=filetypes)
        if not path:
            return

        if path.lower().endswith(".xlsx") and HAS_OPENPYXL:
            wb = openpyxl.load_workbook(path, data_only=True)
            ws = wb.active
            raw_rows = [list(r) for r in ws.iter_rows(min_row=2, values_only=True)]
        else:
            with open(path, "r", encoding="utf-8-sig") as fp:
                reader = csv.reader(fp)
                next(reader, None)
                raw_rows = list(reader)

        updated = 0
        for row in raw_rows:
            if len(row) < 5:
                continue
            offset = 1 if str(row[0]).strip().isdigit() and len(row) >= 6 else 0
            code = str(row[offset] or "").strip().upper()
            mid_raw = str(row[offset + 3] if row[offset + 3] is not None else "")
            fin_raw = str(row[offset + 4] if row[offset + 4] is not None else "")
            m, bm = _parse_score(mid_raw)
            f, bf = _parse_score(fin_raw)
            if code in self.drafts and not bm and not bf and m is not None and f is not None:
                self.drafts[code] = {"midterm": str(m), "final": str(f)}
                updated += 1

        self.render_class_detail(
            f"Đã nạp điểm từ file cho {updated} sinh viên. Bấm 'Lưu bảng điểm' để lưu vào MongoDB.",
            "success",
        )