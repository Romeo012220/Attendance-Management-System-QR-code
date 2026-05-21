import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QPushButton, QLabel, QHBoxLayout, QComboBox,
    QDateEdit, QLineEdit, QCheckBox
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QDate
from supabase import create_client
from datetime import datetime

# ---------------- Supabase ---------------- #
SUPABASE_URL = "https://jmecrsgbzwnvinaoqeyz.supabase.co/"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImptZWNyc2diendudmluYW9xZXl6Iiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2ODE3OTUwNiwiZXhwIjoyMDgzNzU1NTA2fQ.dpVwstUgPuZ5BXE8QfKZvImLdFJ1pOQ7MS0VPO5x3-0"
BUCKET_NAME = "student_data"
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------------- Scanned History Window ---------------- #
class ScannedHistoryWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Scanned QR History")
        self.setGeometry(300, 150, 1100, 600)
        self.setStyleSheet("background-color: #f0f2f5;")

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 15, 15, 15)
        self.layout.setSpacing(10)

        # TITLE
        title = QLabel("📜 Scanned QR History")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        self.layout.addWidget(title)

        # ---------------- FILTERS ---------------- #
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(10)

        # Course filter
        self.course_filter = QComboBox()
        self.course_filter.setFixedHeight(30)
        self.course_filter.currentIndexChanged.connect(self.load_history)
        filter_layout.addWidget(QLabel("Course:"))
        filter_layout.addWidget(self.course_filter)

        # Name search
        self.name_search = QLineEdit()
        self.name_search.setPlaceholderText("Search by Name...")
        self.name_search.setFixedHeight(30)
        self.name_search.textChanged.connect(self.load_history)
        filter_layout.addWidget(QLabel("Name:"))
        filter_layout.addWidget(self.name_search)

        # Date filter
        self.date_filter = QDateEdit()
        self.date_filter.setCalendarPopup(True)
        self.date_filter.setDisplayFormat("yyyy-MM-dd")
        self.date_filter.setDate(QDate.currentDate())
        self.date_filter.dateChanged.connect(self.load_history)
        filter_layout.addWidget(QLabel("Date:"))
        filter_layout.addWidget(self.date_filter)

        # Restricted Only filter
        self.restricted_only = QCheckBox("Restricted Only")
        self.restricted_only.stateChanged.connect(self.load_history)
        filter_layout.addWidget(self.restricted_only)

        # Refresh button
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.setFixedHeight(30)
        refresh_btn.clicked.connect(self.load_history)
        filter_layout.addWidget(refresh_btn)

        self.layout.addLayout(filter_layout)

        # ---------------- TABLE ---------------- #
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Student ID", "Name", "Course", "Year & Section",
            "Scan Type", "Scanned At", "Violations", "Role"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setStyleSheet("background-color: white;")
        self.layout.addWidget(self.table)

        # Load initial data
        self.load_courses()
        self.load_history()

    # ---------------- Load Courses ---------------- #
    def load_courses(self):
        try:
            resp = supabase.table("students").select("course").execute()
            courses = sorted({s["course"] for s in resp.data if s.get("course")})
            self.course_filter.clear()
            self.course_filter.addItem("All Courses")
            self.course_filter.addItems(courses)
        except Exception as e:
            print("Failed to load courses:", e)
            self.course_filter.addItem("All Courses")

    # ---------------- Load History (FAST) ---------------- #
    def load_history(self):
        self.table.setRowCount(0)

        selected_course = self.course_filter.currentText()
        filter_date = self.date_filter.date().toString("yyyy-MM-dd")
        search_name = self.name_search.text().strip().lower()
        show_restricted_only = self.restricted_only.isChecked()

        try:
            # Fetch scanned QR history
            resp = supabase.table("scanned_qr") \
                .select("*") \
                .order("scanned_at", desc=True) \
                .execute()

            scans = resp.data or []

            # Fetch all students in one query
            student_ids = list({scan["student_id"] for scan in scans if scan.get("student_id")})
            students_resp = supabase.table("students") \
                .select("*") \
                .in_("id", student_ids) \
                .execute()
            students_data = {s["id"]: s for s in (students_resp.data or [])}

            row_idx = 0
            for scan in scans:
                student_id = scan.get("student_id")
                scan_type = scan.get("scan_type")
                scanned_at = scan.get("scanned_at")

                try:
                    dt = datetime.fromisoformat(scanned_at)
                    scanned_date = dt.strftime("%Y-%m-%d")
                    scanned_at_str = dt.strftime("%Y-%m-%d %I:%M %p")
                except:
                    continue

                # Date filter
                if scanned_date != filter_date:
                    continue

                student = students_data.get(student_id, {})
                name = student.get("name", "Unknown")
                course = student.get("course", "N/A")
                violations = student.get("violations", 0)

                # Name filter (case-insensitive)
                if search_name and search_name not in name.lower():
                    continue

                # Restricted only filter
                if show_restricted_only and violations < 3:
                    continue

                # Course filter
                if selected_course != "All Courses" and course != selected_course:
                    continue

                # Insert into table
                self.table.insertRow(row_idx)
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(student_id)))
                self.table.setItem(row_idx, 1, QTableWidgetItem(name))
                self.table.setItem(row_idx, 2, QTableWidgetItem(course))
                self.table.setItem(row_idx, 3, QTableWidgetItem(student.get("year_section", "N/A")))
                self.table.setItem(row_idx, 4, QTableWidgetItem(scan_type))
                self.table.setItem(row_idx, 5, QTableWidgetItem(scanned_at_str))
                self.table.setItem(row_idx, 6, QTableWidgetItem(str(violations)))
                self.table.setItem(row_idx, 7, QTableWidgetItem(student.get("role", "N/A")))
                row_idx += 1

        except Exception as e:
            print("Failed to load scanned history:", e)


# ---------------- MAIN ---------------- #
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ScannedHistoryWindow()
    window.show()
    sys.exit(app.exec_())
