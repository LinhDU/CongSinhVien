from tkinter import messagebox

import customtkinter as ctk
from pymongo.errors import PyMongoError

from .components import FormDialog, PaginationBar, THEME, calc_pages, make_button


class CrudPage(ctk.CTkFrame):

    columns = []      # list[dict] hoặc tuple (key, tiêu đề, độ rộng)
    item_name = ""
    page_size = 12

    def __init__(self, master, user):
        super().__init__(master, fg_color="transparent")
        self.user = user
        self.rows = []
        self._filtered = []
        self.page = 1
        self.dialog = None
        self._toast_job = None

        # Thanh công cụ: ô tìm kiếm bên trái + nút + Thêm mới bên phải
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
            width=340,
            height=36,
            corner_radius=6,
            fg_color=THEME["background"],
            border_color=THEME["border"],
            text_color=THEME["text_primary"],
            placeholder_text=f"Tìm kiếm {self.item_name}...",
        )
        self.search_entry.pack(side="left", padx=14, pady=12)
        self.search_entry.bind("<KeyRelease>", self._on_search)
        self.toolbar = toolbar
        self.build_filters(self.toolbar)

        make_button(
            toolbar,
            f"+ Thêm {self.item_name}",
            lambda: self.open_form(None),
            width=148,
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

        # Thanh phân trang ghim đáy
        self.pager = PaginationBar(self, self._set_page)
        self.pager.pack(side="bottom", fill="x", pady=(10, 0))

        # Card bảng dữ liệu trắng viền mảnh
        self.table_card = ctk.CTkFrame(
            self,
            fg_color=THEME["surface"],
            border_width=1,
            border_color=THEME["border"],
            corner_radius=12,
        )
        self.table_card.pack(fill="both", expand=True)

        self._col_specs = self._normalize_columns()
        self._build_header()

        self.body = ctk.CTkScrollableFrame(
            self.table_card,
            fg_color=THEME["surface"],
            corner_radius=0,
            scrollbar_button_color="#D4D4D8",
            scrollbar_button_hover_color="#A1A1AA",
        )
        self.body.pack(fill="both", expand=True, padx=2, pady=(0, 6))

        self.reload()

    def _normalize_columns(self):
        specs = []
        for col in self.columns:
            if isinstance(col, dict):
                specs.append(col)
            else:
                key, label, width = col
                specs.append({
                    "key": key,
                    "label": label.upper(),
                    "weight": max(1, round(width / 20)),
                    "align": "w",
                    "role": "normal",
                    "wrap": 0,
                })
        return specs

    def _build_header(self):
        header = ctk.CTkFrame(
            self.table_card, fg_color=THEME["background"], corner_radius=0
        )
        header.pack(fill="x", padx=2, pady=(2, 0))

        # Chia tỷ lệ cột cố định bằng uniform để header và row thẳng hàng tuyệt đối
        for idx, spec in enumerate(self._col_specs):
            header.grid_columnconfigure(idx, weight=spec.get("weight", 2), uniform="crud_col")
            align = spec.get("align", "w")
            justify = "right" if align == "e" else ("center" if align == "center" else "left")
            ctk.CTkLabel(
                header,
                text=spec["label"],
                font=("Segoe UI", 10, "bold"),
                text_color=THEME["text_secondary"],
                anchor=align,
                justify=justify,
            ).grid(row=0, column=idx, padx=12, pady=12, sticky="ew")

        # Cột THAO TÁC cuối cùng
        action_col = len(self._col_specs)
        header.grid_columnconfigure(action_col, weight=2, uniform="crud_col")
        ctk.CTkLabel(
            header,
            text="THAO TÁC",
            font=("Segoe UI", 10, "bold"),
            text_color=THEME["text_secondary"],
            anchor="e",
        ).grid(row=0, column=action_col, padx=14, pady=12, sticky="ew")

        ctk.CTkFrame(self.table_card, height=1, fg_color=THEME["border"]).pack(fill="x")

    def _cell_style(self, role: str):
        if role == "code":
            return ("Consolas", 12, "bold"), THEME["primary"]
        if role == "title":
            return ("Segoe UI", 12, "bold"), THEME["text_primary"]
        if role == "metric":
            return ("Consolas", 12, "bold"), THEME["text_primary"]
        if role == "mono_muted":
            return ("Consolas", 11), THEME["text_secondary"]
        if role == "muted":
            return ("Segoe UI", 11), THEME["text_secondary"]
        return ("Segoe UI", 12), THEME["text_primary"]

    def _bind_row_hover(self, row_frame, widgets):
        def on_enter(_e):
            row_frame.configure(fg_color=THEME["background"])

        def on_leave(_e):
            row_frame.configure(fg_color=THEME["surface"])

        for w in [row_frame, *widgets]:
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

    def render(self):
        for w in self.body.winfo_children():
            w.destroy()

        keyword = self.search_entry.get().strip().lower()
        keys = [s["key"] for s in self._col_specs]
        self._filtered = [
            row for row in self.rows
            if self.matches_filter(row)
            and (not keyword or keyword in " ".join(str(row.get(k, "")) for k in keys).lower())
        ]

        total = len(self._filtered)
        total_pages = calc_pages(total, self.page_size)
        self.page = min(max(1, self.page), total_pages)
        start = (self.page - 1) * self.page_size
        page_rows = self._filtered[start : start + self.page_size]

        self.pager.update(self.page, total_pages, total, unit=self.item_name or "bản ghi")

        if not page_rows:
            ctk.CTkLabel(
                self.body,
                text=f"Không tìm thấy {self.item_name} phù hợp.",
                font=("Segoe UI", 13),
                text_color=THEME["text_secondary"],
            ).pack(pady=42)
            return

        action_col = len(self._col_specs)
        for row_data in page_rows:
            row_frame = ctk.CTkFrame(self.body, fg_color=THEME["surface"], corner_radius=0)
            row_frame.pack(fill="x")

            hover_targets = []
            for idx, spec in enumerate(self._col_specs):
                row_frame.grid_columnconfigure(idx, weight=spec.get("weight", 2), uniform="crud_col")
                raw_val = row_data.get(spec["key"], "")
                formatter = spec.get("format")
                text = formatter(raw_val, row_data) if formatter else (
                    str(raw_val) if raw_val not in (None, "") else "-"
                )
                font, color = self._cell_style(spec.get("role", "normal"))
                align = spec.get("align", "w")
                justify = "right" if align == "e" else ("center" if align == "center" else "left")

                link_method = spec.get("link")
                if link_method:
                    handler = getattr(self, link_method)
                    label = ctk.CTkButton(
                        row_frame,
                        text=text,
                        width=0,
                        height=26,
                        corner_radius=4,
                        fg_color="transparent",
                        hover_color=THEME["primary_light"],
                        text_color=color,
                        font=font + ("underline",) if isinstance(font, tuple) else font,
                        anchor=align,
                        cursor="hand2",
                        command=lambda fn=handler, r=row_data: fn(r),
                    )
                else:
                    label = ctk.CTkLabel(
                        row_frame,
                        text=text,
                        font=font,
                        text_color=color,
                        anchor=align,
                        justify=justify,
                        wraplength=spec.get("wrap", 0),
                    )
                label.grid(row=0, column=idx, padx=12, pady=13, sticky="ew")
                hover_targets.append(label)

            # Cột icon Sửa (✎) & Xóa (🗑) giống hệt ảnh mẫu
            row_frame.grid_columnconfigure(action_col, weight=2, uniform="crud_col")
            action_cell = ctk.CTkFrame(row_frame, fg_color="transparent")
            action_cell.grid(row=0, column=action_col, padx=10, pady=8, sticky="e")

            del_btn = ctk.CTkButton(
                action_cell,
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
                action_cell,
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
            edit_btn.pack(side="right")

            hover_targets.append(action_cell)
            self._bind_row_hover(row_frame, hover_targets)

            # Đường kẻ ngang mảnh giữa các dòng
            ctk.CTkFrame(self.body, height=1, fg_color=THEME["divider"]).pack(fill="x")

    def show_toast(self, message: str):
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self.toast_label.configure(text=f"✓  {message}")
        self.toast_frame.pack(fill="x", pady=(0, 10), before=self.pager)
        self._toast_job = self.after(3000, self._hide_toast)

    def _hide_toast(self):
        if self.toast_frame.winfo_exists():
            self.toast_frame.pack_forget()
        self._toast_job = None

    def _on_search(self, _event=None):
        self.page = 1
        self.render()

    def _set_page(self, page: int):
        self.page = page
        self.render()

    def reload(self):
        try:
            self.rows = self.fetch()
        except PyMongoError as error:
            self.rows = []
            messagebox.showerror("Lỗi cơ sở dữ liệu", str(error))
        self.render()

    def open_form(self, row):
        try:
            fields = self.form_fields(row)
        except PyMongoError as error:
            messagebox.showerror("Lỗi cơ sở dữ liệu", str(error))
            return

        is_new = row is None

        def on_save(data):
            self.save(data, is_new=is_new)
            self.reload()
            self.show_toast(
                f"Đã {'thêm' if is_new else 'cập nhật'} {self.item_name} thành công."
            )

        title = f"{'Thêm' if is_new else 'Cập nhật'} {self.item_name}"
        self.dialog = FormDialog(self, title, fields, row or {}, on_save)

    def delete_row(self, row):
        if not messagebox.askyesno("Xác nhận xóa", self.delete_message(row)):
            return
        try:
            self.delete(row)
        except ValueError as error:
            messagebox.showwarning("Thông báo", str(error))
            return
        except PyMongoError as error:
            messagebox.showerror("Lỗi cơ sở dữ liệu", str(error))
            return
        self.reload()
        self.show_toast(f"Đã xóa {self.item_name}.")

    # Lớp con cài đặt
    def fetch(self): raise NotImplementedError
    def build_filters(self, toolbar): pass
    def matches_filter(self, row): return True
    def form_fields(self, row): raise NotImplementedError
    def save(self, data, is_new): raise NotImplementedError
    def delete(self, row): raise NotImplementedError
    def delete_message(self, row): raise NotImplementedError