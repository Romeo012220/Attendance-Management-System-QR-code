import os
import csv
import requests
from datetime import datetime

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QTextEdit,
    QDateEdit, QMessageBox, QPushButton, QLabel,
    QHBoxLayout, QGroupBox, QScrollArea, QWidget
)
from PyQt5.QtGui import QPixmap, QPainter, QColor
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer

from supabase import create_client
from utils import ensure_dirs

# ================= SUPABASE CONFIG ================= #
SUPABASE_URL = "https://jmecrsgbzwnvinaoqeyz.supabase.co/"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImptZWNyc2diendudmluYW9xZXl6Iiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2ODE3OTUwNiwiZXhwIjoyMDgzNzU1NTA2fQ.dpVwstUgPuZ5BXE8QfKZvImLdFJ1pOQ7MS0VPO5x3-0"
BUCKET_NAME = "student_data"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ================= NATIVE LOADING SPINNER ================= #
class LoadingSpinner(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.angle = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.rotate)
        self.setFixedSize(50, 50)
        self.hide()

    def start(self):
        self.angle = 0
        self.timer.start(50)
        self.show()

    def stop(self):
        self.timer.stop()
        self.hide()

    def rotate(self):
        self.angle = (self.angle + 30) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(self.width() / 2, self.height() / 2)
        painter.rotate(self.angle)

        for i in range(12):
            color = QColor(0, 0, 0)
            color.setAlphaF((i + 1) / 12)
            painter.setBrush(color)
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(18, -3, 8, 6, 3, 3)
            painter.rotate(30)

# ================= SEARCH WORKER THREAD ================= #
class StudentSearchWorker(QThread):
    finished = pyqtSignal(dict, dict)
    error = pyqtSignal(str)

    def __init__(self, keyword):
        super().__init__()
        self.keyword = keyword

    def run(self):
        try:
            if self.keyword.isdigit():
                res = supabase.table("students").select("*") \
                    .eq("id", self.keyword).limit(1).execute()
            else:
                res = supabase.table("students").select("*") \
                    .ilike("name", f"%{self.keyword}%").limit(1).execute()

            student = res.data[0] if res.data else None
            if not student:
                self.finished.emit(None, None)
                return

            sid = str(student["id"])

            imgs = supabase.table("images").select("*") \
                .eq("student_id", sid).ilike("category", "helmet").execute()

            helmet = imgs.data[0] if imgs.data else None
            self.finished.emit(student, helmet)

        except Exception as e:
            self.error.emit(str(e))

# ================= MAIN WINDOW ================= #
class LostHelmetWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Lost Helmet Record")
        self.resize(1200, 700)  # optimized for 1366x768

        # ---------------- SCROLL AREA ---------------- #
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        self.main_layout = QVBoxLayout(container)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(12)
        scroll.setWidget(container)

        outer = QVBoxLayout(self)
        outer.addWidget(scroll)

        # ---------------- SEARCH BAR ---------------- #
        search_layout = QHBoxLayout()
        search_layout.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Enter Student ID or Name")
        self.search_input.setFixedHeight(35)
        self.btn_search = QPushButton("Search")
        self.btn_search.setFixedHeight(35)
        self.btn_search.clicked.connect(self.search_student)
        search_layout.addWidget(self.search_input, 3)
        search_layout.addWidget(self.btn_search, 1)
        self.main_layout.addLayout(search_layout)

        # ---------------- LOADING ---------------- #
        self.spinner = LoadingSpinner()
        self.loading_label = QLabel("Searching...", alignment=Qt.AlignCenter)
        self.loading_label.setStyleSheet("font-size: 12pt; color: #555;")
        self.loading_label.hide()
        self.main_layout.addWidget(self.spinner, alignment=Qt.AlignCenter)
        self.main_layout.addWidget(self.loading_label)

        # ---------------- CONTENT ---------------- #
        col_layout = QHBoxLayout()
        col_layout.setSpacing(15)

        # ---------- LEFT GROUP: STUDENT INFO ---------- #
        left_group = QGroupBox("Student & Helmet Info")
        left_group.setStyleSheet("font-size: 12pt; font-weight: bold;")
        left_layout = QFormLayout()
        left_layout.setLabelAlignment(Qt.AlignRight)
        left_layout.setSpacing(8)
        left_layout.setContentsMargins(10, 10, 10, 10)

        self.student_id_input = QLineEdit(readOnly=True)
        self.student_name_input = QLineEdit()
        self.year_section_input = QLineEdit()
        self.course_input = QLineEdit()
        self.helmet_brand_input = QLineEdit()
        self.date_input = QDateEdit(calendarPopup=True)
        self.date_input.setDate(datetime.now())
        self.details_input = QTextEdit()
        self.details_input.setFixedHeight(150)

        for label, widget in [
            ("Student ID:", self.student_id_input),
            ("Name:", self.student_name_input),
            ("Year & Section:", self.year_section_input),
            ("Course:", self.course_input),
            ("Helmet Brand:", self.helmet_brand_input),
            ("Date Lost:", self.date_input),
            ("Details:", self.details_input)
        ]:
            left_layout.addRow(label, widget)

        left_group.setLayout(left_layout)
        col_layout.addWidget(left_group, 2)

        # ---------- RIGHT GROUP: PHOTOS ---------- #
        right_group = QGroupBox("Photos")
        right_group.setStyleSheet("font-size: 12pt; font-weight: bold;")
        right_layout = QVBoxLayout()
        right_layout.setSpacing(12)

        self.student_photo = QLabel("No profile photo", alignment=Qt.AlignCenter)
        self.student_photo.setFixedSize(180, 180)
        self.student_photo.setStyleSheet("border:1px solid #ccc; border-radius:8px; background:white;")
        self.helmet_photo = QLabel("No helmet photo", alignment=Qt.AlignCenter)
        self.helmet_photo.setFixedSize(180, 180)
        self.helmet_photo.setStyleSheet("border:1px solid #ccc; border-radius:8px; background:white;")

        right_layout.addWidget(self.student_photo, alignment=Qt.AlignHCenter)
        right_layout.addWidget(self.helmet_photo, alignment=Qt.AlignHCenter)
        right_group.setLayout(right_layout)
        col_layout.addWidget(right_group, 1)

        self.main_layout.addLayout(col_layout)

        # ---------------- BUTTONS ---------------- #
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        self.btn_save = QPushButton("💾 Save Record")
        self.btn_save.setFixedHeight(35)
        self.btn_close = QPushButton("Close")
        self.btn_close.setFixedHeight(35)
        self.btn_save.clicked.connect(self.save_record)
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_close)
        self.main_layout.addLayout(btn_layout)

    # ================= SEARCH ================= #
    def search_student(self):
        keyword = self.search_input.text().strip()
        if not keyword:
            QMessageBox.warning(self, "Missing Input", "Enter Student ID or Name")
            return

        self.btn_search.setEnabled(False)
        self.spinner.start()
        self.loading_label.show()

        self.worker = StudentSearchWorker(keyword)
        self.worker.finished.connect(self.on_search_finished)
        self.worker.error.connect(self.on_search_error)
        self.worker.start()

    def on_search_finished(self, student, helmet):
        self.spinner.stop()
        self.loading_label.hide()
        self.btn_search.setEnabled(True)

        if not student:
            QMessageBox.information(self, "Not Found", "No student found")
            return

        # Fill student info
        self.student_id_input.setText(str(student["id"]))
        self.student_name_input.setText(student.get("name", ""))
        self.year_section_input.setText(student.get("year_section", ""))
        self.course_input.setText(student.get("course", ""))
        self.helmet_brand_input.setText(student.get("helmet_brand", ""))

        # Load profile photo
        profile_url = None
        profile = student.get("profile_image")
        if profile:
            if profile.startswith("http"):
                profile_url = profile
            else:
                url_resp = supabase.storage.from_(BUCKET_NAME).get_public_url(profile)
                profile_url = url_resp.get("publicUrl") if isinstance(url_resp, dict) else url_resp
        self.load_image(self.student_photo, profile_url)

        # Load helmet photo
        helmet_url = None
        if helmet and helmet.get("filename"):
            filename = helmet["filename"]
            if filename.startswith("http"):
                helmet_url = filename
            else:
                url_resp = supabase.storage.from_(BUCKET_NAME).get_public_url(filename)
                helmet_url = url_resp.get("publicUrl") if isinstance(url_resp, dict) else url_resp
        self.load_image(self.helmet_photo, helmet_url)

    def on_search_error(self, msg):
        self.spinner.stop()
        self.loading_label.hide()
        self.btn_search.setEnabled(True)
        QMessageBox.critical(self, "Error", msg)

    # ================= IMAGE LOADER ================= #
    def load_image(self, label, url):
        label.setText("No Image")
        if not url:
            return
        try:
            r = requests.get(url, timeout=10)
            pix = QPixmap()
            pix.loadFromData(r.content)
            label.setPixmap(pix.scaled(
                label.width(), label.height(),
                Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))
        except:
            label.setText("No Image")

    # ================= SAVE ================= #
    def save_record(self):
        if not self.student_id_input.text():
            QMessageBox.warning(self, "Missing", "Search a student first")
            return

        data = {
            "student_id": self.student_id_input.text(),
            "student_name": self.student_name_input.text(),
            "year_section": self.year_section_input.text(),
            "course": self.course_input.text(),
            "helmet_brand": self.helmet_brand_input.text(),
            "details": self.details_input.toPlainText(),
            "date_lost": self.date_input.date().toString("yyyy-MM-dd"),
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        supabase.table("lost_helmets").insert(data).execute()
        ensure_dirs()

        with open("lost_helmets.csv", "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(data.values())

        QMessageBox.information(self, "Saved", "Lost helmet record saved!")
        self.accept()
