import csv
from tkinter import filedialog, messagebox
import customtkinter as ctk
from config.theme import COLORS
from repositories.portal_repo import get_scores, get_all_students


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


def parse_semester(sem_str: str) -> tuple[str, str]:
    parts = (sem_str or "").strip().split()
    raw_hk = parts[0] if len(parts) > 0 else "HK1"
    year = parts[1] if len(parts) > 1 else "2026-2027"
    digits = "".join(ch for ch in raw_hk if ch.isdigit())
    hk_code = f"HK{(digits or '1').zfill(2)}"
    return (year, hk_code)


class TranscriptView(ctk.CTkScrollableFrame):
    def __init__(self, master, student_code: str, role: str = "student"):
        super().__init__(master, fg_color=COLORS["background"], corner_radius=0)
        self.role = role
        self.student_code = student_code
        self.selected_semester = "Tất cả học kỳ"
        self.expanded_keys: set[str] = set()

        self.student_list = get_all_students() if role != "student" else []
        if role != "student" and self.student_list:
            codes = [s["student_code"] for s in self.student_list]
            if self.student_code not in codes:
                self.student_code = codes[0]

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=24, pady=20)

        self._build_top_header()
        self._build_legend()

        self.body_holder = ctk.CTkFrame(self.container, fg_color="transparent")
        self.body_holder.pack(fill="both", expand=True)

        self.render_semester_table()

    # ==========================================================
    # HEADER & THANG ĐIỂM CHỮ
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

        # Chỉ Giảng viên / Admin có nút Xuất CSV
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

    def _build_legend(self):
        box = ctk.CTkFrame(
            self.container,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=0,
        )
        box.pack(fill="x", pady=(0, 14))

        hdr = ctk.CTkFrame(box, fg_color=COLORS["primary"], corner_radius=0)
        hdr.pack(fill="x")
        for idx, (col, w) in enumerate([
            ("Điểm chữ", 1),
            ("Ý nghĩa - Tên điểm", 2),
            ("Điểm chữ", 1),
            ("Ý nghĩa - Tên điểm", 2),
        ]):
            hdr.columnconfigure(idx, weight=w, uniform="leg")
            ctk.CTkLabel(
                hdr,
                text=col,
                fg_color="transparent",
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
            for idx, (val, w, bold) in enumerate([
                (r[0], 1, True), (r[1], 2, False), (r[2], 1, True), (r[3], 2, False)
            ]):
                rf.columnconfigure(idx, weight=w, uniform="leg")
                ctk.CTkLabel(
                    rf,
                    text=val,
                    fg_color="transparent",
                    text_color=COLORS["text_primary"] if bold else COLORS["text_secondary"],
                    font=("Segoe UI", 12, "bold" if bold else "normal"),
                    anchor="w",
                ).grid(row=0, column=idx, sticky="ew", padx=12, pady=5)
            ctk.CTkFrame(box, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

    # ==========================================================
    # SỰ KIỆN LỌC & MỞ CHI TIẾT
    # ==========================================================
    def _on_student_change(self, label: str):
        self.student_code = label.split("·")[0].strip()
        self.expanded_keys.clear()
        self.selected_semester = "Tất cả học kỳ"
        self.render_semester_table()

    def _on_semester_change(self, val: str):
        self.selected_semester = val
        self.render_semester_table()

    def _toggle_expand(self, key: str):
        if key in self.expanded_keys:
            self.expanded_keys.remove(key)
        else:
            self.expanded_keys.add(key)
        self.render_semester_table()

    # ==========================================================
    # BẢNG ĐIỂM THEO KỲ HỌC
    # ==========================================================
    def render_semester_table(self):
        for w in self.body_holder.winfo_children():
            w.destroy()

        all_student_scores = get_scores(self.student_code, "Tất cả học kỳ")
        sem_options = ["Tất cả học kỳ"] + sorted(
            {s["semester"] for s in all_student_scores if s.get("semester")},
            reverse=True,
        )
        if self.selected_semester not in sem_options:
            self.selected_semester = "Tất cả học kỳ"

        toolbar = ctk.CTkFrame(
            self.body_holder,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        toolbar.pack(fill="x", pady=(0, 14))

        # Chọn nhanh sinh viên (chỉ dành cho Giảng viên / Admin)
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
            ctk.CTkLabel(
                toolbar,
                text="Sinh viên:",
                text_color=COLORS["text_secondary"],
                font=("Segoe UI", 12, "bold"),
            ).pack(side="left", padx=(14, 6), pady=12)

            student_combo = ctk.CTkComboBox(
                toolbar,
                values=student_labels,
                width=230,
                height=34,
                state="readonly",
                fg_color=COLORS["background"],
                border_color=COLORS["border"],
                button_color=COLORS["primary_light"],
                button_hover_color=COLORS["border"],
                command=self._on_student_change,
            )
            student_combo.set(current_label)
            student_combo.pack(side="left", pady=12)

        combo = ctk.CTkComboBox(
            toolbar,
            values=sem_options,
            width=190,
            height=34,
            state="readonly",
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary_light"],
            button_hover_color=COLORS["border"],
            command=self._on_semester_change,
        )
        combo.set(self.selected_semester)
        combo.pack(side="right", padx=(6, 14), pady=12)

        ctk.CTkLabel(
            toolbar,
            text="Kỳ học:",
            text_color=COLORS["text_secondary"],
            font=("Segoe UI", 12, "bold"),
        ).pack(side="right", pady=12)

        rows = (
            all_student_scores
            if self.selected_semester == "Tất cả học kỳ"
            else [r for r in all_student_scores if r["semester"] == self.selected_semester]
        )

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
        hdr = ctk.CTkFrame(table_card, fg_color=COLORS["primary"], corner_radius=0)
        hdr.pack(fill="x")
        for i, (title, w) in enumerate(zip(headers, col_weights)):
            hdr.columnconfigure(i, weight=w, uniform="sem_tbl")
            ctk.CTkLabel(
                hdr,
                text=title,
                fg_color="transparent",
                text_color="#FFFFFF",
                font=("Segoe UI", 12, "bold"),
                anchor="w" if i == 2 else "center",
            ).grid(row=0, column=i, sticky="ew", padx=6, pady=9)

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
                    text=f"Số tín chỉ đạt: {earned_tc}/{total_tc}    Điểm trung bình học kỳ: {avg10:.2f}",
                    text_color=COLORS["primary"],
                    font=("Segoe UI", 12, "bold"),
                ).pack(side="right", padx=14, pady=7)
                ctk.CTkFrame(table_card, height=1, fg_color=COLORS["border"], corner_radius=0).pack(fill="x")

                for idx, r in enumerate(sem_rows, start=1):
                    key = f"sem-{r['id']}"
                    self._render_score_row(table_card, idx, r, col_weights, key)

    # ==========================================================
    # VẼ DÒNG ĐIỂM & CHI TIẾT THÀNH PHẦN (30% GK / 70% CK)
    # ==========================================================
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
                fg_color="transparent",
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
                fg_color="transparent",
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
                    fg_color="transparent",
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
    # XUẤT BÁO CÁO CSV (Chỉ dành cho Giảng viên / Admin)
    # ==========================================================
    def export_csv(self):
        if self.role == "student":
            messagebox.showwarning("Từ chối", "Sinh viên không có quyền xuất file CSV.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=f"bang_diem_ky_hoc_{self.student_code}.csv",
            filetypes=[("CSV files", "*.csv")],
        )
        if not filepath:
            return

        with open(filepath, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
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

        messagebox.showinfo("Thành công", f"Đã xuất bảng điểm ra file:\n{filepath}")