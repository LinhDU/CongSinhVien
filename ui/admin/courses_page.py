import tkinter as tk
import customtkinter as ctk
from config.database import DB_NAME, get_connection
from repositories import admin_repo as repo
from .components import THEME, make_pencil_icon, make_trash_icon
from tkinter import messagebox
from pymongo.database import Database

def _get_db():
    conn = get_connection()
    return conn if isinstance(conn, Database) else conn[DB_NAME]

def _get_subjects_col(db):
    names = db.list_collection_names()
    for candidate in ("courses", "subjects", "mon_hoc"):
        if candidate in names and db[candidate].count_documents({}) > 0:
            return db[candidate]
    for name in names:
        doc = db[name].find_one({"subject_code": {"$exists": True}, "subject_name": {"$exists": True}})
        if doc and "student_code" not in doc:
            return db[name]
    return db["courses"] if "courses" in names else db["subjects"]

def _fetch_all_courses() -> list[dict]:
    for fn_name in ("list_courses", "list_subjects", "get_courses", "get_subjects"):
        fn = getattr(repo, fn_name, None)
        if callable(fn):
            rows = list(fn())
            if rows:
                return rows
    db = _get_db()
    col = _get_subjects_col(db)
    rows = list(col.find({}, {"_id": 0}).sort("subject_code", 1))
    print(f"[DEBUG] collections={db.list_collection_names()} | picked={col.name} | count={len(rows)}")
    return rows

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


class CourseFormDialog(ctk.CTkToplevel):
    def __init__(self, parent, row: dict | None, default_major: str, existing_codes: list[str], on_save):
        super().__init__(parent)
        self.row = row
        self.is_new = row is None
        self.existing_codes = {c.upper() for c in existing_codes}
        self.on_save = on_save

        self.title("Thêm học phần" if self.is_new else "Cập nhật học phần")
        self.geometry("480x560")
        self.resizable(False, False)
        self.configure(fg_color=THEME["surface"])
        self.transient(parent.winfo_toplevel())
        self.grab_set()

        self._build_ui(default_major)

    def _build_ui(self, default_major: str):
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

        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(16, 8))

        title_text = "Thêm học phần" if self.is_new else "Cập nhật học phần"
        ctk.CTkLabel(
            body, text=title_text,
            font=("Segoe UI", 16, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w")
        ctk.CTkFrame(body, width=36, height=3, fg_color=THEME["primary"], corner_radius=2).pack(anchor="w", pady=(4, 12))

        # Mã HP
        ctk.CTkLabel(body, text="Mã HP *", font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"]).pack(anchor="w")
        self.code_entry = ctk.CTkEntry(
            body, height=36, corner_radius=6,
            font=("Consolas", 13),
            fg_color="#F0F0F2" if not self.is_new else "#F7F7F8",
            border_color=THEME["border"],
            text_color=THEME["text_secondary"] if not self.is_new else THEME["text_primary"],
        )
        self.code_entry.pack(fill="x", pady=(4, 10))
        if not self.is_new:
            self.code_entry.insert(0, str(self.row.get("subject_code", "")))
            self.code_entry.configure(state="disabled")
        else:
            self.code_entry.configure(placeholder_text="Ví dụ: CS305")

        # Tên học phần
        ctk.CTkLabel(body, text="Tên học phần *", font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"]).pack(anchor="w")
        self.name_entry = ctk.CTkEntry(
            body, height=36, corner_radius=6,
            font=("Segoe UI", 13),
            fg_color="#F7F7F8", border_color=THEME["border"],
            text_color=THEME["text_primary"],
            placeholder_text="Ví dụ: Phân tích thiết kế hệ thống",
        )
        self.name_entry.pack(fill="x", pady=(4, 10))
        if not self.is_new:
            self.name_entry.insert(0, str(self.row.get("subject_name", "")))

        # Số tín chỉ & Số tiết
        num_row = ctk.CTkFrame(body, fg_color="transparent")
        num_row.pack(fill="x", pady=(0, 10))
        num_row.grid_columnconfigure(0, weight=1)
        num_row.grid_columnconfigure(1, weight=1)

        left = ctk.CTkFrame(num_row, fg_color="transparent")
        left.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(left, text="Số tín chỉ *", font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"]).pack(anchor="w")
        self.credits_entry = ctk.CTkEntry(
            left, height=36, corner_radius=6, font=("Consolas", 13),
            fg_color="#F7F7F8", border_color=THEME["border"], text_color=THEME["text_primary"],
            placeholder_text="3",
        )
        self.credits_entry.pack(fill="x", pady=(4, 0))
        if not self.is_new and self.row.get("credits") not in (None, ""):
            self.credits_entry.insert(0, str(self.row.get("credits")))

        right = ctk.CTkFrame(num_row, fg_color="transparent")
        right.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        ctk.CTkLabel(right, text="Số tiết *", font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"]).pack(anchor="w")
        self.periods_entry = ctk.CTkEntry(
            right, height=36, corner_radius=6, font=("Consolas", 13),
            fg_color="#F7F7F8", border_color=THEME["border"], text_color=THEME["text_primary"],
            placeholder_text="45",
        )
        self.periods_entry.pack(fill="x", pady=(4, 0))
        if not self.is_new and self.row.get("total_periods") not in (None, ""):
            self.periods_entry.insert(0, str(self.row.get("total_periods")))

        # Ngành học (chọn nhiều)
        ctk.CTkLabel(
            body, text="Ngành học * (chọn nhiều)",
            font=("Segoe UI", 12, "bold"), text_color=THEME["text_primary"],
        ).pack(anchor="w", pady=(0, 4))

        box = ctk.CTkFrame(
            body, fg_color="#F7F7F8",
            border_width=1, border_color=THEME["border"], corner_radius=6,
        )
        box.pack(fill="x", pady=(0, 4))
        box.grid_columnconfigure(0, weight=1)
        box.grid_columnconfigure(1, weight=1)

        selected_init = set(_get_majors(self.row)) if not self.is_new else {default_major}
        self.major_vars: dict[str, tk.BooleanVar] = {}
        for idx, major in enumerate(MAJORS):
            var = tk.BooleanVar(value=major in selected_init)
            self.major_vars[major] = var
            cb = ctk.CTkCheckBox(
                box, text=major, variable=var,
                font=("Segoe UI", 12),
                text_color=THEME["text_primary"],
                fg_color=THEME["primary"],
                hover_color="#6D0000",
                border_color="#B4B4BC",
                corner_radius=4,
            )
            cb.grid(row=idx // 2, column=idx % 2, sticky="w", padx=10, pady=5)

    def _show_error(self, msg: str):
        messagebox.showwarning("Thông báo", msg, parent=self)

    def _submit(self):
        code = (
            str(self.row.get("subject_code", "")).strip().upper()
            if not self.is_new
            else self.code_entry.get().strip().upper()
        )
        name = self.name_entry.get().strip()
        credits_raw = self.credits_entry.get().strip()
        periods_raw = self.periods_entry.get().strip()
        majors = [m for m, v in self.major_vars.items() if v.get()]

        if not code:
            return self._show_error("Vui lòng nhập mã học phần.")
        if self.is_new and code in self.existing_codes:
            return self._show_error(f"Mã học phần {code} đã tồn tại.")
        if not name:
            return self._show_error("Vui lòng nhập tên học phần.")
        if not credits_raw.isdigit() or int(credits_raw) <= 0:
            return self._show_error("Số tín chỉ phải là số nguyên lớn hơn 0.")
        if not periods_raw.isdigit() or int(periods_raw) <= 0:
            return self._show_error("Số tiết phải là số nguyên lớn hơn 0.")
        if not majors:
            return self._show_error("Vui lòng chọn ít nhất 1 ngành học.")

        payload = {
            "subject_code": code,
            "subject_name": name,
            "credits": int(credits_raw),
            "total_periods": int(periods_raw),
            "majors": majors,
            "classroom": self.row.get("classroom", "-") if self.row else "-",
            "teacher_code": self.row.get("teacher_code", "") if self.row else "",
            "knowledge_block": self.row.get("knowledge_block", "-") if self.row else "-",
        }
        if self.row and self.row.get("recommended_semester"):
            payload["recommended_semester"] = self.row["recommended_semester"]

        self.on_save(payload, self.is_new)
        self.destroy()


class ConfirmDeleteDialog(ctk.CTkToplevel):
    def __init__(self, parent, row: dict, on_confirm):
        super().__init__(parent)
        self.on_confirm = on_confirm
        self.title("Xác nhận xóa")
        self.geometry("380x170")
        self.resizable(False, False)
        self.configure(fg_color=THEME["surface"])
        self.transient(parent.winfo_toplevel())
        self.grab_set()

        wrap = ctk.CTkFrame(self, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(
            wrap, text="Xác nhận xóa",
            font=("Segoe UI", 15, "bold"), text_color=THEME["text_primary"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            wrap,
            text=f"Xóa môn {row['subject_code']} - {row.get('subject_name', '')}?",
            font=("Segoe UI", 13), text_color=THEME["text_secondary"],
            wraplength=330, justify="left",
        ).pack(anchor="w", pady=(8, 18))

        btns = ctk.CTkFrame(wrap, fg_color="transparent")
        btns.pack(fill="x")
        ctk.CTkButton(
            btns, text="Xóa", width=84, height=34, corner_radius=6,
            fg_color="#C62828", hover_color="#A61C1C",
            text_color="#FFFFFF", font=("Segoe UI", 13, "bold"),
            command=lambda: (self.destroy(), self.on_confirm()),
        ).pack(side="right")
        ctk.CTkButton(
            btns, text="Hủy", width=84, height=34, corner_radius=6,
            fg_color="#FFFFFF", hover_color="#F7F7F8",
            border_width=1, border_color=THEME["border"],
            text_color=THEME["text_primary"], font=("Segoe UI", 13, "bold"),
            command=self.destroy,
        ).pack(side="right", padx=(0, 8))


class CoursesPage(ctk.CTkFrame):
    def __init__(self, master, user: dict | None = None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.user = user or {}
        self.selected_major = DEFAULT_MAJOR
        self.search_var = tk.StringVar(value="")
        self.page = 1
        self.all_rows: list[dict] = []
        self._toast_after = None
        self._edit_icon = make_pencil_icon(THEME["text_secondary"], 16)
        self._delete_icon = make_trash_icon(THEME["error"], 16)

        self._build_ui()
        self.reload()

    def _build_ui(self):
        # Toolbar
        toolbar = ctk.CTkFrame(
            self, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        toolbar.pack(fill="x", pady=(0, 12))

        left = ctk.CTkFrame(toolbar, fg_color="transparent")
        left.pack(side="left", padx=14, pady=10)

        self.search_entry = ctk.CTkEntry(
            left, width=230, height=36, corner_radius=6,
            placeholder_text="Tìm mã HP, tên học phần...",
            font=("Segoe UI", 13),
            fg_color="#F7F7F8", border_color=THEME["border"],
            text_color=THEME["text_primary"],
        )
        self.search_entry.pack(side="left", padx=(0, 12))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._on_filter_change())

        ctk.CTkLabel(
            left, text="Ngành:",
            font=("Segoe UI", 12, "bold"), text_color=THEME["text_secondary"],
        ).pack(side="left", padx=(0, 6))

        self.major_menu = ctk.CTkOptionMenu(
            left,
            values=["Tất cả ngành"] + MAJORS,
            width=210, height=32, corner_radius=6,
            fg_color=THEME["primary"], button_color=THEME["primary"],
            button_hover_color="#6D0000", text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            dropdown_fg_color=THEME["surface"],
            dropdown_text_color=THEME["text_primary"],
            dropdown_hover_color="#F7E8E8",
            command=self._on_major_change,
        )
        self.major_menu.set(self.selected_major)
        self.major_menu.pack(side="left")

        ctk.CTkButton(
            toolbar, text="+ Thêm môn học", width=136, height=36, corner_radius=6,
            fg_color=THEME["primary"], hover_color="#6D0000",
            text_color="#FFFFFF", font=("Segoe UI", 13, "bold"),
            command=lambda: self._open_form(None),
        ).pack(side="right", padx=14, pady=10)

        # Table card
        self.table_card = ctk.CTkFrame(
            self, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        self.table_card.pack(fill="both", expand=True)

        self.table_scroll = ctk.CTkScrollableFrame(self.table_card, fg_color="transparent")
        self.table_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        # Toast bar
        self.toast_label = ctk.CTkLabel(
            self, text="", height=34, corner_radius=8,
            font=("Segoe UI", 12, "bold"), anchor="w", padx=14,
        )

        # Pagination
        self.pager = ctk.CTkFrame(
            self, fg_color=THEME["surface"],
            border_width=1, border_color=THEME["border"], corner_radius=12,
        )
        self.pager.pack(fill="x", pady=(12, 0))

        self.total_label = ctk.CTkLabel(
            self.pager, text="Tổng cộng: 0 môn học",
            font=("Segoe UI", 12), text_color=THEME["text_secondary"],
        )
        self.total_label.pack(side="left", padx=16, pady=10)

        nav = ctk.CTkFrame(self.pager, fg_color="transparent")
        nav.pack(side="right", padx=14, pady=8)

        self.prev_btn = ctk.CTkButton(
            nav, text="‹ Trước", width=78, height=32, corner_radius=6,
            fg_color="#FFFFFF", hover_color="#F7E8E8",
            border_width=1, border_color=THEME["primary"],
            text_color=THEME["primary"], font=("Segoe UI", 12, "bold"),
            command=self._prev_page,
        )
        self.prev_btn.pack(side="left")

        self.page_label = ctk.CTkLabel(
            nav, text="Trang 1 / 1",
            font=("Consolas", 12, "bold"), text_color=THEME["text_primary"],
            width=104,
        )
        self.page_label.pack(side="left", padx=6)

        self.next_btn = ctk.CTkButton(
            nav, text="Sau ›", width=78, height=32, corner_radius=6,
            fg_color="#FFFFFF", hover_color="#F7E8E8",
            border_width=1, border_color=THEME["primary"],
            text_color=THEME["primary"], font=("Segoe UI", 12, "bold"),
            command=self._next_page,
        )
        self.next_btn.pack(side="left")

    def reload(self):
        try:
            self.all_rows = _fetch_all_courses()
        except Exception as exc:
            print("[LỖI COURSES]", exc)
            self.all_rows = []
            self._show_toast(f"Không tải được danh mục môn học: {exc}", is_error=True)
        self._render_table()

    def _filtered_rows(self) -> list[dict]:
        q = self.search_var.get().strip().lower()
        out = []
        for row in self.all_rows:
            if self.selected_major != "Tất cả ngành" and self.selected_major not in _get_majors(row):
                continue
            if q:
                hay = f"{row.get('subject_code', '')} {row.get('subject_name', '')}".lower()
                if q not in hay:
                    continue
            out.append(row)
        return out

    def _render_table(self):
        for w in self.table_scroll.winfo_children():
            w.destroy()

        filtered = self._filtered_rows()
        total = len(filtered)
        total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        self.page = min(max(1, self.page), total_pages)
        start = (self.page - 1) * PAGE_SIZE
        page_rows = filtered[start : start + PAGE_SIZE]

        self.total_label.configure(text=f"Tổng cộng: {total} môn học")
        self.page_label.configure(text=f"Trang {self.page} / {total_pages}")
        self.prev_btn.configure(state="normal" if self.page > 1 else "disabled")
        self.next_btn.configure(state="normal" if self.page < total_pages else "disabled")

        weights = [1, 2, 6, 2, 2, 2]
        for col_i, weight in enumerate(weights):
            self.table_scroll.grid_columnconfigure(col_i, weight=weight)

        # Header
        headers = [
            ("STT", "center"),
            ("MÃ HP", "w"),
            ("TÊN HỌC PHẦN", "w"),
            ("SỐ TÍN CHỈ", "e"),
            ("SỐ TIẾT", "e"),
            ("THAO TÁC", "e"),
        ]
        hdr_bg = "#F7F7F8"
        for col_i, (label, anchor) in enumerate(headers):
            cell = tk.Frame(self.table_scroll, bg=hdr_bg)
            cell.grid(row=0, column=col_i, sticky="ew")
            ctk.CTkLabel(
                cell, text=label,
                font=("Segoe UI", 10, "bold"),
                text_color=THEME["text_secondary"],
                anchor=anchor,
            ).pack(fill="x", padx=12, pady=10)

        tk.Frame(self.table_scroll, height=1, bg=THEME["border"]).grid(
            row=1, column=0, columnspan=6, sticky="ew"
        )

        if not page_rows:
            ctk.CTkLabel(
                self.table_scroll,
                text="Không tìm thấy học phần phù hợp.",
                font=("Segoe UI", 13), text_color=THEME["text_secondary"],
            ).grid(row=2, column=0, columnspan=6, pady=40)
            return

        grid_row = 2
        for idx, row in enumerate(page_rows):
            bg = "#FAFAFB" if idx % 2 == 1 else "#FFFFFF"
            vals = [
                (str(start + idx + 1), "center", ("Consolas", 12), THEME["text_secondary"]),
                (str(row.get("subject_code", "")), "w", ("Consolas", 12, "bold"), THEME["primary"]),
                (str(row.get("subject_name", "")), "w", ("Segoe UI", 13), THEME["text_primary"]),
                (str(row.get("credits", "")), "e", ("Consolas", 12), THEME["text_primary"]),
                (str(row.get("total_periods", "")), "e", ("Consolas", 12, "bold"), THEME["text_primary"]),
            ]
            for col_i, (txt, anchor, fnt, color) in enumerate(vals):
                cell = tk.Frame(self.table_scroll, bg=bg)
                cell.grid(row=grid_row, column=col_i, sticky="nsew")
                ctk.CTkLabel(
                    cell, text=txt, font=fnt, text_color=color, anchor=anchor,
                ).pack(fill="x", padx=12, pady=12)

            action_cell = tk.Frame(self.table_scroll, bg=bg)
            action_cell.grid(row=grid_row, column=5, sticky="nsew")
            btn_wrap = tk.Frame(action_cell, bg=bg)
            btn_wrap.pack(side="right", padx=12, pady=8)

            ctk.CTkButton(
                btn_wrap, text="", image=self._edit_icon,
                width=32, height=32, corner_radius=6,
                fg_color="transparent", hover_color=THEME["primary_light"],
                command=lambda r=row: self._open_form(r),
            ).pack(side="left", padx=(0, 4))
            ctk.CTkButton(
                btn_wrap, text="", image=self._delete_icon,
                width=32, height=32, corner_radius=6,
                fg_color="transparent", hover_color=THEME["error_bg"],
                command=lambda r=row: self._confirm_delete(r),
            ).pack(side="left")

            grid_row += 1
            if idx < len(page_rows) - 1:
                tk.Frame(self.table_scroll, height=1, bg=THEME["divider"]).grid(
                    row=grid_row, column=0, columnspan=6, sticky="ew"
                )
                grid_row += 1

    def _on_major_change(self, val: str):
        self.selected_major = val
        self.page = 1
        self._render_table()

    def _on_filter_change(self):
        self.page = 1
        self._render_table()

    def _prev_page(self):
        if self.page > 1:
            self.page -= 1
            self._render_table()

    def _next_page(self):
        self.page += 1
        self._render_table()

    def _open_form(self, row: dict | None):
        default_major = DEFAULT_MAJOR if self.selected_major == "Tất cả ngành" else self.selected_major
        existing_codes = [str(r.get("subject_code", "")) for r in self.all_rows]
        CourseFormDialog(self, row, default_major, existing_codes, self._save_course)

    def _save_course(self, payload: dict, is_new: bool):
        try:
            col = _get_subjects_col(_get_db())
            if is_new:
                col.insert_one(payload)
                self._show_toast("Đã thêm môn học thành công.")
            else:
                col.update_one(
                    {"subject_code": payload["subject_code"]},
                    {"$set": payload},
                )
                self._show_toast("Đã cập nhật môn học thành công.")
            self.reload()
        except Exception as exc:
            self._show_toast(f"Lỗi lưu môn học: {exc}", is_error=True)

    def _confirm_delete(self, row: dict):
        ConfirmDeleteDialog(self, row, lambda: self._delete_course(row["subject_code"]))

    def _delete_course(self, subject_code: str):
        try:
            ref_count = sum(1 for sc in repo.list_scores() if sc.get("subject_code") == subject_code)
            if ref_count > 0:
                self._show_toast(
                    f"Môn {subject_code} đang có {ref_count} bản ghi điểm, không thể xóa.",
                    is_error=True,
                )
                return
            col = _get_subjects_col(_get_db())
            col.delete_one({"subject_code": subject_code})
            self._show_toast("Đã xóa môn học.")
            self.reload()
        except Exception as exc:
            self._show_toast(f"Lỗi xóa môn học: {exc}", is_error=True)

    def _show_toast(self, text: str, is_error: bool = False):
        if self._toast_after:
            self.after_cancel(self._toast_after)
        self.toast_label.configure(
            text=text,
            fg_color="#FEF2F2" if is_error else "#F0FDF4",
            text_color="#C62828" if is_error else "#166534",
        )
        self.toast_label.pack(fill="x", pady=(10, 0), before=self.pager)
        self._toast_after = self.after(3200, self.toast_label.pack_forget)