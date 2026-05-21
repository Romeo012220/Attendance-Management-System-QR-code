import os, sys, json, requests, httpx
from datetime import datetime
from PyQt5.QtWidgets import *
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt
from supabase_client import supabase, BUCKET_NAME

from PIL import Image
import qrcode
from io import BytesIO


# ---------------- Helper Functions ---------------- #
def generate_qr_image(data_dict, size=400):
    qr = qrcode.QRCode(box_size=10, border=2)
    qr.add_data(json.dumps(data_dict))
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    img = img.resize((size, size), Image.NEAREST)
    return img


def pil_image_to_qpixmap(pil_img):
    buf = BytesIO()
    pil_img.save(buf, format="PNG")
    pix = QPixmap()
    pix.loadFromData(buf.getvalue())
    return pix


def upload_file_to_supabase(local_path, remote_path):
    if not os.path.exists(local_path):
        raise FileNotFoundError(f"File does not exist: {local_path}")
    try:
        storage = supabase.storage.from_(BUCKET_NAME)
        try:
            storage.remove([remote_path])
        except Exception:
            pass
        with open(local_path, "rb") as f:
            storage.upload(remote_path, f, {"cacheControl": "3600"})
        return storage.get_public_url(remote_path)
    except httpx.ConnectError:
        QMessageBox.warning(None, "🌐 No Connection", "Please check your internet connection.")
        return None
    except Exception as e:
        QMessageBox.critical(None, "Upload Failed", str(e))
        return None


# ---------------- Student Registration (Responsive) ---------------- #
class StudentRegistration(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🎓 Register New Student (Online)")
        self.setMinimumSize(1024, 600)
        self.showMaximized()

        self.profile_image_path = None
        self.helmet_images, self.plate_images, self.motor_images = [], [], []

        self.setup_ui()

    # ---------------- UI ---------------- #
    def setup_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)

        container = QWidget()
        scroll.setWidget(container)

        main_layout = QHBoxLayout(container)
        main_layout.setSpacing(20)

        root_layout = QVBoxLayout(self)
        root_layout.addWidget(scroll)

        # ---------------- LEFT PANEL ---------------- #
        form_group = QGroupBox("Student Information")
        form_group.setStyleSheet("QGroupBox { font-size: 13pt; font-weight: bold; }")

        form_layout = QFormLayout()
        form_layout.setVerticalSpacing(14)

        self.student_id_input = QLineEdit()
        self.name_input = QLineEdit()
        self.year_section_input = QLineEdit()
        self.year_section_input.setPlaceholderText("e.g., 3-Section A")

        self.course_input = QComboBox()
        self.course_input.addItems([
            "College of Criminal Justice Education",
            "Polytechnic School- BSIT",
            "College of Education",
            "Diploma in Agriculture Science BSA Program",
            "Bachelor of Science in Information Technology",
            "Bachelor of Science in Hospitality Management"
        ])

        self.age_input = QSpinBox()
        self.age_input.setRange(10, 99)

        self.helmet_brand_input = QLineEdit()

        self.role_dropdown = QComboBox()
        self.role_dropdown.addItems(["Back Ride", "Driver"])

        form_layout.addRow("Student ID#:", self.student_id_input)
        form_layout.addRow("Full Name:", self.name_input)
        form_layout.addRow("Year & Section:", self.year_section_input)
        form_layout.addRow("Course:", self.course_input)
        form_layout.addRow("Age:", self.age_input)
        form_layout.addRow("Helmet Brand:", self.helmet_brand_input)
        form_layout.addRow("Role:", self.role_dropdown)

        form_group.setLayout(form_layout)
        main_layout.addWidget(form_group, 2)

        # ---------------- RIGHT PANEL ---------------- #
        right_layout = QVBoxLayout()
        right_layout.setSpacing(20)

        # Profile Image
        self.profile_preview = QLabel("No Image Selected")
        self.profile_preview.setMinimumSize(180, 180)
        self.profile_preview.setAlignment(Qt.AlignCenter)
        self.profile_preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.profile_preview.setStyleSheet("border:2px dashed #999; color:#666;")

        self.profile_btn = QPushButton("📷 Select Profile Image")
        self.profile_btn.clicked.connect(self.select_profile_image)

        profile_box = QGroupBox("Profile Picture")
        profile_layout = QVBoxLayout()
        profile_layout.addWidget(self.profile_preview)
        profile_layout.addWidget(self.profile_btn)
        profile_box.setLayout(profile_layout)

        right_layout.addWidget(profile_box)

        # Image Groups
        def build_group(title, upload_fn, clear_fn):
            group = QGroupBox(title)
            v = QVBoxLayout()

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)

            container = QWidget()
            layout = QVBoxLayout(container)
            layout.setAlignment(Qt.AlignTop)
            scroll.setWidget(container)

            upload_btn = QPushButton("Upload Images")
            clear_btn = QPushButton("Clear Images")

            upload_btn.clicked.connect(upload_fn)
            clear_btn.clicked.connect(clear_fn)

            v.addWidget(scroll)
            v.addWidget(upload_btn)
            v.addWidget(clear_btn)
            group.setLayout(v)

            return group, layout, scroll

        helmet_group, self.helmet_layout, self.helmet_scroll = build_group(
            "Helmet Images", self.select_helmet_images, self.clear_helmet_images
        )
        plate_group, self.plate_layout, self.plate_scroll = build_group(
            "Plate Images", self.select_plate_images, self.clear_plate_images
        )
        motor_group, self.motor_layout, self.motor_scroll = build_group(
            "Motor Images", self.select_motor_images, self.clear_motor_images
        )

        right_layout.addWidget(helmet_group)
        right_layout.addWidget(plate_group)
        right_layout.addWidget(motor_group)

        # Register Button
        self.btn_register = QPushButton("✅ Register Student & Generate QR")
        self.btn_register.setMinimumHeight(50)
        self.btn_register.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_register.clicked.connect(self.register_student)
        self.btn_register.setStyleSheet("""
            QPushButton {
                font-size: 14pt;
                background-color: #0078d7;
                color: white;
                border-radius: 10px;
            }
            QPushButton:hover { background-color: #005a9e; }
        """)

        right_layout.addWidget(self.btn_register)

        main_layout.addLayout(right_layout, 3)

    # ---------------- Image Handlers ---------------- #
    def set_preview_pixmap(self, label, path):
        pix = QPixmap(path)
        if not pix.isNull():
            label.setPixmap(
                pix.scaled(label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

    def select_profile_image(self):
        file, _ = QFileDialog.getOpenFileName(self, "Select Profile", "", "Images (*.png *.jpg *.jpeg)")
        if file:
            self.profile_image_path = file
            self.set_preview_pixmap(self.profile_preview, file)

    def select_helmet_images(self): self._select_images(self.helmet_images, self.helmet_layout, self.helmet_scroll)
    def select_plate_images(self): self._select_images(self.plate_images, self.plate_layout, self.plate_scroll)
    def select_motor_images(self): self._select_images(self.motor_images, self.motor_layout, self.motor_scroll)

    def _select_images(self, target_list, layout, scroll):
        files, _ = QFileDialog.getOpenFileNames(self, "Select Images", "", "Images (*.png *.jpg *.jpeg)")
        for f in files:
            if f not in target_list:
                target_list.append(f)
                lbl = QLabel()
                lbl.setMinimumHeight(120)
                lbl.setPixmap(QPixmap(f).scaled(300, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                layout.addWidget(lbl)
                scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())

    def clear_helmet_images(self): self._clear_images(self.helmet_images, self.helmet_layout)
    def clear_plate_images(self): self._clear_images(self.plate_images, self.plate_layout)
    def clear_motor_images(self): self._clear_images(self.motor_images, self.motor_layout)

    def _clear_images(self, target_list, layout):
        target_list.clear()
        while layout.count():
            w = layout.takeAt(0).widget()
            if w:
                w.deleteLater()

    # ---------------- REGISTER STUDENT ---------------- #
    def register_student(self):
        if not self.student_id_input.text().strip() or not self.name_input.text().strip() or not self.profile_image_path:
            QMessageBox.warning(self, "⚠️ Missing Data", "Student ID, name, and profile image are required!")
            return

        student_id = self.student_id_input.text().strip()

        try:
            profile_url = upload_file_to_supabase(self.profile_image_path, f"{student_id}/profile.png")

            existing = supabase.table("students").select("id").eq("id", student_id).execute().data
            if existing:
                QMessageBox.warning(self, "⚠️ Duplicate ID", "Student ID already exists!")
                return

            supabase.table("students").insert({
                "id": student_id,
                "name": self.name_input.text(),
                "year_section": self.year_section_input.text(),
                "course": self.course_input.currentText(),
                "age": self.age_input.value(),
                "helmet_brand": self.helmet_brand_input.text(),
                "profile_image": profile_url,
                "role": self.role_dropdown.currentText(),
                "created_at": datetime.now().isoformat(),
                "violations": 0
            }).execute()

            def upload_images(images, category):
                for idx, img in enumerate(images, 1):
                    url = upload_file_to_supabase(img, f"{student_id}/{category}_{idx}.png")
                    supabase.table("images").insert({
                        "student_id": student_id,
                        "category": category,
                        "filename": url
                    }).execute()

            upload_images(self.helmet_images, "helmet")
            upload_images(self.plate_images, "plate")
            upload_images(self.motor_images, "motor")

            QMessageBox.information(self, "✅ Success", "Student registered successfully!")
            self.clear_inputs()

        except Exception as e:
            QMessageBox.critical(self, "❌ Error", str(e))

    def clear_inputs(self):
        self.student_id_input.clear()
        self.name_input.clear()
        self.year_section_input.clear()
        self.course_input.setCurrentIndex(0)
        self.age_input.setValue(18)
        self.helmet_brand_input.clear()
        self.role_dropdown.setCurrentIndex(0)
        self.profile_preview.setText("No Image Selected")
        self.profile_image_path = None
        self.clear_helmet_images()
        self.clear_plate_images()
        self.clear_motor_images()
