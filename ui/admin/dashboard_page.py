import customtkinter as ctk
from pymongo.errors import PyMongoError

from repositories.admin_repo import count_all
from .components import THEME, make_button, make_kpi_card


class DashboardPage(ctk.CTkFrame):
    """Trang Tổng quan theo dải KPI 4 cột của Admin Remix."""

    CARDS = [
        ("Tổng số sinh viên", "students", "students", "text_primary"),
        ("Tổng số môn học", "courses", "courses", "primary"),
        ("Bản ghi điểm thi", "scores", "scores", "text_primary"),
        ("Tài khoản hệ thống", "users", "accounts", "success"),
    ]

    QUICK_ACTIONS = [
        ("Quản lý sinh viên", "Xem danh sách lớp học và hồ sơ chi tiết từng sinh viên.", "students"),
        ("Danh mục môn học", "Thêm, sửa, xóa môn học, số tiết, tín chỉ và khối kiến thức.", "courses"),
        ("Quản lý điểm", "Cập nhật điểm giữa kỳ, cuối kỳ và tổng kết học phần.", "scores"),
        ("Quản lý tài khoản", "Cấp mới, đổi vai trò hoặc đặt lại mật khẩu người dùng.", "accounts"),
    ]

    def __init__(self, master, on_navigate):
        super().__init__(master, fg_color="transparent")
        self.on_navigate = on_navigate
        self.render()

    def render(self):
        try:
            counts = count_all()
        except PyMongoError:
            counts = {}

        # Hàng 4 KPI card giống hệt AdminSubjectConfigView.tsx
        kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        kpi_row.pack(fill="x", pady=(0, 18))
        for col in range(4):
            kpi_row.grid_columnconfigure(col, weight=1, uniform="kpi")

        for col, (label, count_key, page, color_key) in enumerate(self.CARDS):
            card = make_kpi_card(
                kpi_row,
                label=label,
                value=str(counts.get(count_key, "-")),
                value_color=THEME[color_key],
                on_click=lambda p=page: self.on_navigate(p),
            )
            pad_left = 0 if col == 0 else 8
            pad_right = 0 if col == 3 else 8
            card.grid(row=0, column=col, sticky="ew", padx=(pad_left, pad_right))

        # Card lối tắt chức năng
        panel = ctk.CTkFrame(
            self,
            fg_color=THEME["surface"],
            border_width=1,
            border_color=THEME["border"],
            corner_radius=12,
        )
        panel.pack(fill="x")

        ctk.CTkLabel(
            panel,
            text="CHỨC NĂNG QUẢN TRỊ",
            font=("Segoe UI", 12, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w", padx=20, pady=(16, 10))
        ctk.CTkFrame(panel, height=1, fg_color=THEME["divider"]).pack(fill="x", padx=20)

        for idx, (title, desc, page) in enumerate(self.QUICK_ACTIONS):
            row = ctk.CTkFrame(panel, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=12)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                info, text=title,
                font=("Segoe UI", 13, "bold"), text_color=THEME["text_primary"],
            ).pack(anchor="w")
            ctk.CTkLabel(
                info, text=desc,
                font=("Segoe UI", 12), text_color=THEME["text_secondary"],
            ).pack(anchor="w", pady=(2, 0))

            make_button(
                row, "Mở quản lý", lambda p=page: self.on_navigate(p),
                width=112, height=32, outline=True, side="right",
            )
            if idx < len(self.QUICK_ACTIONS) - 1:
                ctk.CTkFrame(panel, height=1, fg_color=THEME["divider"]).pack(fill="x", padx=20)