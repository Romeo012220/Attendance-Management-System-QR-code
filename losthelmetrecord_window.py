import os
import requests
from datetime import datetime
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QMessageBox, QHBoxLayout, QLabel, QFormLayout,
    QDialogButtonBox, QGroupBox, QScrollArea, QWidget, QGridLayout,
    QHeaderView, QLineEdit, QTextEdit
)
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt
from supabase import create_client

# --- Supabase Config ---
SUPABASE_URL = "https://jmecrsgbzwnvinaoqeyz.supabase.co/"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImptZWNyc2diendudmluYW9xZXl6Iiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2ODE3OTUwNiwiZXhwIjoyMDgzNzU1NTA2fQ.dpVwstUgPuZ5BXE8QfKZvImLdFJ1pOQ7MS0VPO5x3-0"
BUCKET_NAME = "student_data"
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

class LostHelmetRecordWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🎓 Lost Helmet Records")
        self.resize(1150, 680)  # better fit for 1366x768
        self.setStyleSheet("""
            QDialog { background-color: #f5f8fb; }
            QLabel { color: #2e2e2e; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # --- Title ---
        title = QLabel("📋 Lost Helmet Records")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Segoe UI", 17, QFont.Bold))
        title.setStyleSheet("color: #005a9e; margin-bottom: 10px;")
        layout.addWidget(title)

        # --- Search bar ---
        search_layout = QHBoxLayout()
        search_label = QLabel("🔍 Search (Name or Student ID):")
        search_label.setFont(QFont("Segoe UI", 10))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Type to search...")
        self.search_input.setStyleSheet("""
            QLineEdit {
                padding: 6px;
                border: 1px solid #ccc;
                border-radius: 6px;
                font-size: 10pt;
                background-color: white;
            }
            QLineEdit:focus {
                border: 1px solid #0078d7;
                box-shadow: 0 0 5px rgba(0,120,215,0.3);
            }
        """)
        self.search_input.textChanged.connect(self.filter_records)
        search_layout.addWidget(search_label, 1)
        search_layout.addWidget(self.search_input, 3)
        layout.addLayout(search_layout)

        # --- Table ---
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Student ID", "Student Name", "Year & Section",
            "Course", "Helmet Brand", "Details", "Date Lost"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #ffffff;
                alternate-background-color: #f1f6fb;
                border: 1px solid #d0d0d0;
                gridline-color: #d0d0d0;
                font-size: 10pt;
            }
            QHeaderView::section {
                background-color: #0078d7;
                color: white;
                padding: 4px;
                font-weight: bold;
                border: none;
            }
        """)
        self.table.setHorizontalScrollMode(QTableWidget.ScrollPerPixel)
        self.table.setWordWrap(False)
        layout.addWidget(self.table, stretch=1)

        # --- Buttons ---
        btn_layout = QHBoxLayout()
        self.btn_refresh = QPushButton("🔄 Refresh")
        self.btn_delete = QPushButton("🗑️ Delete Selected")
        self.btn_close = QPushButton("❌ Close")
        for btn in (self.btn_refresh, self.btn_delete, self.btn_close):
            btn.setMinimumHeight(35)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #0078d7;
                    color: white;
                    border-radius: 6px;
                    padding: 6px 14px;
                    font-size: 10pt;
                    font-weight: bold;
                }
                QPushButton:hover { background-color: #005a9e; }
            """)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_close)
        layout.addLayout(btn_layout)

        # --- Connect events ---
        self.btn_refresh.clicked.connect(self.load_records)
        self.btn_close.clicked.connect(self.close)
        self.btn_delete.clicked.connect(self.delete_selected_record)
        self.table.cellDoubleClicked.connect(self.show_student_info)

        # Load data
        self.all_records = []
        self.load_records()

    # === Load records ===
    def load_records(self):
        self.all_records = []
        try:
            resp = supabase.table("lost_helmets").select("*").order("id", desc=True).execute()
            self.all_records = [
                (
                    r.get("id"),
                    r.get("student_id"),
                    r.get("student_name"),
                    r.get("year_section"),
                    r.get("course"),
                    r.get("helmet_brand"),
                    r.get("details"),
                    r.get("date_lost")
                ) for r in resp.data
            ]
        except Exception as e:
            QMessageBox.warning(self, "Supabase Error", f"Failed to fetch records.\n{e}")

        self.display_records([r[1:] for r in self.all_records])

    # === Display table ===
    def display_records(self, records):
        self.table.setRowCount(len(records))
        for r_idx, r_data in enumerate(records):
            for c_idx, c_data in enumerate(r_data):
                item = QTableWidgetItem(str(c_data))
                item.setFlags(item.flags() ^ Qt.ItemIsEditable)
                self.table.setItem(r_idx, c_idx, item)

    # === Search filter ===
    def filter_records(self):
        query = self.search_input.text().strip().lower()
        if not query:
            self.display_records([r[1:] for r in self.all_records])
            return
        filtered = [r for r in self.all_records if query in str(r[1]).lower() or query in str(r[2]).lower()]
        self.display_records([r[1:] for r in filtered])

    # === Delete record ===
    def delete_selected_record(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "No Selection", "⚠️ Please select a record to delete.")
            return
        student_id = self.table.item(selected_row, 0).text()
        student_name = self.table.item(selected_row, 1).text()
        confirm = QMessageBox.question(
            self, "Confirm Delete",
            f"🗑️ Are you sure you want to delete this record?\n\n👤 {student_name}\n🎓 ID: {student_id}",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return
        try:
            supabase.table("lost_helmets").delete().eq("student_id", student_id).execute()
        except Exception as e:
            QMessageBox.warning(self, "Supabase Error", f"Failed to delete record.\n{e}")
        QMessageBox.information(self, "Deleted", f"✅ Record for {student_name} deleted successfully.")
        self.load_records()

    # === Show details popup ===
    def show_student_info(self, row, column):
        record = {self.table.horizontalHeaderItem(c).text(): self.table.item(row, c).text()
                  for c in range(self.table.columnCount())}
        student_id = record.get("Student ID", "")

        info_dialog = QDialog(self)
        info_dialog.setWindowTitle(f"👤 Student Details - {record.get('Student Name', '')}")
        info_dialog.resize(900, 650)  # fit for 1366x768

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        v_layout = QVBoxLayout(container)
        v_layout.setContentsMargins(8, 8, 8, 8)
        v_layout.setSpacing(10)

        # --- Header ---
        title = QLabel(f"Student Details - {record.get('Student Name', '')}")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #005a9e; margin-bottom: 8px;")
        v_layout.addWidget(title)

        # --- Info group ---
        info_group = QGroupBox("📄 Information")
        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignRight)
        form_layout.setSpacing(6)
        for key in ["Student ID", "Student Name", "Year & Section", "Course", "Helmet Brand", "Date Lost"]:
            lbl = QLabel(record.get(key, ""))
            lbl.setWordWrap(True)
            lbl.setFont(QFont("Segoe UI", 10))
            form_layout.addRow(f"{key}:", lbl)

        details_box = QTextEdit()
        details_box.setReadOnly(True)
        details_box.setText(record.get("Details", "").strip() or "No additional details provided.")
        details_box.setMinimumHeight(100)
        form_layout.addRow("Full Details:", details_box)

        info_group.setLayout(form_layout)
        v_layout.addWidget(info_group)

        # --- Images ---
        img_group = QGroupBox("🖼️ Related Photos")
        img_layout = QGridLayout()
        img_group.setLayout(img_layout)
        img_group.setStyleSheet("margin-top: 5px;")
        def resolve_image_path(filename):
            if not filename: return None
            if filename.startswith("http"): return filename
            try:
                url_resp = supabase.storage.from_(BUCKET_NAME).get_public_url(filename)
                return url_resp.get("publicUrl") if isinstance(url_resp, dict) else url_resp
            except: return None
        def add_photo(title, path_or_url):
            widget = QWidget()
            layout = QVBoxLayout(widget)
            layout.setSpacing(4)
            label_title = QLabel(f"<b>{title}</b>")
            label_title.setAlignment(Qt.AlignCenter)
            layout.addWidget(label_title)
            label_img = QLabel()
            label_img.setAlignment(Qt.AlignCenter)
            label_img.setFixedSize(200, 200)  # smaller for fitting
            pixmap = None
            if path_or_url:
                try:
                    if path_or_url.startswith("http"):
                        r = requests.get(path_or_url, timeout=10)
                        if r.status_code == 200:
                            pixmap = QPixmap()
                            pixmap.loadFromData(r.content)
                    elif os.path.exists(path_or_url):
                        pixmap = QPixmap(path_or_url)
                except: pass
            if pixmap:
                label_img.setPixmap(pixmap.scaled(label_img.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                label_img.setText("No Image")
                label_img.setStyleSheet("color: gray; border: 1px dashed #ccc;")
            layout.addWidget(label_img)
            return widget

        profile_file = helmet_file = None
        try:
            s_resp = supabase.table("students").select("profile_image").eq("id", student_id).execute()
            if s_resp.data and s_resp.data[0].get("profile_image"):
                profile_file = resolve_image_path(s_resp.data[0]["profile_image"])
            h_resp = supabase.table("images").select("filename").eq("student_id", student_id).eq("category", "helmet").limit(1).execute()
            if h_resp.data and h_resp.data[0].get("filename"):
                helmet_file = resolve_image_path(h_resp.data[0]["filename"])
        except Exception as e:
            print("Error fetching images:", e)

        img_layout.addWidget(add_photo("👤 Profile Photo", profile_file), 0, 0)
        img_layout.addWidget(add_photo("⛑️ Registered Helmet", helmet_file), 0, 1)
        v_layout.addWidget(img_group)

        # --- Close ---
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(info_dialog.reject)
        v_layout.addWidget(buttons)

        scroll.setWidget(container)
        info_dialog.setLayout(QVBoxLayout())
        info_dialog.layout().addWidget(scroll)
        info_dialog.exec_()
