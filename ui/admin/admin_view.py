import customtkinter as ctk

from .accounts_page import AccountsPage
from .components import THEME, make_page_header
from .courses_page import CoursesPage
from .dashboard_page import DashboardPage
from .scores_page import ScoresPage
from .students_page import StudentsPage

PAGES = {
    "students": StudentsPage,
    "courses": CoursesPage,
    "scores": ScoresPage,
    "accounts": AccountsPage,
}


class AdminView(ctk.CTkFrame):
    MENU_ITEMS = [
        ("Tổng quan", "dashboard", "TỔNG QUAN HỆ THỐNG · QUẢN TRỊ VIÊN"),
        ("Quản lý sinh viên", "students", "QUẢN LÝ SINH VIÊN"),
        ("Danh mục môn học", "courses", "CẤU HÌNH MÔN HỌC · QUẢN TRỊ VIÊN"),
        ("Quản lý điểm", "scores", "QUẢN LÝ ĐIỂM THI"),
        ("Quản lý tài khoản", "accounts", "QUẢN LÝ TÀI KHOẢN"),
    ]
    PAGE_TITLES = {key: heading for _, key, heading in MENU_ITEMS}

    def __init__(self, master, user, on_logout):
        super().__init__(master, fg_color=THEME["background"])
        self.user = user
        self.on_logout = on_logout
        self._create_layout()
        self.show_page("dashboard")

    def _create_layout(self):
        self.sidebar = ctk.CTkFrame(
            self,
            width=240,
            fg_color=THEME["surface"],
            corner_radius=0,
            border_width=1,
            border_color=THEME["border"],
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(20, 18))
        ctk.CTkLabel(
            brand, text="Thăng Long",
            text_color=THEME["primary"], font=("Segoe UI", 19, "bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand, text="HỆ THỐNG QUẢN TRỊ",
            text_color=THEME["text_secondary"], font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", pady=(1, 0))

        # Menu điều hướng
        nav = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav.pack(fill="both", expand=True, padx=12)

        self.menu_buttons = {}
        for label, key, _ in self.MENU_ITEMS:
            btn = ctk.CTkButton(
                nav,
                text=label,
                anchor="w",
                height=38,
                corner_radius=6,
                fg_color="transparent",
                hover_color=THEME["background"],
                text_color=THEME["text_primary"],
                font=("Segoe UI", 13),
                command=lambda p=key: self.show_page(p),
            )
            btn.pack(fill="x", pady=2)
            self.menu_buttons[key] = btn

        # Footer Đăng xuất có đường kẻ trên giống Remix
        footer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        footer.pack(side="bottom", fill="x")
        ctk.CTkFrame(footer, height=1, fg_color=THEME["border"]).pack(fill="x")
        ctk.CTkButton(
            footer,
            text="Đăng xuất",
            anchor="w",
            height=38,
            corner_radius=6,
            fg_color="transparent",
            hover_color=THEME["primary_light"],
            text_color=THEME["text_secondary"],
            font=("Segoe UI", 13),
            command=self.on_logout,
        ).pack(fill="x", padx=12, pady=12)

        # Cột phải: Header đỏ #8B0000 + Content
        right_col = ctk.CTkFrame(self, fg_color=THEME["background"], corner_radius=0)
        right_col.pack(side="left", fill="both", expand=True)

        header = ctk.CTkFrame(
            right_col, height=56, fg_color=THEME["primary"], corner_radius=0
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="TRƯỜNG ĐẠI HỌC THĂNG LONG",
            text_color="#FFFFFF",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=24)

        user_box = ctk.CTkFrame(header, fg_color="transparent")
        user_box.pack(side="right", padx=24)
        ctk.CTkLabel(
            user_box,
            text=self.user.get("full_name", "Quản trị viên"),
            text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="e")
        ctk.CTkLabel(
            user_box,
            text="Quản trị viên",
            text_color="#F5D5D5",
            font=("Segoe UI", 10),
        ).pack(anchor="e")

        self.content_area = ctk.CTkFrame(
            right_col, fg_color=THEME["background"], corner_radius=0
        )
        self.content_area.pack(fill="both", expand=True)

    def show_page(self, page: str):
        for widget in self.content_area.winfo_children():
            widget.destroy()

        for key, btn in self.menu_buttons.items():
            active = key == page
            btn.configure(
                fg_color=THEME["primary_light"] if active else "transparent",
                hover_color=THEME["primary_light"] if active else THEME["background"],
                text_color=THEME["primary"] if active else THEME["text_primary"],
                font=("Segoe UI", 13, "bold" if active else "normal"),
            )

        make_page_header(
            self.content_area, self.PAGE_TITLES.get(page, "TRANG QUẢN TRỊ")
        ).pack(fill="x", padx=28, pady=(22, 16))

        if page == "dashboard":
            DashboardPage(self.content_area, self.show_page).pack(
                fill="both", expand=True, padx=28, pady=(0, 22)
            )
        elif page in PAGES:
            PAGES[page](self.content_area, self.user).pack(
                fill="both", expand=True, padx=28, pady=(0, 22)
            )