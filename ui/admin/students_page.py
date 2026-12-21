from tkinter import messagebox

import customtkinter as ctk
from pymongo.errors import PyMongoError

from repositories import admin_repo as repo
from .components import PaginationBar, THEME, calc_pages, make_badge, make_button

import re

def _cohort_from_class(class_name: str) -> str:
    m = re.match(r"^[A-Za-z]+(\d{2})", class_name.strip())
    return f"Khóa {m.group(1)}" if m else "Khác"

class StudentsPage(ctk.CTkFrame):

    class_page_size = 10
    student_page_size = 15

    TABLE_COLS = [
        ("STT", 1, "center"),
        ("MÃ SINH VIÊN", 2, "w"),
        ("HỌ VÀ TÊN", 5, "w"),
        ("THAO TÁC", 2, "e"),
    ]

    DETAIL_FIELDS = [
        ("student_code", "Mã sinh viên"), ("full_name", "Họ và tên"),
        ("citizen_id", "CMND/CCCD"), ("class_name", "Lớp"),
        ("cohort", "Khóa học"), ("position", "Chức vụ"),
        ("target_group", "Đối tượng"), ("youth_union", "Đoàn"),
        ("union_date", "Ngày vào Đoàn"), ("party", "Đảng"),
        ("party_date", "Ngày vào Đảng"), ("training_type", "Hình thức đào tạo"),
        ("advisor", "Cố vấn học tập"), ("advisor_contact", "Liên hệ cố vấn"),
        ("ethnicity", "Dân tộc"), ("religion", "Tôn giáo"),
        ("country", "Quốc gia"), ("province", "Tỉnh thành"),
        ("ward", "Xã/Phường"), ("mobile", "Di động"),
        ("phone", "Điện thoại"), ("email", "Email cá nhân"),
    ]

    def __init__(self, master, user):
        super().__init__(master, fg_color="transparent")
        self.user = user
        self.students = []
        self.selected_class = None
        self.class_keyword = ""
        self.selected_cohort = "Tất cả khóa"
        self.student_keyword = ""
        self.show_classes(reload_data=True)

    def clear_content(self):
        for widget in self.winfo_children():
            widget.destroy()

    def load_students(self):
        try:
            self.students = repo.list_students()
        except PyMongoError as error:
            self.students = []
            messagebox.showerror("Lỗi cơ sở dữ liệu", str(error), parent=self)

    def _class_counts(self):
        counts = {}
        for s in self.students:
            name = str(s.get("class_name", "")).strip()
            if name:
                counts[name] = counts.get(name, 0) + 1
        items = sorted(counts.items())
        kw = self.class_keyword.strip().lower()
        if self.selected_cohort != "Tất cả khóa":
            items = [(n, c) for n, c in items if _cohort_from_class(n) == self.selected_cohort]
        if kw:
            items = [(n, c) for n, c in items if kw in n.lower()]
        return items

    def show_classes(self, page: int = 1, reload_data: bool = False):
        self.clear_content()
        self.selected_class = None
        if reload_data or not self.students:
            self.load_students()

        # Thanh tìm kiếm lớp học (card trắng giống Remix)
        bar = ctk.CTkFrame(
            self, fg_color=THEME["surface"], border_width=1,
            border_color=THEME["border"], corner_radius=12,
        )
        bar.pack(fill="x", pady=(0, 12))

        entry = ctk.CTkEntry(
            bar, width=300, height=36, corner_radius=6,
            fg_color=THEME["background"], border_color=THEME["border"],
            text_color=THEME["text_primary"], placeholder_text="Tìm theo mã lớp (vd: TT3601)...",
        )
        entry.insert(0, self.class_keyword)
        entry.pack(side="left", padx=14, pady=12)

        def _search(_e=None):
            self.class_keyword = entry.get()
            self.show_classes(page=1)

        entry.bind("<Return>", _search)
        make_button(bar, "Tìm lớp", _search, width=90, height=34, outline=True, side="left")

        classes = self._class_counts()
        cohorts = sorted({
            _cohort_from_class(str(s.get("class_name", "")))
            for s in self.students
            if str(s.get("class_name", "")).strip()
        })
        cohort_options = ["Tất cả khóa", *cohorts]
        if self.selected_cohort not in cohort_options:
            self.selected_cohort = "Tất cả khóa"

        def _on_cohort_change(val):
            self.selected_cohort = val
            self.show_classes(page=1)

        cohort_menu = ctk.CTkOptionMenu(
            bar,
            values=cohort_options,
            width=150,
            height=34,
            corner_radius=6,
            fg_color=THEME["primary"],
            button_color=THEME["primary"],
            button_hover_color=THEME["primary_hover"],
            text_color="#FFFFFF",
            dropdown_fg_color=THEME["surface"],
            dropdown_text_color=THEME["text_primary"],
            command=_on_cohort_change,
        )
        cohort_menu.set(self.selected_cohort)
        cohort_menu.pack(side="right", padx=14, pady=12)

        ctk.CTkLabel(
            bar,
            text="Khóa học:",
            font=("Segoe UI", 12, "bold"),
            text_color=THEME["text_secondary"],
        ).pack(side="right", pady=12)

        classes = self._class_counts()

        if not classes:
            empty = ctk.CTkFrame(
                self, fg_color=THEME["surface"], border_width=1,
                border_color=THEME["border"], corner_radius=12,
            )
            empty.pack(fill="both", expand=True)
            ctk.CTkLabel(
                empty, text="Không tìm thấy lớp học phù hợp.",
                font=("Segoe UI", 13), text_color=THEME["text_secondary"],
            ).pack(pady=48)
            return

        total = len(classes)
        total_pages = calc_pages(total, self.class_page_size)
        page = min(max(1, page), total_pages)
        start = (page - 1) * self.class_page_size

        pager = PaginationBar(self, lambda p: self.show_classes(p))
        pager.pack(side="bottom", fill="x", pady=(10, 0))
        pager.update(page, total_pages, total, unit="lớp")

        container = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_button_color="#D4D4D8",
            scrollbar_button_hover_color="#A1A1AA",
        )
        container.pack(fill="both", expand=True)

        for class_name, count in classes[start : start + self.class_page_size]:
            card = ctk.CTkFrame(
                container, fg_color=THEME["surface"], border_width=1,
                border_color=THEME["border"], corner_radius=12,
            )
            card.pack(fill="x", pady=(0, 8))

            ctk.CTkLabel(
                card, text=class_name,
                font=("Consolas", 16, "bold"), text_color=THEME["text_primary"],
            ).pack(side="left", padx=(20, 12), pady=15)

            make_badge(card, f"{count} sinh viên").pack(side="left")

            make_button(
                card, "Xem danh sách",
                lambda name=class_name: self._open_class(name),
                width=132, height=34, side="right", padx=16, pady=12,
            )

    def _open_class(self, class_name: str):
        self.student_keyword = ""
        self.show_students(class_name, page=1)

    def show_students(self, class_name: str, page: int = 1):
        self.clear_content()
        self.selected_class = class_name

        # Toolbar trên cùng (gọn, không lặp tiêu đề lớn)
        bar = ctk.CTkFrame(
            self, fg_color=THEME["surface"], border_width=1,
            border_color=THEME["border"], corner_radius=12,
        )
        bar.pack(fill="x", pady=(0, 12))

        make_button(
            bar, "← Danh sách lớp", lambda: self.show_classes(1),
            width=140, height=34, outline=True, side="left", padx=(14, 12), pady=12,
        )
        ctk.CTkLabel(
            bar, text=f"Lớp {class_name}",
            font=("Consolas", 15, "bold"), text_color=THEME["text_primary"],
        ).pack(side="left", padx=(0, 10))

        kw = self.student_keyword.strip().lower()
        students_in_class = sorted(
            (
                s for s in self.students
                if str(s.get("class_name", "")).strip() == class_name
                and (
                    not kw
                    or kw in str(s.get("student_code", "")).lower()
                    or kw in str(s.get("full_name", "")).lower()
                )
            ),
            key=lambda s: str(s.get("student_code", "")),
        )
        make_badge(bar, f"{len(students_in_class)} sinh viên").pack(side="left")

        entry = ctk.CTkEntry(
            bar, width=220, height=34, corner_radius=6,
            fg_color=THEME["background"], border_color=THEME["border"],
            text_color=THEME["text_primary"], placeholder_text="Tìm mã SV hoặc họ tên...",
        )
        entry.insert(0, self.student_keyword)
        entry.pack(side="right", padx=14, pady=12)

        def _search_sv(_e=None):
            self.student_keyword = entry.get()
            self.show_students(class_name, page=1)

        entry.bind("<Return>", _search_sv)

        total = len(students_in_class)
        total_pages = calc_pages(total, self.student_page_size)
        page = min(max(1, page), total_pages)
        start = (page - 1) * self.student_page_size

        pager = PaginationBar(self, lambda p: self.show_students(class_name, p))
        pager.pack(side="bottom", fill="x", pady=(10, 0))
        pager.update(page, total_pages, total, unit="sinh viên")

        # Card bảng chuẩn Remix (header #F7F7F8, cột căn thẳng hàng tuyệt đối)
        table = ctk.CTkFrame(
            self, fg_color=THEME["surface"], border_width=1,
            border_color=THEME["border"], corner_radius=12,
        )
        table.pack(fill="both", expand=True)

        header = ctk.CTkFrame(table, fg_color=THEME["background"], corner_radius=0, height=40)
        header.pack(fill="x", padx=2, pady=(2, 0))
        header.pack_propagate(False)
        for col, (text, weight, align) in enumerate(self.TABLE_COLS):
            header.grid_columnconfigure(col, weight=weight, uniform="sv_col")
            anchor = align
            ctk.CTkLabel(
                header, text=text,
                font=("Segoe UI", 10, "bold"), text_color=THEME["text_secondary"],
                anchor=anchor,
            ).grid(row=0, column=col, padx=14, pady=10, sticky="ew")

        ctk.CTkFrame(table, height=1, fg_color=THEME["border"]).pack(fill="x")

        body = ctk.CTkScrollableFrame(
            table, fg_color="transparent",
            scrollbar_button_color="#D4D4D8",
            scrollbar_button_hover_color="#A1A1AA",
        )
        body.pack(fill="both", expand=True, padx=2, pady=(0, 4))

        page_items = students_in_class[start : start + self.student_page_size]
        if not page_items:
            ctk.CTkLabel(
                body, text="Không có sinh viên phù hợp.",
                font=("Segoe UI", 13), text_color=THEME["text_secondary"],
            ).pack(pady=36)
            return

        for offset, student in enumerate(page_items):
            idx = start + offset + 1
            bg = THEME["surface"] if offset % 2 == 0 else THEME["row_alt"]
            row = ctk.CTkFrame(body, fg_color=bg, corner_radius=0)
            row.pack(fill="x")
            for col, (_, weight, _) in enumerate(self.TABLE_COLS):
                row.grid_columnconfigure(col, weight=weight, uniform="sv_col")

            ctk.CTkLabel(
                row, text=str(idx),
                font=("Consolas", 12), text_color=THEME["text_secondary"], anchor="center",
            ).grid(row=0, column=0, padx=14, pady=11, sticky="ew")

            ctk.CTkLabel(
                row, text=student.get("student_code", ""),
                font=("Consolas", 12, "bold"), text_color=THEME["primary"], anchor="w",
            ).grid(row=0, column=1, padx=14, pady=11, sticky="ew")

            ctk.CTkLabel(
                row, text=student.get("full_name", ""),
                font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"], anchor="w",
            ).grid(row=0, column=2, padx=14, pady=11, sticky="ew")

            action_cell = ctk.CTkFrame(row, fg_color="transparent")
            action_cell.grid(row=0, column=3, padx=14, pady=7, sticky="e")
            make_button(
                action_cell, "Xem thông tin",
                lambda s=student: self.show_student_detail(s),
                width=118, height=30, outline=True, font=("Segoe UI", 11, "bold"),
            ).pack(side="right")

            ctk.CTkFrame(body, height=1, fg_color=THEME["divider"]).pack(fill="x")

    def show_student_detail(self, student):
        dialog = ctk.CTkToplevel(self, fg_color=THEME["surface"])
        dialog.title("Hồ sơ sinh viên")
        dialog.geometry("620x660")
        dialog.transient(self.winfo_toplevel())

        head = ctk.CTkFrame(dialog, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(20, 12))
        ctk.CTkLabel(
            head, text="HỒ SƠ CHI TIẾT SINH VIÊN",
            font=("Segoe UI", 16, "bold"), text_color=THEME["text_primary"],
        ).pack(anchor="w")
        ctk.CTkFrame(
            head, width=40, height=3, fg_color=THEME["primary"], corner_radius=2
        ).pack(anchor="w", pady=(5, 0))

        make_button(dialog, "Đóng", dialog.destroy, width=100, height=34, side="bottom", pady=14)

        detail = ctk.CTkScrollableFrame(
            dialog, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=10,
        )
        detail.pack(fill="both", expand=True, padx=24, pady=(0, 4))

        for idx, (key, label) in enumerate(self.DETAIL_FIELDS):
            raw = student.get(key, "")
            value = str(raw).strip() if raw is not None else ""
            row = ctk.CTkFrame(
                detail,
                fg_color=THEME["surface"] if idx % 2 == 0 else THEME["row_alt"],
                corner_radius=0,
            )
            row.pack(fill="x")
            ctk.CTkLabel(
                row, text=label, width=170, anchor="w",
                font=("Segoe UI", 11, "bold"), text_color=THEME["text_secondary"],
            ).pack(side="left", padx=14, pady=9)
            ctk.CTkLabel(
                row, text=value or "Chưa cập nhật", anchor="w",
                font=("Segoe UI", 12),
                text_color=THEME["text_primary"] if value else THEME["text_secondary"],
                wraplength=340,
            ).pack(side="left", padx=8, pady=9)
            ctk.CTkFrame(detail, height=1, fg_color=THEME["divider"]).pack(fill="x")

        dialog.after(150, dialog.grab_set)