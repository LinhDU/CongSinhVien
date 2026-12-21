import customtkinter as ctk
from config.theme import COLORS
from tkinter import messagebox
from repositories.portal_repo import login_user


class LoginView(ctk.CTkFrame):
    def __init__(self, master, on_success):
        super().__init__(master,fg_color=COLORS["background"])
        self.on_success=on_success

        card=ctk.CTkFrame(
            self, width=380, fg_color=COLORS["surface"],
            border_color=COLORS["border"], border_width=1, corner_radius=12,
        )
        card.place(relx=0.5, rely=0.5, anchor ="center")

        ctk.CTkLabel(
            card, text="Thăng Long", text_color=COLORS["primary"], font=("Segoe UI",22, "bold")
        ).pack(padx=32, pady = (28,2))
        ctk.CTkLabel(
            card, text="CỔNG DỊCH VỤ SINH VIÊN", text_color=COLORS["text_secondary"], font=("Segoe UI",11, "bold")
        ).pack(padx=32, pady = (0,20))

        ctk.CTkLabel(
            card, text="Mã sinh viên / Tài khoản", text_color=COLORS["text_primary"], anchor="w"
        ).pack(padx=32, fill = "x")

        self.user_entry = ctk.CTkEntry(card, width=316, height=38)
        self.user_entry.insert(0, "A47183")
        self.user_entry.pack(padx=32, pady=(4, 12))

        ctk.CTkLabel(card, text="Mật khẩu", anchor="w", text_color=COLORS["text_primary"]).pack(fill="x", padx=32)
        self.pass_entry = ctk.CTkEntry(card, width=316, height=38, show="*")
        self.pass_entry.insert(0, "123456")
        self.pass_entry.pack(padx=32, pady=(4, 20))

        ctk.CTkButton(
            card, text="Đăng nhập", width=316, height=40,
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            font=("Segoe UI", 13, "bold"), command=self.submit
        ).pack(padx=32, pady=(0, 28))

    def submit(self):
        username = self.user_entry.get().strip()
        password = self.pass_entry.get().strip()

        if not username or not password:
            messagebox.showwarning(
                "Thông báo",
                "Vui lòng nhập đầy đủ tài khoản và mật khẩu."
            )
            return

        user = login_user(username, password)

        if not user:
            messagebox.showerror(
                "Lỗi",
                "Sai tài khoản hoặc mật khẩu."
            )
            return

        self.on_success(user)

    