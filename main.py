import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QLabel,
    QSpacerItem, QSizePolicy, QHBoxLayout, QFrame
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer
from datetime import datetime, timezone, timedelta

# Import your modules
from student_registration import StudentRegistration
from registered_students import RegisteredStudents
from qr_scanner import QRScannerWindow
from losthelmet import LostHelmetWindow
from losthelmetrecord_window import LostHelmetRecordWindow
from scanned_history import ScannedHistoryWindow
from utils import ensure_dirs, init_db

PH_TIMEZONE = timezone(timedelta(hours=8))


class WelcomePage(QWidget):
    def __init__(self):
        super().__init__()
        ensure_dirs()
        init_db()

        # ---------- WINDOW SETUP ----------
        self.setWindowTitle("Anti-Theft and Monitoring System for Motorcycle Helmet")
        self.setMinimumSize(1024, 600)   # Works even on old monitors
        self.showMaximized()             # FULL SCREEN RESPONSIVE

        self.setStyleSheet("""
            QWidget {
                background-color: #fff0f5;
                font-family: 'Segoe UI';
            }
        """)

        # ---------- MAIN LAYOUT ----------
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(25)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setAlignment(Qt.AlignTop)

        # ---------- TITLE ----------
        self.welcome_label = QLabel("Anti-Theft and Monitoring System for Motorcycle Helmet")
        self.welcome_label.setFont(QFont("Segoe UI", 24, QFont.Bold))
        self.welcome_label.setAlignment(Qt.AlignCenter)
        self.welcome_label.setStyleSheet("color: #1f2d3d;")
        main_layout.addWidget(self.welcome_label)

        # ---------- TIME ----------
        self.time_label = QLabel()
        self.time_label.setFont(QFont("Segoe UI", 12))
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setStyleSheet("color: #555;")
        main_layout.addWidget(self.time_label)

        timer = QTimer(self)
        timer.timeout.connect(self.update_time)
        timer.start(1000)
        self.update_time()

        main_layout.addStretch(1)

        # ---------- CARD ----------
        button_frame = QFrame()
        button_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        button_frame.setMaximumWidth(900)  # Prevent too wide on big monitors
        button_frame.setStyleSheet("""
            QFrame {
                background-color: #ffffff;
                border-radius: 18px;
                border: 1px solid #dcdcdc;
                padding: 25px;
            }
        """)

        frame_layout = QVBoxLayout(button_frame)
        frame_layout.setSpacing(16)
        frame_layout.setContentsMargins(30, 30, 30, 30)

        # ---------- BUTTON STYLE ----------
        btn_style = """
            QPushButton {
                font-size: 14pt;
                padding: 14px;
                border-radius: 10px;
                background-color: #2e86de;
                color: white;
            }
            QPushButton:hover {
                background-color: #1b5fad;
            }
            QPushButton:pressed {
                background-color: #164a82;
            }
        """

        def add_button(text, callback, emoji=""):
            btn = QPushButton(f"{emoji}  {text}")
            btn.setStyleSheet(btn_style)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.clicked.connect(callback)
            frame_layout.addWidget(btn)

        # ---------- BUTTONS ----------
        add_button("Register New Student", self.open_registration, "➕")
        add_button("View Registered Students", self.open_registered, "📋")
        add_button("Open QR Scanner", self.open_qr_scanner, "📷")
        add_button("Scanned QR History", self.open_scanned_history, "🕑")
        add_button("Report Lost Helmet", self.open_lost_helmet, "🪖")
        add_button("Lost Helmet Records", self.open_lost_helmet_record, "📁")

        # ---------- CENTER CARD ----------
        center_layout = QHBoxLayout()
        center_layout.addStretch()
        center_layout.addWidget(button_frame)
        center_layout.addStretch()

        main_layout.addLayout(center_layout)
        main_layout.addStretch(2)

    # ---------- METHODS ----------
    def update_time(self):
        self.time_label.setText(
            f"🕒  {datetime.now(PH_TIMEZONE).strftime('%B %d, %Y • %I:%M:%S %p')}"
        )

    def open_registration(self):
        self.reg_win = StudentRegistration()
        self.reg_win.showMaximized()

    def open_registered(self):
        self.stud_win = RegisteredStudents()
        self.stud_win.showMaximized()

    def open_qr_scanner(self):
        self.qr_win = QRScannerWindow()
        self.qr_win.showMaximized()

    def open_scanned_history(self):
        self.history_win = ScannedHistoryWindow()
        self.history_win.showMaximized()

    def open_lost_helmet(self):
        self.lost_win = LostHelmetWindow()
        self.lost_win.exec_()

    def open_lost_helmet_record(self):
        self.lost_record_win = LostHelmetRecordWindow()
        self.lost_record_win.exec_()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # More consistent across monitors
    w = WelcomePage()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
