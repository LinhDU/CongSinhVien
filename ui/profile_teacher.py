import customtkinter as ctk

from config.theme import COLORS
from repositories.portal_repo import get_teacher_profile
from ui.profile_view import ProfileView


class TeacherProfileView(ProfileView):
    """Hồ sơ giảng viên, dùng lại các hàm vẽ thẻ của ProfileView."""

    def __init__(self, master, teacher_code: str):
        # Không gọi ProfileView.__init__ vì hàm đó tải hồ sơ sinh viên
        ctk.CTkScrollableFrame.__init__(
            self, master, fg_color=COLORS["background"], corner_radius=0
        )
        self.profile = get_teacher_profile(teacher_code)

        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(
            container,
            text="THÔNG TIN GIẢNG VIÊN",
            text_color=COLORS["text_primary"],
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")
        ctk.CTkFrame(
            container, width=44, height=3, fg_color=COLORS["primary"], corner_radius=0
        ).pack(anchor="w", pady=(4, 18))

        if not self.profile:
            empty_card = self._create_card(container)
            empty_card.pack(fill="x")
            ctk.CTkLabel(
                empty_card,
                text="Tài khoản hiện tại không có hồ sơ giảng viên",
                text_color=COLORS["text_secondary"],
                font=("Segoe UI", 13),
            ).pack(padx=24, pady=32)
            return

        self._render_summary(container)
        self._render_details(container)

    def _value(self, key: str) -> str:
        return str(self.profile.get(key) or "-")

    def _render_summary(self, container):
        card = self._create_card(container)
        card.pack(fill="x", pady=(0, 18))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=24, pady=22)

        avatar = ctk.CTkFrame(
            inner, width=88, height=88, corner_radius=44, fg_color=COLORS["primary_light"]
        )
        avatar.pack(side="left", padx=(0, 24))
        avatar.pack_propagate(False)

        # Bỏ học hàm/học vị ("ThS.", "TS."...) trước khi lấy chữ cái đầu
        name_only = " ".join(
            p for p in self._value("full_name").split() if not p.endswith(".")
        )
        ctk.CTkLabel(
            avatar,
            text=self._get_initials(name_only),
            text_color=COLORS["primary"],
            font=("Segoe UI", 24, "bold"),
        ).place(relx=0.5, rely=0.5, anchor="center")

        grid = ctk.CTkFrame(inner, fg_color="transparent")
        grid.pack(side="left", fill="both", expand=True)
        grid.columnconfigure((0, 1), weight=1, uniform="meta")

        self._render_meta_item(grid, 0, 0, "HỌ VÀ TÊN", self._value("full_name"))
        self._render_meta_item(grid, 0, 1, "MÃ GIẢNG VIÊN", self._value("teacher_code"))
        self._render_meta_item(grid, 1, 0, "KHOA / BỘ MÔN", self._value("department"))
        self._render_meta_item(grid, 1, 1, "CHỨC VỤ", self._value("position"))

    def _render_details(self, container):
        grid = ctk.CTkFrame(container, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        grid.columnconfigure((0, 1), weight=1, uniform="detail")

        sections = [
            ("THÔNG TIN CÔNG TÁC", [
                ("Học vị", "degree"),
                ("Học hàm", "academic_rank"),
                ("Chuyên môn", "specialization"),
                ("Loại hợp đồng", "contract_type"),
                ("Ngày vào trường", "start_date"),
                ("Phòng làm việc", "office"),
            ]),
            ("THÔNG TIN LIÊN HỆ", [
                ("Ngày sinh", "dob"),
                ("Giới tính", "gender"),
                ("Di động", "mobile"),
                ("Email công vụ", "email"),
                ("Tỉnh thành", "province"),
                ("Quốc gia", "country"),
            ]),
        ]
        for col, (title, fields) in enumerate(sections):
            card = self._create_card(grid)
            card.grid(row=0, column=col, sticky="nsew", padx=(0, 9) if col == 0 else (9, 0))
            self._render_section_rows(
                card, title, [(label, self._value(key)) for label, key in fields]
            )