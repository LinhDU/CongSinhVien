import customtkinter as ctk
from config.database import init_temp_db
from config.theme import COLORS
from ui.login_view import LoginView
from ui.profile_view import ProfileView


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Trường Đại học Thăng Long - Quản lý & Nhập điểm")
        self.geometry("1260x760")
        self.current_view = None
        self.content_area = None
        self.show_login()

    def show_login(self):
        if self.current_view:
            self.current_view.destroy()
        self.current_view = LoginView(self, on_success=self.show_dashboard)
        self.current_view.pack(fill="both", expand=True)

    def show_dashboard(self, user: dict):
        if self.current_view:
            self.current_view.destroy()

        wrapper = ctk.CTkFrame(self, fg_color=COLORS["background"])
        wrapper.pack(fill="both", expand=True)
        self.current_view = wrapper

        # Sidebar trái nền trắng
        sidebar = ctk.CTkFrame(
            wrapper,
            width=240,
            fg_color=COLORS["surface"],
            corner_radius=0,
            border_width=1,
            border_color=COLORS["border"],
        )
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        ctk.CTkLabel(
            sidebar,
            text="Thăng Long",
            text_color=COLORS["primary"],
            font=("Segoe UI", 19, "bold"),
        ).pack(anchor="w", padx=20, pady=(20, 2))

        ctk.CTkLabel(
            sidebar,
            text="CỔNG DỊCH VỤ SINH VIÊN",
            text_color=COLORS["text_secondary"],
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", padx=20, pady=(0, 20))

        # Nút menu Hồ sơ sinh viên (đang active)
        ctk.CTkButton(
            sidebar,
            text="Hồ sơ sinh viên",
            anchor="w",
            height=38,
            fg_color=COLORS["primary_light"],
            hover_color=COLORS["primary_light"],
            text_color=COLORS["primary"],
            font=("Segoe UI", 13, "bold"),
            command=lambda: self.load_profile(user),
        ).pack(fill="x", padx=12, pady=4)

        ctk.CTkButton(
            sidebar,
            text="Đăng xuất",
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["primary"],
            text_color=COLORS["primary"],
            hover_color=COLORS["primary_light"],
            command=self.show_login,
        ).pack(side="bottom", fill="x", padx=16, pady=16)

        # Cột phải: Header đỏ #8B0000 + Content
        right_col = ctk.CTkFrame(wrapper, fg_color=COLORS["background"], corner_radius=0)
        right_col.pack(side="left", fill="both", expand=True)

        header = ctk.CTkFrame(right_col, height=54, fg_color=COLORS["primary"], corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(
            header,
            text="TRƯỜNG ĐẠI HỌC THĂNG LONG",
            text_color="#FFFFFF",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=20, pady=14)

        ctk.CTkLabel(
            header,
            text=f"{user['full_name']} ({user['username']})",
            text_color="#FFFFFF",
            font=("Segoe UI", 12),
        ).pack(side="right", padx=20)

        self.content_area = ctk.CTkFrame(right_col, fg_color=COLORS["background"], corner_radius=0)
        self.content_area.pack(fill="both", expand=True)

        self.load_profile(user)

    def load_profile(self, user: dict):
        for w in self.content_area.winfo_children():
            w.destroy()
        # Nếu đăng nhập vai trò Giảng viên/Admin, hiển thị thử hồ sơ mẫu A47183 hoặc theo mã user
        target_code = user["username"] if user["role"] == "student" else "A47183"
        ProfileView(self.content_area, student_code=target_code).pack(fill="both", expand=True)


if __name__ == "__main__":
    init_temp_db()
    ctk.set_appearance_mode("Light")
    App().mainloop()