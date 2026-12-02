import customtkinter as ctk
from config.theme import COLORS
from config.database import init_temp_db
from ui.login_view import LoginView
from repositories.portal_repo import get_scores

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Trường Đại học Thăng Long - Quản lý & Nhập điểm")
        self.geometry("1200x720")
        self.current_view=None
        self.show_login()
    
    def show_login(self):
        if self.current_view:
            self.current_view.destroy()
        self.current_view=LoginView(self, on_success = self.show_dashboard)
        self.current_view.pack(fill="both", expand=True)

    def show_dashboard(self, user: dict):
        if self.current_view:
            self.current_view.destroy()
        wrapper = ctk.CTkFrame(self, fg_color=COLORS["background"])
        wrapper.pack(fill="both", expand=True)
        self.current_view = wrapper

        sidebar = ctk.CTkFrame(wrapper, width=230, fg_color=COLORS["surface"], corner_radius=0, border_width=1, border_color=COLORS["border"])
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        ctk.CTkLabel(sidebar, text="Thăng Long", text_color=COLORS["primary"], font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=20, pady=(20, 2))
        ctk.CTkLabel(sidebar, text=f"Vai trò: {user['role'].upper()}", text_color=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(anchor="w", padx=20, pady=(0, 20))
        ctk.CTkButton(sidebar, text="Đăng xuất", fg_color="transparent", border_width=1, border_color=COLORS["primary"], text_color=COLORS["primary"], hover_color=COLORS["primary_light"], command=self.show_login).pack(side="bottom", fill="x", padx=16, pady=16)

        # Cột phải: Header đỏ #8B0000 + Nội dung
        right_col = ctk.CTkFrame(wrapper, fg_color=COLORS["background"], corner_radius=0)
        right_col.pack(side="left", fill="both", expand=True)

        header = ctk.CTkFrame(right_col, height=54, fg_color=COLORS["primary"], corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="TRƯỜNG ĐẠI HỌC THĂNG LONG", text_color="#FFFFFF", font=("Segoe UI", 14, "bold")).pack(side="left", padx=20, pady=14)
        ctk.CTkLabel(header, text=f"{user['full_name']} ({user['username']})", text_color="#FFFFFF", font=("Segoe UI", 12)).pack(side="right", padx=20)

        # Thử đọc dữ liệu từ SQLite tạm hiển thị lên màn hình
        scores = get_scores(user["username"] if user["role"] == "student" else None)
        card = ctk.CTkFrame(right_col, fg_color=COLORS["surface"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        card.pack(fill="both", expand=True, padx=24, pady=24)

        ctk.CTkLabel(card, text=f"Kết nối SQLite tạm thành công — Có {len(scores)} bản ghi điểm mẫu", text_color=COLORS["success"], font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=20, pady=(20, 10))
        for s in scores:
            ctk.CTkLabel(card, text=f"• {s['student_code']} | {s['subject_code']} - {s['subject_name']} ({s['total_periods']} tiết) | Tổng kết: {s['total_score']}", text_color=COLORS["text_primary"]).pack(anchor="w", padx=24, pady=3)

if __name__ == "__main__":
    init_temp_db()
    ctk.set_appearance_mode("Light")
    App().mainloop()