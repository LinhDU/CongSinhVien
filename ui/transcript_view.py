import csv
from tkinter import filedialog, messagebox, ttk
import customtkinter as ctk
from config.theme import COLORS
from repositories.portal_repo import get_scores, get_all_students, get_all_courses, get_student_curriculum_scores


BLOCK_FILTERS = [
    "Tất cả khối kiến thức",
    "Kiến thức giáo dục đại cương",
    "Kiến thức cơ sở ngành",
    "Kiến thức chuyên ngành",
]

def to_letter_grade(score10: float) -> tuple[str, float]:
    if score10 >= 8.5:
        return ("A", 4.0)
    elif score10 >= 8.0:
        return ("B+", 3.5)
    elif score10 >= 7.0:
        return ("B", 3.0)
    elif score10 >= 6.5:
        return ("C+", 2.5)
    elif score10 >= 5.5:
        return ("C", 2.0)
    elif score10 >= 5.0:
        return ("D+", 1.5)
    elif score10 >= 4.0:
        return ("D", 1.0)
    else:
        return ("F", 0.0)

def parse_semester(sem_str:str)-> tuple[str, str]:
    parts = (sem_str or "").strip().split()
    raw_hk = parts[0] if len(parts) > 0 else "HK1"
    year= parts[1] if len(parts) > 1 else "2026-2027"
    digits = ".".join(ch for ch in raw_hk if ch.isdigit() )
    hk_code = f"HK{(digits or '1').zfill(2)}"
    return (hk_code, year)

class TranscriptView(ctk.CTkScrollableFrame):
    def __init__(self, master, student_code:str, role:str="student"):
        super().__init__(master, fg_color=COLORS["background"], corner_radius=0)
        self.role = role
        self.student_code = student_code
        self.mode = "semester"  # "semester" hoặc "curriculum"
        self.show_legend = True
        self.selected_semester = "Tất cả học kỳ"
        self.selected_block = "Tất cả khối kiến thức"
        self.search_text = ""
        self.expanded_keys: set[str] = set()

        self.student_list = get_all_students() if role != "student" else []
        if role != "student" and self.student_list:
            codes = [s["student_code"] for s in self.student_list]
            if self.student_code not in codes:
                self.student_code = codes[0]
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=24, pady=20)
        self.legend_holder = ctk.CTkFrame(self.container, fg_color="transparent")
        self._build_top_header()
        self.legend_holder.pack(fill="x",pady =(0,14))
        self._build_legend()
        self.tab_bar = ctk.CTkFrame(
            self.container,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=8,
        )
        self.tab_bar.pack(fill="x", pady=(0, 14))

        self.tab_sem_btn = ctk.CTkButton(
            self.tab_bar,
            text="Bảng điểm theo kỳ học",
            height=38,
            corner_radius=6,
            font=("Segoe UI", 13, "bold"),
            command=lambda: self.switch_mode("semester"),
        )
        self.tab_sem_btn.pack(side="left", padx=6, pady=6)

        self.tab_cur_btn = ctk.CTkButton(
            self.tab_bar,
            text="Bảng điểm theo chương trình đào tạo",
            height=38,
            corner_radius=6,
            font=("Segoe UI", 13, "bold"),
            command=lambda: self.switch_mode("curriculum"),
        )
        self.tab_cur_btn.pack(side="left", padx=(0, 6), pady=6)

        # Chọn nhanh sinh viên nếu là Giảng viên / Admin (chỉ xem)
        if self.role != "student" and self.student_list:
            student_labels = [
                f"{s['student_code']} · {s['full_name']}" for s in self.student_list
            ]
            current_label = next(
                (
                    f"{s['student_code']} · {s['full_name']}"
                    for s in self.student_list
                    if s["student_code"] == self.student_code
                ),
                student_labels[0],
            )
            self.student_combo = ctk.CTkComboBox(
                self.tab_bar,
                values=student_labels,
                width=230,
                height=34,
                state="readonly",
                fg_color=COLORS["background"],
                border_color=COLORS["border"],
                button_color=COLORS["primary"],
                button_hover_color=COLORS["primary_hover"],
                command=self._on_student_change,
            )
            self.student_combo.set(current_label)
            self.student_combo.pack(side="right", padx=10, pady=6)

            ctk.CTkLabel(
                self.tab_bar,
                text="Sinh viên:",
                text_color=COLORS["text_secondary"],
                font=("Segoe UI", 12, "bold"),
            ).pack(side="right", pady=6)

        # 4. Vùng nội dung chính
        self.body_holder = ctk.CTkFrame(self.container, fg_color="transparent")
        self.body_holder.pack(fill="both", expand=True)

        self._update_tab_styles()
        self.render_body()

    # ==========================================================
    # HEADER & THANG ĐIỂM CHỮ (ĐÃ SỬA)
    # ==========================================================
    def _build_top_header(self):
        header_row = ctk.CTkFrame(self.container, fg_color="transparent", height=0)
        header_row.pack(fill="x", pady=(0, 14))

        left_title = ctk.CTkFrame(header_row, fg_color="transparent", height=0)
        left_title.pack(side="left")

        title_text = (
            "BẢNG ĐIỂM SINH VIÊN"
            if self.role == "student"
            else "TRA CỨU BẢNG ĐIỂM SINH VIÊN"
        )
        ctk.CTkLabel(
            left_title,
            text=title_text,
            text_color=COLORS["text_primary"],
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

        ctk.CTkFrame(
            left_title,
            width=44,
            height=3,
            fg_color=COLORS["primary"],
            corner_radius=0,
        ).pack(anchor="w", pady=(4, 0))

        # Chỉ tạo khung nút bên phải cho Giảng viên / Admin (Sinh viên không có nút Xuất CSV)
        if self.role != "student":
            right_actions = ctk.CTkFrame(header_row, fg_color="transparent", height=0)
            right_actions.pack(side="right")

            ctk.CTkButton(
                right_actions,
                text="Xuất CSV",
                width=100,
                height=32,
                fg_color=COLORS["surface"],
                hover_color=COLORS["primary_light"],
                border_width=1,
                border_color=COLORS["primary"],
                text_color=COLORS["primary"],
                font=("Segoe UI", 12, "bold"),
                command=self.export_csv,
            ).pack(side="right")

    def toggle_legend(self):
        self.show_legend = not self.show_legend
        if self.show_legend:
            self.legend_holder.pack(fill="x", pady=(0, 14), before=self.tab_bar)
        else:
            self.legend_holder.pack_forget()

    def _build_legend(self):
        box = ctk.CTkFrame(
            self.legend_holder,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=0,
        )
        box.pack(fill="x")

        hdr = ctk.CTkFrame(box, fg_color=COLORS["primary"], corner_radius=0)
        hdr.pack(fill="x")
        for idx, (col, w) in enumerate(
            [
                ("Điểm chữ", 1),
                ("Ý nghĩa - Tên điểm", 2),
                ("Điểm chữ", 1),
                ("Ý nghĩa - Tên điểm", 2),
            ]
        ):
            hdr.columnconfigure(idx, weight=w, uniform="leg")
            ctk.CTkLabel(
                hdr,
                text=col,
                text_color="#FFFFFF",
                font=("Segoe UI", 12, "bold"),
                anchor="w",
            ).grid(row=0, column=idx, sticky="ew", padx=12, pady=7)

        rows = [
            ("A (8.5 – 10.0)", "Giỏi · Điểm hệ 4: 4.0", "C (5.5 – 6.4)", "Trung bình · Điểm hệ 4: 2.0"),
            ("B+ (8.0 – 8.4)", "Khá giỏi · Điểm hệ 4: 3.5", "D+ (5.0 – 5.4)", "Trung bình yếu · Điểm hệ 4: 1.5"),
            ("B (7.0 – 7.9)", "Khá · Điểm hệ 4: 3.0", "D (4.0 – 4.9)", "Yếu · Điểm hệ 4: 1.0"),
            ("C+ (6.5 – 6.9)", "Trung bình khá · Điểm hệ 4: 2.5", "F (< 4.0)", "Kém (Học lại) · Điểm hệ 4: 0.0"),
        ]
        for r in rows:
            rf = ctk.CTkFrame(box, fg_color=COLORS["surface"], corner_radius=0)
            rf.pack(fill="x")
            for idx, (val, w, bold) in enumerate(
                [(r[0], 1, True), (r[1], 2, False), (r[2], 1, True), (r[3], 2, False)]
            ):
                rf.columnconfigure(idx, weight=w, uniform="leg")
                ctk.CTkLabel(
                    rf,
                    text=val,
                    text_color=COLORS["text_primary"] if bold else COLORS["text_secondary"],
                    font=("Segoe UI", 12, "bold" if bold else "normal"),
                    anchor="w",
                ).grid(row=0, column=idx, sticky="ew", padx=12, pady=5)
            ctk.CTkFrame(box, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

    # ==========================================================
    # CHUYỂN TAB & BỘ LỌC
    # ==========================================================
    def switch_mode(self, next_mode: str):
        self.mode = next_mode
        self._update_tab_styles()
        self.render_body()

    def _update_tab_styles(self):
        if self.mode == "semester":
            self.tab_sem_btn.configure(
                fg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                text_color="#FFFFFF",
            )
            self.tab_cur_btn.configure(
                fg_color="transparent",
                hover_color=COLORS["primary_light"],
                text_color=COLORS["text_secondary"],
            )
        else:
            self.tab_cur_btn.configure(
                fg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                text_color="#FFFFFF",
            )
            self.tab_sem_btn.configure(
                fg_color="transparent",
                hover_color=COLORS["primary_light"],
                text_color=COLORS["text_secondary"],
            )

    def _on_student_change(self, label: str):
        self.student_code = label.split("·")[0].strip()
        self.expanded_keys.clear()
        self.selected_semester = "Tất cả học kỳ"
        self.render_body()

    def _on_semester_change(self, val: str):
        self.selected_semester = val
        self.render_body()

    def _on_block_change(self, val: str):
        self.selected_block = val
        self.render_body()

    def _apply_search(self, text: str):
        self.search_text = text
        self.render_body()

    def _toggle_expand(self, key: str):
        if key in self.expanded_keys:
            self.expanded_keys.remove(key)
        else:
            self.expanded_keys.add(key)
        self.render_body()

    def render_body(self):
        for w in self.body_holder.winfo_children():
            w.destroy()
        if self.mode == "semester":
            self._render_semester_tab()
        else:
            self._render_curriculum_tab()

    # ==========================================================
    # TAB 1: BẢNG ĐIỂM THEO KỲ HỌC
    # ==========================================================
    def _render_semester_tab(self):
        # Lấy toàn bộ điểm của sinh viên để sinh danh sách kỳ học động từ MongoDB
        all_student_scores = get_scores(self.student_code, "Tất cả học kỳ")
        sem_options = ["Tất cả học kỳ"] + sorted(
            {s["semester"] for s in all_student_scores if s.get("semester")},
            reverse=True,
        )
        if self.selected_semester not in sem_options:
            self.selected_semester = "Tất cả học kỳ"

        # Thanh công cụ tìm kiếm + Combobox kỳ học
        toolbar = ctk.CTkFrame(
            self.body_holder,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        toolbar.pack(fill="x", pady=(0, 14))

        """search_entry = ctk.CTkEntry(
            toolbar,
            width=300,
            height=34,
            placeholder_text="Tìm mã môn học hoặc tên môn...",
        )
        search_entry.insert(0, self.search_text)
        search_entry.pack(side="left", padx=(14, 8), pady=12)
        search_entry.bind("<Return>", lambda _e: self._apply_search(search_entry.get()))

        ctk.CTkButton(
            toolbar,
            text="Tìm",
            width=68,
            height=34,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self._apply_search(search_entry.get()),
        ).pack(side="left", pady=12)"""

        combo = ctk.CTkComboBox(
            toolbar,
            values=sem_options,
            width=190,
            height=34,
            state="readonly",
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            command=self._on_semester_change,
        )
        combo.set(self.selected_semester)
        combo.pack(side="right", padx=14, pady=12)

        ctk.CTkLabel(
            toolbar,
            text="Kỳ học:",
            text_color=COLORS["text_secondary"],
            font=("Segoe UI", 12, "bold"),
        ).pack(side="right", pady=12)

        # Lọc dữ liệu hiển thị
        rows = (
            all_student_scores
            if self.selected_semester == "Tất cả học kỳ"
            else [r for r in all_student_scores if r["semester"] == self.selected_semester]
        )
        if self.search_text.strip():
            q = self.search_text.strip().lower()
            rows = [
                r
                for r in rows
                if q in r["subject_code"].lower() or q in r["subject_name"].lower()
            ]

        table_card = ctk.CTkFrame(
            self.body_holder,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=0,
        )
        table_card.pack(fill="x")

        if not rows:
            ctk.CTkLabel(
                table_card,
                text=f"Sinh viên {self.student_code} chưa có dữ liệu điểm phù hợp.",
                text_color=COLORS["text_secondary"],
                font=("Segoe UI", 13),
            ).pack(pady=36)
            return

        col_weights = [1, 2, 5, 1, 2, 2, 2, 2, 2]
        headers = [
            "STT", "Mã môn", "Tên môn học", "Số TC",
            "Hệ 10", "Hệ 4", "Điểm chữ", "Kết quả", "Chi tiết",
        ]
        self._render_table_header(table_card, headers, col_weights, "sem_tbl")

        # Nhóm theo Năm học -> Học kỳ
        grouped: dict[str, dict[str, list[dict]]] = {}
        for r in rows:
            year, hk_code = parse_semester(r["semester"])
            grouped.setdefault(year, {}).setdefault(hk_code, []).append(r)

        for year in sorted(grouped.keys(), reverse=True):
            year_bar = ctk.CTkFrame(table_card, fg_color="#FFFFFF", corner_radius=0)
            year_bar.pack(fill="x")
            ctk.CTkLabel(
                year_bar,
                text=f"Năm học: {year}",
                text_color=COLORS["text_primary"],
                font=("Segoe UI", 13, "bold"),
            ).pack(anchor="w", padx=14, pady=8)
            ctk.CTkFrame(table_card, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

            for hk_code in sorted(grouped[year].keys(), reverse=True):
                sem_rows = grouped[year][hk_code]
                total_tc = sum(r["credits"] for r in sem_rows)
                earned_tc = sum(r["credits"] for r in sem_rows if r["total_score"] >= 4.0)
                avg10 = (
                    sum(r["total_score"] * r["credits"] for r in sem_rows) / total_tc
                    if total_tc
                    else 0.0
                )

                sem_bar = ctk.CTkFrame(table_card, fg_color="#F9FAFB", corner_radius=0)
                sem_bar.pack(fill="x")
                ctk.CTkLabel(
                    sem_bar,
                    text=f"Học kỳ: {hk_code}",
                    text_color=COLORS["text_primary"],
                    font=("Segoe UI", 13, "bold"),
                ).pack(side="left", padx=14, pady=7)
                ctk.CTkLabel(
                    sem_bar,
                    text=f"TC đạt: {earned_tc}/{total_tc}  ·  ĐTB HK: {avg10:.2f}",
                    text_color=COLORS["primary"],
                    font=("Segoe UI", 12, "bold"),
                ).pack(side="right", padx=14, pady=7)
                ctk.CTkFrame(table_card, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

                for idx, r in enumerate(sem_rows, start=1):
                    key = f"sem-{r['id']}"
                    self._render_score_row(table_card, idx, r, col_weights, key)

    # ==========================================================
    # TAB 2: BẢNG ĐIỂM THEO CHƯƠNG TRÌNH ĐÀO TẠO
    # ==========================================================
    def _render_curriculum_tab(self):
        all_courses = get_student_curriculum_scores(self.student_code)

        total_tc = sum(c["credits"] for c in all_courses)
        earned_tc = sum(
            c["credits"]
            for c in all_courses
            if c["total_score"] is not None and c["total_score"] >= 4.0
        )
        studied = [c for c in all_courses if c["total_score"] is not None]
        studied_tc = sum(c["credits"] for c in studied)
        gpa10 = (
            sum(c["total_score"] * c["credits"] for c in studied) / studied_tc
            if studied_tc
            else 0.0
        )
        gpa4 = (
            sum(to_letter_grade(c["total_score"])[1] * c["credits"] for c in studied)
            / studied_tc
            if studied_tc
            else 0.0
        )
        progress = earned_tc / total_tc if total_tc else 0.0

        # Card tiến độ
        """prog_card = ctk.CTkFrame(
            self.body_holder,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        prog_card.pack(fill="x", pady=(0, 14))"""

        """ctk.CTkLabel(
            prog_card,
            text=f"CHƯƠNG TRÌNH ĐÀO TẠO · SINH VIÊN {self.student_code}",
            text_color=COLORS["text_secondary"],
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", padx=18, pady=(14, 4))

        ctk.CTkLabel(
            prog_card,
            text=(
                f"Tín chỉ tích lũy: {earned_tc}/{total_tc} TC   ·   "
                f"GPA (Hệ 10): {gpa10:.2f}   ·   "
                f"GPA (Hệ 4): {gpa4:.2f}   ·   "
                f"Hoàn thành: {int(progress * 100)}%"
            ),
            text_color=COLORS["text_primary"],
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w", padx=18, pady=(0, 10))

        bar = ctk.CTkProgressBar(
            prog_card, height=10, progress_color=COLORS["primary"], fg_color="#E5E5E7"
        )
        bar.set(progress)
        bar.pack(fill="x", padx=18, pady=(0, 16))"""

        # Toolbar tìm kiếm + Combobox khối kiến thức
        toolbar = ctk.CTkFrame(
            self.body_holder,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        toolbar.pack(fill="x", pady=(0, 14))

        """search_entry = ctk.CTkEntry(
            toolbar,
            width=280,
            height=34,
            placeholder_text="Tìm mã môn hoặc tên môn...",
        )
        search_entry.insert(0, self.search_text)
        search_entry.pack(side="left", padx=(14, 8), pady=12)
        search_entry.bind("<Return>", lambda _e: self._apply_search(search_entry.get()))

        ctk.CTkButton(
            toolbar,
            text="Tìm",
            width=68,
            height=34,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=lambda: self._apply_search(search_entry.get()),
        ).pack(side="left", pady=12)"""

        combo_blk = ctk.CTkComboBox(
            toolbar,
            values=BLOCK_FILTERS,
            width=240,
            height=34,
            state="readonly",
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            command=self._on_block_change,
        )
        combo_blk.set(self.selected_block)
        combo_blk.pack(side="right", padx=14, pady=12)

        ctk.CTkLabel(
            toolbar,
            text="Khối kiến thức:",
            text_color=COLORS["text_secondary"],
            font=("Segoe UI", 12, "bold"),
        ).pack(side="right", pady=12)

        filtered = all_courses
        if self.selected_block != "Tất cả khối kiến thức":
            filtered = [
                c for c in filtered if c["knowledge_block"] == self.selected_block
            ]
        if self.search_text.strip():
            q = self.search_text.strip().lower()
            filtered = [
                c
                for c in filtered
                if q in c["subject_code"].lower() or q in c["subject_name"].lower()
            ]

        table_card = ctk.CTkFrame(
            self.body_holder,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=0,
        )
        table_card.pack(fill="x")

        if not filtered:
            ctk.CTkLabel(
                table_card,
                text="Không tìm thấy môn học nào khớp với bộ lọc.",
                text_color=COLORS["text_secondary"],
                font=("Segoe UI", 13),
            ).pack(pady=36)
            return

        col_weights = [1, 2, 5, 1, 1, 2, 2, 2, 2, 2]
        headers = [
            "STT", "Mã môn", "Tên môn học", "TC", "Tiết",
            "Hệ 10", "Hệ 4", "Chữ", "Kết quả", "Chi tiết",
        ]
        self._render_table_header(table_card, headers, col_weights, "cur_tbl")

        blocks: dict[str, list[dict]] = {}
        for c in filtered:
            blocks.setdefault(c["knowledge_block"], []).append(c)

        for blk_name, items in blocks.items():
            blk_tc = sum(i["credits"] for i in items)
            blk_earned = sum(
                i["credits"]
                for i in items
                if i["total_score"] is not None and i["total_score"] >= 4.0
            )

            blk_bar = ctk.CTkFrame(table_card, fg_color="#F9FAFB", corner_radius=0)
            blk_bar.pack(fill="x")
            ctk.CTkLabel(
                blk_bar,
                text=blk_name.upper(),
                text_color=COLORS["text_primary"],
                font=("Segoe UI", 12, "bold"),
            ).pack(side="left", padx=14, pady=8)
            ctk.CTkLabel(
                blk_bar,
                text=f"Tích lũy: {blk_earned}/{blk_tc} TC",
                text_color=COLORS["primary"],
                font=("Segoe UI", 12, "bold"),
            ).pack(side="right", padx=14, pady=8)
            ctk.CTkFrame(table_card, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

            for idx, item in enumerate(items, start=1):
                key = f"cur-{item['subject_code']}"
                self._render_curriculum_row(table_card, idx, item, col_weights, key)

    # ==========================================================
    # VẼ HÀNG BẢNG & CHI TIẾT HỌC PHẦN (30% GK / 70% CK)
    # ==========================================================
    def _render_table_header(
        self, parent, headers: list[str], weights: list[int], uniform_tag: str
    ):
        hdr = ctk.CTkFrame(parent, fg_color=COLORS["primary"], corner_radius=0)
        hdr.pack(fill="x")
        for i, (title, w) in enumerate(zip(headers, weights)):
            hdr.columnconfigure(i, weight=w, uniform=uniform_tag)
            ctk.CTkLabel(
                hdr,
                text=title,
                text_color="#FFFFFF",
                font=("Segoe UI", 12, "bold"),
                anchor="w" if i == 2 else "center",
            ).grid(row=0, column=i, sticky="ew", padx=6, pady=9)

    def _render_score_row(
        self, parent, stt: int, r: dict, weights: list[int], key: str
    ):
        total = float(r["total_score"])
        letter, gpa4 = to_letter_grade(total)
        status_text, status_color = self._status_badge(total)

        row_frame = ctk.CTkFrame(parent, fg_color=COLORS["surface"], corner_radius=0)
        row_frame.pack(fill="x")

        vals = [
            str(stt),
            r["subject_code"],
            r["subject_name"],
            str(r["credits"]),
            f"{total:.1f}",
            f"{gpa4:.1f}",
            letter,
            status_text,
        ]
        for i, (val, w) in enumerate(zip(vals, weights[:-1])):
            row_frame.columnconfigure(i, weight=w, uniform="sem_tbl")
            ctk.CTkLabel(
                row_frame,
                text=val,
                text_color=status_color if i == 7 else COLORS["text_primary"],
                font=("Segoe UI", 12, "bold" if i in (6, 7) else "normal"),
                anchor="w" if i == 2 else "center",
            ).grid(row=0, column=i, sticky="ew", padx=6, pady=8)

        row_frame.columnconfigure(len(weights) - 1, weight=weights[-1], uniform="sem_tbl")
        is_open = key in self.expanded_keys
        ctk.CTkButton(
            row_frame,
            text="Ẩn" if is_open else "Xem",
            width=54,
            height=26,
            fg_color=COLORS["primary_light"] if is_open else "transparent",
            hover_color=COLORS["primary_light"],
            text_color=COLORS["primary"],
            font=("Segoe UI", 11, "bold"),
            command=lambda k=key: self._toggle_expand(k),
        ).grid(row=0, column=len(weights) - 1, pady=6)

        ctk.CTkFrame(parent, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

        if is_open:
            self._render_component_detail(parent, r)

    def _render_curriculum_row(
        self, parent, stt: int, item: dict, weights: list[int], key: str
    ):
        has_score = item["total_score"] is not None
        row_frame = ctk.CTkFrame(parent, fg_color=COLORS["surface"], corner_radius=0)
        row_frame.pack(fill="x")

        if has_score:
            total = float(item["total_score"])
            letter, gpa4 = to_letter_grade(total)
            s10, s4, ch = f"{total:.1f}", f"{gpa4:.1f}", letter
            status_text, status_color = self._status_badge(total)
        else:
            s10, s4, ch = "—", "—", "—"
            status_text, status_color = "Chưa học", COLORS["text_secondary"]

        vals = [
            str(stt),
            item["subject_code"],
            f"{item['subject_name']} ({item['course_type']})",
            str(item["credits"]),
            str(item["total_periods"]),
            s10,
            s4,
            ch,
            status_text,
        ]
        for i, (val, w) in enumerate(zip(vals, weights[:-1])):
            row_frame.columnconfigure(i, weight=w, uniform="cur_tbl")
            ctk.CTkLabel(
                row_frame,
                text=val,
                text_color=status_color if i == 8 else COLORS["text_primary"],
                font=("Segoe UI", 12, "bold" if i in (7, 8) else "normal"),
                anchor="w" if i == 2 else "center",
            ).grid(row=0, column=i, sticky="ew", padx=6, pady=8)

        row_frame.columnconfigure(len(weights) - 1, weight=weights[-1], uniform="cur_tbl")
        if has_score:
            is_open = key in self.expanded_keys
            ctk.CTkButton(
                row_frame,
                text="Ẩn" if is_open else "Xem",
                width=54,
                height=26,
                fg_color=COLORS["primary_light"] if is_open else "transparent",
                hover_color=COLORS["primary_light"],
                text_color=COLORS["primary"],
                font=("Segoe UI", 11, "bold"),
                command=lambda k=key: self._toggle_expand(k),
            ).grid(row=0, column=len(weights) - 1, pady=6)
        else:
            ctk.CTkLabel(row_frame, text="—", text_color=COLORS["text_secondary"]).grid(
                row=0, column=len(weights) - 1
            )

        ctk.CTkFrame(parent, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

        if has_score and key in self.expanded_keys:
            self._render_component_detail(parent, item)

    def _render_component_detail(self, parent, record: dict):
        wrap = ctk.CTkFrame(parent, fg_color="#FAFAFB", corner_radius=0)
        wrap.pack(fill="x", padx=18, pady=10)

        ctk.CTkLabel(
            wrap,
            text=f"Chi tiết học phần: {record['subject_code']} - {record['subject_name']}",
            text_color=COLORS["text_primary"],
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", padx=10, pady=(6, 6))

        sub_tbl = ctk.CTkFrame(
            wrap,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=0,
        )
        sub_tbl.pack(fill="x", padx=10, pady=(0, 8))

        sub_weights = [1, 4, 2, 2, 2, 2]
        sub_headers = [
            "STT", "Tên thành phần", "Trọng số",
            "Điểm lần 1", "Điểm lần 2", "Điểm lần 3",
        ]
        hdr = ctk.CTkFrame(sub_tbl, fg_color=COLORS["primary"], corner_radius=0)
        hdr.pack(fill="x")
        for i, (h, w) in enumerate(zip(sub_headers, sub_weights)):
            hdr.columnconfigure(i, weight=w, uniform="sub_tbl")
            ctk.CTkLabel(
                hdr,
                text=h,
                text_color="#FFFFFF",
                font=("Segoe UI", 11, "bold"),
                anchor="w" if i == 1 else "center",
            ).grid(row=0, column=i, sticky="ew", padx=6, pady=6)

        mid = float(record.get("midterm_score") or 0.0)
        fin = float(record.get("final_score") or 0.0)
        comp_rows = [
            ("1", "Điểm giữa kỳ (Kĩ năng / Quá trình)", "30%", f"{mid:.1f}", "", ""),
            ("2", "Điểm cuối kỳ (Thi kết thúc học phần)", "70%", f"{fin:.1f}", "", ""),
        ]
        for cr in comp_rows:
            rf = ctk.CTkFrame(sub_tbl, fg_color=COLORS["surface"], corner_radius=0)
            rf.pack(fill="x")
            for i, (v, w) in enumerate(zip(cr, sub_weights)):
                rf.columnconfigure(i, weight=w, uniform="sub_tbl")
                ctk.CTkLabel(
                    rf,
                    text=v,
                    text_color=COLORS["text_primary"],
                    font=("Segoe UI", 12),
                    anchor="w" if i == 1 else "center",
                ).grid(row=0, column=i, sticky="ew", padx=6, pady=6)
            ctk.CTkFrame(sub_tbl, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

        ctk.CTkFrame(parent, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

    def _status_badge(self, score10: float) -> tuple[str, str]:
        if score10 >= 5.5:
            return ("✓ Đạt", COLORS["success"])
        if score10 >= 4.0:
            return ("! Đạt (TB yếu)", COLORS["warning"])
        return ("✕ Học lại", COLORS["error"])

    # ==========================================================
    # XUẤT BÁO CÁO CSV
    # ==========================================================
    def export_csv(self):
        default_name = (
            f"bang_diem_ky_hoc_{self.student_code}.csv"
            if self.mode == "semester"
            else f"bang_diem_ctdt_{self.student_code}.csv"
        )
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV files", "*.csv")],
        )
        if not filepath:
            return

        with open(filepath, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            if self.mode == "semester":
                writer.writerow([
                    "Học kỳ", "Mã môn", "Tên môn học", "Số TC",
                    "Giữa kỳ (30%)", "Cuối kỳ (70%)", "Điểm hệ 10", "Điểm hệ 4", "Điểm chữ",
                ])
                for r in get_scores(self.student_code, self.selected_semester):
                    total = float(r["total_score"])
                    letter, gpa4 = to_letter_grade(total)
                    writer.writerow([
                        r["semester"], r["subject_code"], r["subject_name"], r["credits"],
                        r["midterm_score"], r["final_score"], f"{total:.1f}", f"{gpa4:.1f}", letter,
                    ])
            else:
                writer.writerow([
                    "Khối kiến thức", "Mã môn", "Tên môn học", "Số TC",
                    "Số tiết", "Điểm hệ 10", "Điểm hệ 4", "Điểm chữ", "Trạng thái",
                ])
                for c in get_student_curriculum_scores(self.student_code):
                    if c["total_score"] is not None:
                        total = float(c["total_score"])
                        letter, gpa4 = to_letter_grade(total)
                        status = "Đạt" if total >= 4.0 else "Học lại"
                        s10, s4 = f"{total:.1f}", f"{gpa4:.1f}"
                    else:
                        s10, s4, letter, status = "-", "-", "-", "Chưa học"
                    writer.writerow([
                        c["knowledge_block"], c["subject_code"], c["subject_name"],
                        c["credits"], c["total_periods"], s10, s4, letter, status,
                    ])

        messagebox.showinfo("Thành công", f"Đã xuất bảng điểm ra file:\n{filepath}")