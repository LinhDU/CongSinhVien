import customtkinter as ctk
from config.database import init_temp_db
from config.theme import COLORS
from ui.login_view import LoginView
from ui.profile_view import ProfileView
from ui.transcript_view import TranscriptView
from ui.teacher_entry_view import TeacherEntryView
from ui.admin.admin_view import AdminView
from ui.profile_teacher import TeacherProfileView

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Trường Đại học Thăng Long - Quản lý & Nhập điểm")
        self.geometry("1260x760")
        self.after(0, lambda: self.state("zoomed"))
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

        role = str(user.get("role", "student")).strip().lower()

        if role == "admin":
            self.current_view = AdminView(
                self,
                user=user,
                on_logout=self.show_login,
            )
            self.current_view.pack(fill="both", expand=True)
            return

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

        portal_subtitle = {
            "student": "CỔNG DỊCH VỤ SINH VIÊN",
            "teacher": "CỔNG GIẢNG VIÊN",
            "admin": "HỆ THỐNG QUẢN TRỊ",
        }.get(role, "CỔNG DỊCH VỤ SINH VIÊN")

        ctk.CTkLabel(
            sidebar,
            text=portal_subtitle,
            text_color=COLORS["text_secondary"],
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", padx=20, pady=(0, 20))

        self.nav_buttons = {}

        # Chỉ Sinh viên thấy Hồ sơ sinh viên & Bảng điểm
        if role == "student":
            profile_btn = ctk.CTkButton(
                sidebar,
                text="Hồ sơ sinh viên",
                anchor="w",
                height=38,
                fg_color=COLORS["primary_light"],
                hover_color=COLORS["primary_light"],
                text_color=COLORS["primary"],
                font=("Segoe UI", 13, "bold"),
                command=lambda: self.switch_page("profile", user),
            )
            profile_btn.pack(fill="x", padx=12, pady=4)
            self.nav_buttons["profile"] = profile_btn

            transcript_btn = ctk.CTkButton(
                sidebar,
                text="Bảng điểm",
                anchor="w",
                height=38,
                fg_color="transparent",
                hover_color="#F2F2F4",
                text_color=COLORS["text_primary"],
                font=("Segoe UI", 13, "bold"),
                command=lambda: self.switch_page("transcript", user),
            )
            transcript_btn.pack(fill="x", padx=12, pady=4)
            self.nav_buttons["transcript"] = transcript_btn

        # Chỉ Giảng viên thấy Lớp học & Nhập điểm
        elif role == "teacher":
            teacher_profile_teacher_btn = ctk.CTkButton(
                sidebar,
                text = "Hồ sơ giáo viên",
                anchor="w",
                height= 38,
                fg_color=COLORS["primary_light"],
                hover_color= COLORS["primary_light"],
                text_color= COLORS["primary"],
                font=("Segoe UI", 13, "bold"),
                command=lambda: self.switch_page("teacher_profile",user)
            )
            teacher_profile_teacher_btn.pack(fill = "x", padx = 12, pady = 4)
            self.nav_buttons["teacher_profile"]= teacher_profile_teacher_btn
            teacher_entry_btn = ctk.CTkButton(
                sidebar,
                text="Lớp học & Nhập điểm",
                anchor="w",
                height=38,
                fg_color="transparent", 
                hover_color=COLORS["primary_light"],
                text_color=COLORS["primary"],
                font=("Segoe UI", 13, "bold"),
                command=lambda: self.switch_page("teacher_entry", user),
            )
            teacher_entry_btn.pack(fill="x", padx=12, pady=4)
            self.nav_buttons["teacher_entry"] = teacher_entry_btn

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

        if role == "teacher":
            default_page = "teacher_profile"
        else:
            default_page = "profile"
        self.switch_page(default_page, user)


    def switch_page(self, tab_id: str, user: dict):
        role = str(user.get("role", "student")).strip().lower()
        for tid, btn in self.nav_buttons.items():
            if tid == tab_id:
                btn.configure(
                    fg_color=COLORS["primary_light"],
                    hover_color=COLORS["primary_light"],
                    text_color=COLORS["primary"],
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    hover_color="#F2F2F4",
                    text_color=COLORS["text_primary"],
                )

        for w in self.content_area.winfo_children():
            w.destroy()

        if tab_id == "profile" and role == "student":
            ProfileView(self.content_area, student_code=user["username"]).pack(fill="both", expand=True)
        elif tab_id == "transcript" and role == "student":
            TranscriptView(
                self.content_area,
                student_code=user["username"],
                role=role,
            ).pack(fill="both", expand=True)
        elif tab_id == "teacher_profile" and role == "teacher":
            TeacherProfileView(
                self.content_area,
                teacher_code=user["username"],
                ).pack(fill="both", expand=True)
                    
        elif tab_id == "teacher_entry" and role == "teacher":
            TeacherEntryView(
                self.content_area,
                role=role,
                teacher_code=user["username"],
            ).pack(fill="both", expand=True)
        


if __name__ == "__main__":
    init_temp_db()
    ctk.set_appearance_mode("Light")
    App().mainloop()