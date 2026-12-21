from repositories import admin_repo as repo
from .crud_page import CrudPage


class AccountsPage(CrudPage):
    item_name = "tài khoản"
    columns = [
        {"key": "username", "label": "TÀI KHOẢN", "weight": 3, "align": "w", "role": "code"},
        {"key": "full_name", "label": "HỌ VÀ TÊN", "weight": 5, "align": "w", "role": "title"},
        {"key": "role", "label": "VAI TRÒ", "weight": 2, "align": "w", "role": "muted"},
    ]

    def fetch(self):
        return repo.list_users()

    def form_fields(self, row):
        password_label = "Mật khẩu mới (để trống nếu không đổi)" if row else "Mật khẩu *"
        return [
            {"key": "username", "label": "Tài khoản *", "locked": bool(row)},
            {"key": "full_name", "label": "Họ và tên *"},
            {"key": "role", "label": "Vai trò *", "options": repo.ROLES},
            {"key": "password", "label": password_label, "secret": True},
        ]

    def save(self, data, is_new):
        repo.save_user(data, is_new, self.user["username"])

    def delete(self, row):
        repo.delete_user(row["username"], self.user["username"])

    def delete_message(self, row):
        return f"Xóa tài khoản {row['username']}?"