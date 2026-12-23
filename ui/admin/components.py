from tkinter import messagebox, ttk
from PIL import Image, ImageDraw
import customtkinter as ctk
from pymongo.errors import PyMongoError

from config.theme import COLORS

# Bảng màu đầy đủ lấy theo Design System Remix (có fallback an toàn)
THEME = {
    "primary": COLORS.get("primary", "#8B0000"),
    "primary_hover": COLORS.get("primary_hover", "#6D0000"),
    "primary_light": COLORS.get("primary_light", "#F7E8E8"),
    "background": COLORS.get("background", "#F7F7F8"),
    "surface": COLORS.get("surface", "#FFFFFF"),
    "row_alt": "#FAFAFB",
    "text_primary": COLORS.get("text_primary", "#1C1C1E"),
    "text_secondary": COLORS.get("text_secondary", "#666666"),
    "border": COLORS.get("border", "#E5E5E7"),
    "divider": "#F0F0F2",
    "success": COLORS.get("success", "#166534"),
    "success_bg": "#F0FDF4",
    "error": COLORS.get("error", "#C62828"),
    "error_bg": "#FEF2F2",
}

_PACK_KEYS = {
    "after", "anchor", "before", "expand", "fill",
    "in_", "ipadx", "ipady", "padx", "pady", "side",
}


def calc_pages(total: int, page_size: int) -> int:
    return max(1, (total + page_size - 1) // page_size)


def make_button(
    parent,
    text,
    command,
    width=100,
    height=34,
    outline=False,
    ghost=False,
    danger=False,
    font=("Segoe UI", 12, "bold"),
    **kwargs,
):
    if danger:
        style = dict(
            fg_color=THEME["surface"],
            border_width=1,
            border_color=THEME["error"],
            text_color=THEME["error"],
            hover_color=THEME["error_bg"],
        )
    elif ghost:
        style = dict(
            fg_color="transparent",
            border_width=0,
            text_color=THEME["primary"],
            hover_color=THEME["primary_light"],
        )
    elif outline:
        style = dict(
            fg_color=THEME["surface"],
            border_width=1,
            border_color=THEME["primary"],
            text_color=THEME["primary"],
            hover_color=THEME["primary_light"],
        )
    else:
        style = dict(
            fg_color=THEME["primary"],
            hover_color=THEME["primary_hover"],
            text_color="#FFFFFF",
        )

    pack_kw = {k: v for k, v in kwargs.items() if k in _PACK_KEYS}
    widget_kw = {k: v for k, v in kwargs.items() if k not in _PACK_KEYS}

    button = ctk.CTkButton(
        parent,
        text=text,
        width=width,
        height=height,
        corner_radius=6,
        font=font,
        command=command,
        **style,
        **widget_kw,
    )
    if pack_kw:
        button.pack(**pack_kw)
    return button


def make_page_header(parent, title: str):
    wrap = ctk.CTkFrame(parent, fg_color="transparent")
    ctk.CTkLabel(
        wrap,
        text=title,
        font=("Segoe UI", 18, "bold"),
        text_color=THEME["text_primary"],
    ).pack(anchor="w")
    ctk.CTkFrame(
        wrap, width=44, height=3, fg_color=THEME["primary"], corner_radius=2
    ).pack(anchor="w", pady=(5, 0))
    return wrap


def make_kpi_card(parent, label: str, value: str, value_color: str = None, on_click=None):
    card = ctk.CTkFrame(
        parent,
        fg_color=THEME["surface"],
        border_width=1,
        border_color=THEME["border"],
        corner_radius=12,
    )
    ctk.CTkLabel(
        card,
        text=label.upper(),
        font=("Segoe UI", 11, "bold"),
        text_color=THEME["text_secondary"],
    ).pack(anchor="w", padx=18, pady=(16, 6))

    ctk.CTkLabel(
        card,
        text=str(value),
        font=("Consolas", 24, "bold"),
        text_color=value_color or THEME["text_primary"],
    ).pack(anchor="w", padx=18, pady=(0, 12 if on_click else 16))

    if on_click:
        make_button(
            card,
            "Mở quản lý →",
            on_click,
            width=110,
            height=28,
            ghost=True,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
            padx=12,
            pady=(0, 12),
        )
    return card


def make_badge(parent, text: str, fg_color=None, text_color=None):
    badge = ctk.CTkFrame(
        parent,
        fg_color=fg_color or THEME["primary_light"],
        corner_radius=6,
    )
    ctk.CTkLabel(
        badge,
        text=text,
        font=("Segoe UI", 11, "bold"),
        text_color=text_color or THEME["primary"],
    ).pack(padx=10, pady=3)
    return badge


class PaginationBar(ctk.CTkFrame):
    """Thanh phân trang gọn kiểu card chân bảng giống Remix."""

    def __init__(self, master, on_change):
        super().__init__(
            master,
            fg_color=THEME["surface"],
            border_width=1,
            border_color=THEME["border"],
            corner_radius=10,
        )
        self.on_change = on_change
        self.page = 1
        self.total_pages = 1

        self.info_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 12),
            text_color=THEME["text_secondary"],
        )
        self.info_label.pack(side="left", padx=16, pady=9)

        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.pack(side="right", padx=12, pady=7)

        self.prev_btn = make_button(
            nav, "‹ Trước", lambda: self._go(-1),
            width=82, height=30, outline=True, font=("Segoe UI", 12, "bold"),
        )
        self.prev_btn.pack(side="left", padx=(0, 8))

        self.page_label = ctk.CTkLabel(
            nav,
            text="Trang 1 / 1",
            width=96,
            font=("Consolas", 12, "bold"),
            text_color=THEME["text_primary"],
        )
        self.page_label.pack(side="left")

        self.next_btn = make_button(
            nav, "Sau ›", lambda: self._go(1),
            width=82, height=30, outline=True, font=("Segoe UI", 12, "bold"),
        )
        self.next_btn.pack(side="left", padx=(8, 0))

    def _go(self, delta: int):
        target = self.page + delta
        if 1 <= target <= self.total_pages:
            self.on_change(target)

    def update(self, page: int, total_pages: int, total_items: int, unit: str = "bản ghi"):
        self.page = page
        self.total_pages = total_pages
        self.info_label.configure(text=f"Tổng cộng: {total_items} {unit}")
        self.page_label.configure(text=f"Trang {page} / {total_pages}")
        self.prev_btn.configure(state="normal" if page > 1 else "disabled")
        self.next_btn.configure(state="normal" if page < total_pages else "disabled")


class FormDialog(ctk.CTkToplevel):
    """Modal thêm/sửa đồng bộ kiểu modal Remix."""

    def __init__(self, master, title, fields, values, on_save):
        super().__init__(master, fg_color=THEME["surface"])
        self.title(title)
        self.geometry(f"460x{min(640, 165 + 68 * len(fields))}")
        self.transient(master.winfo_toplevel())
        self.on_save = on_save
        self.fields = fields
        self.widgets = {}
        values = values or {}

        # Header modal
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(20, 10))
        ctk.CTkLabel(
            head, text=title,
            font=("Segoe UI", 16, "bold"), text_color=THEME["text_primary"],
        ).pack(anchor="w")
        ctk.CTkFrame(
            head, width=36, height=3, fg_color=THEME["primary"], corner_radius=2
        ).pack(anchor="w", pady=(5, 0))

        # Đường kẻ + nút đáy
        ctk.CTkFrame(self, height=1, fg_color=THEME["divider"]).pack(
            side="bottom", fill="x", padx=24, pady=(0, 62)
        )
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.place(relx=0, rely=1.0, relwidth=1.0, anchor="sw", y=-14)
        make_button(buttons, "Lưu", self.submit, width=110, height=34, side="right", padx=(0, 24))
        make_button(
            buttons, "Hủy", self.destroy,
            width=84, height=34, outline=True, side="right", padx=(0, 10),
        )

        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=14, pady=(0, 6))

        def render_field(parent, field, pad_x=10):
            key = field["key"]
            if field.get("check"):
                widget = ctk.CTkCheckBox(
                    parent,
                    text=field["label"],
                    font=("Segoe UI", 12),
                    text_color=THEME["text_primary"],
                    fg_color=THEME["primary"],
                    hover_color=THEME["primary_hover"],
                )
                if values.get(key, True):
                    widget.select()
                widget.pack(anchor="w", padx=pad_x, pady=10)
            else:
                ctk.CTkLabel(
                    parent,
                    text=field["label"],
                    font=("Segoe UI", 12, "bold"),
                    text_color=THEME["text_primary"],
                ).pack(anchor="w", padx=pad_x, pady=(2, 0))

                raw = values.get(key, "")
                value = "" if raw is None else str(raw)

                if "options" in field:
                    widget = ttk.Combobox(
                        parent, values=field["options"], state="readonly", font=("Segoe UI", 10)
                    )
                    shown = next((o for o in field["options"] if o.split(" - ")[0] == value), value)
                    widget.set(shown)
                    if field.get("locked"):
                        widget.configure(state="disabled")
                    widget.pack(fill="x", padx=pad_x, pady=(4, 10), ipady=5)

                elif "option_menu" in field:
                    options = field["option_menu"]
                    widget = ctk.CTkOptionMenu(
                        parent,
                        values=options,
                        height=36,
                        corner_radius=6,
                        fg_color=THEME["primary"],
                        button_color=THEME["primary"],
                        button_hover_color=THEME["primary_hover"],
                        text_color="#FFFFFF",
                        dropdown_fg_color=THEME["surface"],
                        dropdown_text_color=THEME["text_primary"],
                    )
                    selected = value if value in options else field.get("default", options[0])
                    widget.set(selected)
                    if field.get("locked"):
                        widget.configure(state="disabled")
                    widget.pack(fill="x", padx=pad_x, pady=(4, 10))

                elif "multi_check" in field:
                    raw_list = raw if isinstance(raw, list) else ([str(raw).strip()] if raw else [])
                    if not raw_list and field.get("default"):
                        raw_list = list(field["default"])
                    box = ctk.CTkFrame(
                        parent,
                        fg_color=THEME["background"],
                        border_width=1,
                        border_color=THEME["border"],
                        corner_radius=6,
                    )
                    box.pack(fill="x", padx=pad_x, pady=(4, 10))
                    box.grid_columnconfigure((0, 1), weight=1, uniform="mc")
                    widget = {}
                    for idx, opt in enumerate(field["multi_check"]):
                        cb = ctk.CTkCheckBox(
                            box,
                            text=opt,
                            font=("Segoe UI", 12),
                            text_color=THEME["text_primary"],
                            fg_color=THEME["primary"],
                            hover_color=THEME["primary_hover"],
                        )
                        if opt in raw_list:
                            cb.select()
                        cb.grid(row=idx // 2, column=idx % 2, sticky="w", padx=12, pady=5)
                        widget[opt] = cb

                else:
                    widget = ctk.CTkEntry(
                        parent,
                        height=36,
                        corner_radius=6,
                        fg_color=THEME["background"],
                        border_color=THEME["border"],
                        text_color=THEME["text_primary"],
                        show="*" if field.get("secret") else "",
                    )
                    widget.insert(0, value)
                    if field.get("locked"):
                        widget.configure(
                            state="disabled",
                            text_color=THEME["text_secondary"],
                            fg_color="#F0F0F2",
                        )
                    widget.pack(fill="x", padx=pad_x, pady=(4, 10))

            self.widgets[key] = widget

        i = 0
        while i < len(fields):
            f1 = fields[i]
            f2 = fields[i + 1] if (f1.get("half") and i + 1 < len(fields) and fields[i + 1].get("half")) else None
            if f2:
                pair = ctk.CTkFrame(body, fg_color="transparent")
                pair.pack(fill="x", padx=10)
                pair.grid_columnconfigure((0, 1), weight=1, uniform="half")
                for col_idx, field in enumerate((f1, f2)):
                    cell = ctk.CTkFrame(pair, fg_color="transparent")
                    cell.grid(row=0, column=col_idx, sticky="ew", padx=(0, 6) if col_idx == 0 else (6, 0))
                    render_field(cell, field, pad_x=0)
                i += 2
            else:
                render_field(body, f1, pad_x=10)
                i += 1

        self.after(150, self._focus_dialog)

    def _focus_dialog(self):
        if self.winfo_exists():
            self.grab_set()
            self.focus_force()

    def submit(self):
        data = {}
        for field in self.fields:
            widget = self.widgets[field["key"]]
            if field.get("check"):
                data[field["key"]] = bool(widget.get())

            elif "multi_check" in field:
                data[field["key"]] = [opt for opt, cb in widget.items() if cb.get()]

            else:
                value = widget.get().strip()
                data[field["key"]] = value.split(" - ")[0] if "options" in field else value

        try:
            self.on_save(data)
        except ValueError as error:
            messagebox.showwarning("Thông báo", str(error), parent=self)
            return
        except PyMongoError as error:
            messagebox.showerror("Lỗi cơ sở dữ liệu", str(error), parent=self)
            return
        self.destroy()

def make_pencil_icon(color: str = "#666666", size: int = 16) -> ctk.CTkImage:
    s = 64
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = 5
    d.polygon([(14, 50), (18, 36), (44, 10), (54, 20), (28, 46)], outline=color, width=w)
    d.line([(39, 15), (49, 25)], fill=color, width=w)
    d.line([(18, 36), (28, 46)], fill=color, width=w)
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


def make_trash_icon(color: str = "#C62828", size: int = 16) -> ctk.CTkImage:
    s = 64
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = 5
    d.line([(12, 18), (52, 18)], fill=color, width=w)
    d.rounded_rectangle([(24, 9), (40, 18)], radius=3, outline=color, width=w)
    d.rounded_rectangle([(17, 18), (47, 54)], radius=5, outline=color, width=w)
    d.line([(27, 27), (27, 45)], fill=color, width=w)
    d.line([(37, 27), (37, 45)], fill=color, width=w)
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))