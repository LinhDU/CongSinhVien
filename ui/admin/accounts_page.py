from tkinter import messagebox
import tkinter as tk

import customtkinter as ctk
from pymongo.errors import PyMongoError

from config.database import DB_NAME, get_connection
from repositories import admin_repo as repo
from .components import FormDialog, THEME, make_button

ROLE_LABELS = {
    "teacher": "Giảng viên",
    "student": "Sinh viên",
}
ROLE_FROM_LABEL = {v: k for k, v in ROLE_LABELS.items()}


def _get_db():
    conn = get_connection()
    if isinstance(conn, tuple):
        return conn[-1]
    if hasattr(conn, "list_collection_names"):
        return conn
    return conn[DB_NAME]


def _initials(name: str, fallback: str = "") -> str:
    parts = [p for p in str(name or "").strip().split() if p]
    if parts:
        return "".join(p[0].upper() for p in parts[-2:])
    return str(fallback or "?")[:2].upper()


class AccountDetailDialog(ctk.CTkToplevel):
    """Modal xem hồ sơ giảng viên (từ teachers) hoặc sinh viên (từ students)."""

    def __init__(self, master, user_row: dict):
        super().__init__(master, fg_color=THEME["surface"])
        username = str(user_row.get("username", "")).strip().upper()
        role = user_row.get("role", "student")
        is_teacher = role == "teacher"

        title = "Hồ sơ giảng viên" if is_teacher else "Hồ sơ sinh viên"
        self.title(title)
        self.geometry("640x520" if is_teacher else "640x430")
        self.transient(master.winfo_toplevel())

        profile = self._load_profile(username, is_teacher)
        display_name = profile.get("full_name") or user_row.get("full_name") or "-"
        assigned_courses = self._load_teacher_courses(username) if is_teacher else []

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(18, 12))
        ctk.CTkLabel(
            header,
            text=title,
            font=("Segoe UI", 16, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")

        tk.Frame(self, height=1, bg=THEME["border"]).pack(fill="x")

        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=16)

        # Khối avatar + tên + mã
        hero = ctk.CTkFrame(body, fg_color="transparent")
        hero.pack(fill="x", pady=(0, 16))

        avatar = ctk.CTkFrame(
            hero, width=56, height=56, corner_radius=28, fg_color=THEME["primary_light"]
        )
        avatar.pack(side="left", padx=(0, 16))
        avatar.pack_propagate(False)
        ctk.CTkLabel(
            avatar,
            text=_initials(display_name, username),
            font=("Segoe UI", 18, "bold"),
            text_color=THEME["primary"],
        ).pack(expand=True)

        info_grid = ctk.CTkFrame(hero, fg_color="transparent")
        info_grid.pack(side="left", fill="x", expand=True)
        info_grid.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            info_grid, text="HỌ VÀ TÊN",
            font=("Segoe UI", 10, "bold"), text_color=THEME["text_secondary"],
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            info_grid, text=display_name.upper(),
            font=("Segoe UI", 13, "bold"), text_color=THEME["text_primary"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkLabel(
            info_grid, text="MÃ GIẢNG VIÊN" if is_teacher else "MÃ SINH VIÊN",
            font=("Segoe UI", 10, "bold"), text_color=THEME["text_secondary"],
        ).grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(
            info_grid, text=username,
            font=("Consolas", 13, "bold"), text_color=THEME["text_primary"],
        ).grid(row=1, column=1, sticky="w", pady=(2, 0))

        # 2 thẻ thông tin cạnh nhau
        cards = ctk.CTkFrame(body, fg_color="transparent")
        cards.pack(fill="x", pady=(0, 14))
        cards.grid_columnconfigure((0, 1), weight=1, uniform="profile_card")

        if is_teacher:
            left_title = "THÔNG TIN CÔNG TÁC"
            left_rows = [
                ("Vai trò", "Giảng viên"),
                ("Đơn vị / Khoa", profile.get("unit") or "-"),
                ("Bộ môn", profile.get("department") or "-"),
                ("Số môn phụ trách", f"{len(assigned_courses)} môn"),
            ]
            right_rows = [
                ("Quốc gia", profile.get("country") or "-"),
                ("Tỉnh thành", profile.get("province") or "-"),
                ("Di động", profile.get("mobile") or "-"),
                ("Email cá nhân", profile.get("email") or "-"),
            ]
        else:
            left_title = "THÔNG TIN HỌC TẬP"
            left_rows = [
                ("Khóa học", profile.get("cohort") or "-"),
                ("Lớp", profile.get("class_name") or "-"),
                ("Hình thức đào tạo", profile.get("training_type") or "-"),
                ("Căn cước công dân", profile.get("citizen_id") or "-"),
            ]
            right_rows = [
                ("Quốc gia", profile.get("country") or "-"),
                ("Tỉnh thành", profile.get("province") or "-"),
                ("Xã/Phường", profile.get("ward") or "-"),
                ("Di động", profile.get("mobile") or "-"),
                ("Email cá nhân", profile.get("email") or "-"),
            ]

        self._make_info_card(cards, left_title, left_rows).grid(
            row=0, column=0, sticky="nsew", padx=(0, 8)
        )
        self._make_info_card(cards, "THÔNG TIN CÁ NHÂN", right_rows).grid(
            row=0, column=1, sticky="nsew", padx=(8, 0)
        )

        # Khối môn học phụ trách (riêng cho giảng viên)
        if is_teacher:
            course_card = ctk.CTkFrame(
                body,
                fg_color=THEME["row_alt"],
                border_width=1,
                border_color=THEME["border"],
                corner_radius=8,
            )
            course_card.pack(fill="x")
            ctk.CTkLabel(
                course_card,
                text="MÔN HỌC PHỤ TRÁCH",
                font=("Segoe UI", 11, "bold"),
                text_color=THEME["text_primary"],
            ).pack(anchor="w", padx=16, pady=(12, 6))

            if not assigned_courses:
                ctk.CTkLabel(
                    course_card,
                    text="Chưa được phân công môn học nào.",
                    font=("Segoe UI", 12),
                    text_color=THEME["text_secondary"],
                ).pack(anchor="w", padx=16, pady=(0, 12))
            else:
                for i, c in enumerate(assigned_courses):
                    r = ctk.CTkFrame(course_card, fg_color="transparent")
                    r.pack(fill="x", padx=16, pady=(4, 12 if i == len(assigned_courses) - 1 else 4))
                    ctk.CTkLabel(
                        r, text=c.get("subject_code", ""),
                        font=("Consolas", 12, "bold"), text_color=THEME["primary"],
                    ).pack(side="left", padx=(0, 8))
                    ctk.CTkLabel(
                        r, text=c.get("subject_name", ""),
                        font=("Segoe UI", 12), text_color=THEME["text_primary"],
                    ).pack(side="left")
                    ctk.CTkLabel(
                        r, text=f"{c.get('credits', '-')} tín chỉ",
                        font=("Consolas", 11), text_color=THEME["text_secondary"],
                    ).pack(side="right")
                    if i < len(assigned_courses) - 1:
                        tk.Frame(course_card, height=1, bg=THEME["divider"]).pack(fill="x", padx=16)

        self.after(120, self._focus_dialog)

    def _make_info_card(self, parent, title: str, rows: list[tuple[str, str]]):
        card = ctk.CTkFrame(
            parent,
            fg_color=THEME["row_alt"],
            border_width=1,
            border_color=THEME["border"],
            corner_radius=8,
        )
        ctk.CTkLabel(
            card, text=title,
            font=("Segoe UI", 11, "bold"), text_color=THEME["text_primary"],
        ).pack(anchor="w", padx=16, pady=(12, 8))

        for k, v in rows:
            line = ctk.CTkFrame(card, fg_color="transparent")
            line.pack(fill="x", padx=16, pady=3)
            ctk.CTkLabel(
                line, text=f"{k}:",
                font=("Segoe UI", 12), text_color=THEME["text_secondary"],
            ).pack(side="left")
            ctk.CTkLabel(
                line, text=str(v),
                font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"],
            ).pack(side="right")

        ctk.CTkFrame(card, height=8, fg_color="transparent").pack()
        return card

    def _load_profile(self, code: str, is_teacher: bool) -> dict:
        try:
            db = _get_db()
            if is_teacher:
                col = "teachers" if "teachers" in db.list_collection_names() else "teacher"
                return db[col].find_one({"teacher_code": code}) or {}
            return db["students"].find_one({"student_code": code}) or {}
        except Exception as err:
            print("Lỗi đọc hồ sơ:", err)
            return {}

    def _load_teacher_courses(self, teacher_code: str) -> list[dict]:
        try:
            return [
                c for c in repo.list_courses()
                if str(c.get("teacher_code", "")).strip().upper() == teacher_code
            ]
        except Exception:
            return []

    def _focus_dialog(self):
        if self.winfo_exists():
            self.grab_set()
            self.focus_force()


class AccountsPage(ctk.CTkFrame):
    """Trang Quản lý tài khoản chia 2 tab Giảng viên / Sinh viên, ẩn admin."""

    def __init__(self, master, user):
        super().__init__(master, fg_color="transparent")
        self.user = user
        self.rows: list[dict] = []
        self.active_role = "teacher"
        self.dialog = None
        self._toast_job = None

        # Thanh công cụ: ô tìm kiếm trái + nút + Thêm tài khoản phải
        toolbar = ctk.CTkFrame(
            self,
            fg_color=THEME["surface"],
            border_width=1,
            border_color=THEME["border"],
            corner_radius=12,
        )
        toolbar.pack(fill="x", pady=(0, 12))

        self.search_entry = ctk.CTkEntry(
            toolbar,
            width=280,
            height=36,
            corner_radius=6,
            fg_color=THEME["background"],
            border_color=THEME["border"],
            text_color=THEME["text_primary"],
            placeholder_text="Tìm tài khoản giảng viên...",
        )
        self.search_entry.pack(side="left", padx=14, pady=12)
        self.search_entry.bind("<KeyRelease>", lambda _e: self.render())

        make_button(
            toolbar,
            "+ Thêm tài khoản",
            lambda: self.open_form(None),
            width=152,
            height=36,
            side="right",
            padx=14,
            pady=12,
        )

        # Banner thông báo xanh (ẩn mặc định)
        self.toast_frame = ctk.CTkFrame(
            self,
            fg_color=THEME["success_bg"],
            border_width=1,
            border_color=THEME["success"],
            corner_radius=8,
        )
        self.toast_label = ctk.CTkLabel(
            self.toast_frame,
            text="",
            font=("Segoe UI", 12, "bold"),
            text_color=THEME["success"],
        )
        self.toast_label.pack(anchor="w", padx=14, pady=8)

        # Card bảng chính có 2 tab nằm ngay trên dòng TÀI KHOẢN
        self.table_card = ctk.CTkFrame(
            self,
            fg_color=THEME["surface"],
            border_width=1,
            border_color=THEME["border"],
            corner_radius=12,
        )
        self.table_card.pack(fill="both", expand=True)

        # Thanh 2 tab
        tab_bar = ctk.CTkFrame(self.table_card, fg_color="transparent")
        tab_bar.pack(fill="x", padx=20, pady=(6, 0))

        self.tab_buttons = {}
        self.tab_lines = {}
        for role_key, label in (("teacher", "Giảng viên"), ("student", "Sinh viên")):
            wrap = ctk.CTkFrame(tab_bar, fg_color="transparent")
            wrap.pack(side="left", padx=(0, 22))
            btn = ctk.CTkButton(
                wrap,
                text=label,
                width=0,
                height=36,
                fg_color="transparent",
                hover_color=THEME["surface"],
                font=("Segoe UI", 13, "bold"),
                text_color=THEME["text_secondary"],
                command=lambda r=role_key: self._switch_tab(r),
            )
            btn.pack()
            line = tk.Frame(wrap, height=2, bg=THEME["surface"])
            line.pack(fill="x")
            self.tab_buttons[role_key] = btn
            self.tab_lines[role_key] = line

        tk.Frame(self.table_card, height=1, bg=THEME["border"]).pack(fill="x")

        # Header bảng
        self._cols = [
            ("TÀI KHOẢN", 2, "w"),
            ("HỌ VÀ TÊN", 4, "w"),
            ("VAI TRÒ", 2, "w"),
            ("THAO TÁC", 3, "e"),
        ]
        hdr = ctk.CTkFrame(self.table_card, fg_color=THEME["background"], corner_radius=0)
        hdr.pack(fill="x", padx=2)
        for i, (title, weight, align) in enumerate(self._cols):
            hdr.grid_columnconfigure(i, weight=weight, uniform="acc_col")
            ctk.CTkLabel(
                hdr, text=title,
                font=("Segoe UI", 10, "bold"),
                text_color=THEME["text_secondary"],
                anchor=align,
            ).grid(row=0, column=i, padx=16, pady=11, sticky="ew")
        tk.Frame(self.table_card, height=1, bg=THEME["border"]).pack(fill="x")

        self.body = ctk.CTkScrollableFrame(
            self.table_card,
            fg_color=THEME["surface"],
            corner_radius=0,
            scrollbar_button_color="#D4D4D8",
            scrollbar_button_hover_color="#A1A1AA",
        )
        self.body.pack(fill="both", expand=True, padx=2, pady=(0, 6))

        self.reload()

    def _switch_tab(self, role: str):
        self.active_role = role
        label = ROLE_LABELS[role].lower()
        self.search_entry.configure(placeholder_text=f"Tìm tài khoản {label}...")
        self.render()

    def _update_tabs(self, teacher_count: int, student_count: int):
        counts = {"teacher": teacher_count, "student": student_count}
        for role_key, label in ROLE_LABELS.items():
            active = role_key == self.active_role
            self.tab_buttons[role_key].configure(
                text=f"{label} ({counts[role_key]})",
                text_color=THEME["primary"] if active else THEME["text_secondary"],
            )
            self.tab_lines[role_key].configure(
                bg=THEME["primary"] if active else THEME["surface"]
            )

    def reload(self):
        try:
            # Ẩn hoàn toàn tài khoản admin
            self.rows = [
                u for u in repo.list_users()
                if u.get("role") in ("teacher", "student")
            ]
        except PyMongoError as error:
            self.rows = []
            messagebox.showerror("Lỗi cơ sở dữ liệu", str(error))
        self.render()

    def render(self):
        for w in self.body.winfo_children():
            w.destroy()

        teacher_count = sum(1 for r in self.rows if r.get("role") == "teacher")
        student_count = sum(1 for r in self.rows if r.get("role") == "student")
        self._update_tabs(teacher_count, student_count)

        keyword = self.search_entry.get().strip().lower()
        filtered = [
            r for r in self.rows
            if r.get("role") == self.active_role
            and (
                not keyword
                or keyword in f"{r.get('username', '')} {r.get('full_name', '')}".lower()
            )
        ]

        if not filtered:
            ctk.CTkLabel(
                self.body,
                text=f"Không có tài khoản {ROLE_LABELS[self.active_role].lower()} phù hợp.",
                font=("Segoe UI", 13),
                text_color=THEME["text_secondary"],
            ).pack(pady=40)
            return

        for idx, row_data in enumerate(filtered):
            rf = ctk.CTkFrame(
                self.body,
                fg_color=THEME["surface"] if idx % 2 == 0 else THEME["row_alt"],
                corner_radius=0,
            )
            rf.pack(fill="x")
            for i, (_, weight, _) in enumerate(self._cols):
                rf.grid_columnconfigure(i, weight=weight, uniform="acc_col")

            ctk.CTkLabel(
                rf,
                text=row_data.get("username", ""),
                font=("Consolas", 12, "bold"),
                text_color=THEME["primary"],
                anchor="w",
            ).grid(row=0, column=0, padx=16, pady=12, sticky="ew")

            ctk.CTkLabel(
                rf,
                text=row_data.get("full_name", "-"),
                font=("Segoe UI", 12),
                text_color=THEME["text_primary"],
                anchor="w",
            ).grid(row=0, column=1, padx=16, pady=12, sticky="ew")

            ctk.CTkLabel(
                rf,
                text=ROLE_LABELS.get(row_data.get("role"), "-"),
                font=("Segoe UI", 12),
                text_color=THEME["text_secondary"],
                anchor="w",
            ).grid(row=0, column=2, padx=16, pady=12, sticky="ew")

            actions = ctk.CTkFrame(rf, fg_color="transparent")
            actions.grid(row=0, column=3, padx=14, pady=8, sticky="e")

            del_btn = ctk.CTkButton(
                actions,
                text="\U0001F5D1",
                width=30,
                height=30,
                corner_radius=6,
                fg_color="transparent",
                hover_color=THEME["error_bg"],
                text_color=THEME["text_secondary"],
                font=("Segoe UI Symbol", 13),
                command=lambda r=row_data: self.delete_row(r),
            )
            del_btn.pack(side="right", padx=(2, 0))

            edit_btn = ctk.CTkButton(
                actions,
                text="\u270E",
                width=30,
                height=30,
                corner_radius=6,
                fg_color="transparent",
                hover_color=THEME["primary_light"],
                text_color=THEME["text_secondary"],
                font=("Segoe UI Symbol", 14),
                command=lambda r=row_data: self.open_form(r),
            )
            edit_btn.pack(side="right", padx=(2, 0))

            make_button(
                actions,
                "Xem thông tin",
                lambda r=row_data: AccountDetailDialog(self, r),
                width=108,
                height=30,
                outline=True,
                font=("Segoe UI", 11, "bold"),
                side="right",
                padx=(0, 6),
            )

            tk.Frame(self.body, height=1, bg=THEME["divider"]).pack(fill="x")

    def open_form(self, row):
        is_new = row is None
        default_role_label = ROLE_LABELS.get(
            (row or {}).get("role", self.active_role), "Giảng viên"
        )
        fields = [
            {"key": "username", "label": "Tài khoản *", "locked": not is_new},
            {"key": "full_name", "label": "Họ và tên *"},
            {
                "key": "role_label",
                "label": "Vai trò *",
                "option_menu": ["Giảng viên", "Sinh viên"],
                "default": default_role_label,
            },
            {
                "key": "password",
                "label": "Mật khẩu *" if is_new else "Mật khẩu mới (để trống nếu giữ nguyên)",
                "secret": True,
            },
            {
                "key": "confirm_password",
                "label": "Nhập lại mật khẩu *" if is_new else "Nhập lại mật khẩu mới",
                "secret": True,
            },
        ]

        init_values = {}
        if row:
            init_values = {
                "username": row.get("username", ""),
                "full_name": row.get("full_name", ""),
                "role_label": default_role_label,
            }

        def on_save(data):
            username = str(data.get("username", "")).strip().upper()
            full_name = str(data.get("full_name", "")).strip()
            role = ROLE_FROM_LABEL.get(data.get("role_label", ""), "student")
            pw = str(data.get("password", "")).strip()
            cpw = str(data.get("confirm_password", "")).strip()

            if not username:
                raise ValueError("Vui lòng nhập tên tài khoản.")
            if is_new and any(u.get("username", "").upper() == username for u in self.rows):
                raise ValueError(f"Tài khoản {username} đã tồn tại.")
            if not full_name:
                raise ValueError("Vui lòng nhập họ và tên.")
            if is_new and len(pw) < 6:
                raise ValueError("Mật khẩu phải có ít nhất 6 ký tự.")
            if not is_new and pw and len(pw) < 6:
                raise ValueError("Mật khẩu mới phải có ít nhất 6 ký tự.")
            if (is_new or pw) and cpw != pw:
                raise ValueError("Mật khẩu nhập lại không khớp.")

            payload = {
                "username": username,
                "full_name": full_name,
                "role": role,
            }
            if pw:
                payload["password"] = pw

            repo.save_user(payload, is_new, self.user.get("username", ""))
            self.active_role = role
            self.reload()
            self.show_toast(
                f"Đã {'thêm' if is_new else 'cập nhật'} tài khoản thành công."
            )

        title = "Thêm tài khoản" if is_new else "Cập nhật tài khoản"
        self.dialog = FormDialog(self, title, fields, init_values, on_save)

    def delete_row(self, row):
        username = row.get("username", "")
        if not messagebox.askyesno(
            "Xác nhận xóa", f"Xóa tài khoản {username} - {row.get('full_name', '')}?"
        ):
            return
        try:
            repo.delete_user(username)
        except ValueError as error:
            messagebox.showwarning("Thông báo", str(error))
            return
        except PyMongoError as error:
            messagebox.showerror("Lỗi cơ sở dữ liệu", str(error))
            return
        self.reload()
        self.show_toast("Đã xóa tài khoản.")

    def show_toast(self, message: str):
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self.toast_label.configure(text=f"✓  {message}")
        self.toast_frame.pack(fill="x", pady=(0, 10), before=self.table_card)
        self._toast_job = self.after(3000, self._hide_toast)

    def _hide_toast(self):
        if self.toast_frame.winfo_exists():
            self.toast_frame.pack_forget()
        self._toast_job = None