import customtkinter as ctk
from config.theme import COLORS
from repositories.portal_repo import get_student_profile


class ProfileView(ctk.CTkScrollableFrame):
    def __init__(self, master, student_code:str):
        super().__init__(master, fg_color=COLORS["background"], corner_radius=0)
        self.profile=get_student_profile(student_code)


        #Container noi dung
        container = ctk.CTkFrame(self,fg_color="transparent")
        container.pack(fill="both",expand =True, padx=24, pady=20)

        #1. 
        ctk.CTkLabel(
            container,
            text="THÔNG TIN SINH VIÊN",
            text_color=COLORS["text_primary"],
            font=("Segoe UI", 18, "bold")
        ).pack(anchor="w")

        ctk.CTkFrame(
            container, width=44, height=3, fg_color=COLORS["primary"], corner_radius=0
        ).pack(anchor="w", pady = (4,18))

        if not self.profile:
            empty_card = self._create_card(container)
            empty_card.pack(fill="x")
            ctk.CTkLabel(
                empty_card,
                text="Tài khoản hiện tại không có hồ sơ sinh viên",
                text_color =COLORS["text_secondary"],
                font=("Segoe UI", 13)
            ).pack(padx=24, pady = 32)
            return


        #2.
        summary_card = self._create_card(container)
        summary_card.pack(fill="x",pady= (0,18))

        summary_inner= ctk.CTkFrame(summary_card, fg_color ="transparent")
        summary_inner.pack(fill="x", padx = 24, pady = 22)

        #3. 
        avatar_col = ctk.CTkFrame(summary_inner, fg_color="transparent")
        avatar_col.pack(side="left", padx=(0, 24))

        avatar_circle = ctk.CTkFrame(
            avatar_col,
            width = 88, 
            height=88,
            corner_radius = 44, 
            fg_color=COLORS["primary_light"]
        )
        avatar_circle.pack()
        avatar_circle.pack_propagate(False)

        intials = self._get_initials(self.profile.get("full_name", ""))
        ctk.CTkLabel(
            avatar_circle,
            text=intials,
            text_color=COLORS["primary"],
            font=("Segoe UI", 24, "bold"),
        ).place(relx=0.5, rely=0.5, anchor="center")

        meta_grid = ctk.CTkFrame(summary_inner, fg_color="transparent")
        meta_grid.pack(side="left", fill="both", expand=True)
        meta_grid.columnconfigure((0, 1), weight=1, uniform="meta")

        self._render_meta_item(meta_grid, 0, 0, "HỌ VÀ TÊN", (self.profile.get("full_name") or "-").upper())
        self._render_meta_item(meta_grid, 0, 1, "MÃ SINH VIÊN", (self.profile.get("student_code") or "-").upper())
        self._render_meta_item(meta_grid, 1, 0, "CĂN CƯỚC CÔNG DÂN", (self.profile.get("citizen_id") or "-").upper())
        self._render_meta_item(meta_grid, 1, 1, "LỚP", (self.profile.get("class_name") or "-").upper())

        detail_grid = ctk.CTkFrame(container, fg_color="transparent")
        detail_grid.pack(fill="both", expand=True)
        detail_grid.columnconfigure(0, weight=1, uniform="detail")
        detail_grid.columnconfigure(1, weight=1, uniform="detail")

        academic_card = self._create_card(detail_grid)
        academic_card.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        self._render_section_rows(
            academic_card,
            "THÔNG TIN HỌC TẬP",
            [
                ("Khóa học", self.profile.get("cohort", "-")),
                ("Chức vụ", self.profile.get("position", "-")),
                ("Đối tượng", self.profile.get("target_group", "-")),
                ("Đoàn", self.profile.get("youth_union", "-")),
                ("Ngày vào Đoàn", self.profile.get("union_date", "-")),
                ("Đảng", self.profile.get("party", "-")),
                ("Ngày vào Đảng", self.profile.get("party_date", "-")),
                ("Hình thức đào tạo", self.profile.get("training_type", "-")),
                ("Cố vấn học tập", self.profile.get("advisor", "-")),
                ("Liên hệ cố vấn học tập", self.profile.get("advisor_contact", "-")),
            ]
        )
        personal_card = self._create_card(detail_grid)
        personal_card.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        self._render_section_rows(
            personal_card,
            "THÔNG TIN CÁ NHÂN",
            [
                ("Dân tộc", self.profile.get("ethnicity", "-")),
                ("Tôn giáo", self.profile.get("religion", "-")),
                ("Quốc gia", self.profile.get("country", "-")),
                ("Tỉnh thành", self.profile.get("province", "-")),
                ("Xã/Phường", self.profile.get("ward", "-")),
                ("Di động", self.profile.get("mobile", "-")),
                ("Điện thoại", self.profile.get("phone", "-")),
                ("Email cá nhân", self.profile.get("email", "-")),
                ("CMND/CCCD", self.profile.get("citizen_id", "-")),
            ],
        )

    def _create_card(self, parent):
                return ctk.CTkFrame(
                    parent,
                     fg_color=COLORS["surface"],
                     border_color=COLORS["border"],
                     border_width=1,
                     corner_radius = 12
                )
    def _get_initials(self, full_name: str | None) -> str:
          parts = (full_name or "").strip().split()
          if len(parts) >= 2:
               return (parts[0][0] + parts[-1][0]).upper()
          return ((full_name or "")[:2] or "SV").upper()

    def _render_meta_item(self, parent, row: int, col: int, label: str, value: str):
          box = ctk.CTkFrame(parent, fg_color = "transparent")
          box.grid(row=row, column = col, sticky = "w", padx = 12, pady = 8)
          ctk.CTkLabel(
                box,
                text = label,
                text_color= COLORS['text_secondary'],
                font = ("Segoe UI", 11, "bold")
                ).pack(anchor="w")
          ctk.CTkLabel(
                box,
                text = value,
                text_color= COLORS['text_primary'],
                font = ("Segoe UI", 14, "bold")
                ).pack(anchor="w", pady = (2,0))
    def _render_section_rows(self, card, title : str, rows: list[tuple[str,str]]):
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand = True, padx = 22, pady = 20)

        ctk.CTkLabel(
            inner,
            text = title,
            text_color = COLORS["text_primary"],
            font = ("Segoe UI", 14, "bold"),
        ).pack(anchor="w", pady=(0,12))

        for idx, (label, val) in enumerate(rows):
              row_frame = ctk.CTkFrame(inner, fg_color = "transparent")
              row_frame.pack(fill="x", pady = 5)

              ctk.CTkLabel(
                    row_frame,
                    text = f"{label}:",
                    text_color=COLORS["text_secondary"],
                    font=("Segoe UI", 13)
              ).pack(side="left")

              ctk.CTkLabel(
                    row_frame,
                    text = val or "-",
                    text_color = COLORS["text_primary"],
                    font = ("Segoe UI", 13, "bold")
              ).pack(side="right")

              if idx <len(rows)-1:
                    ctk.CTkFrame(
                          inner, height =1 , fg_color = "#F0F0F2"
                    ).pack(fill="x")


