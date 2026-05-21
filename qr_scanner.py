import sys, os, json, requests
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit,
    QHBoxLayout, QScrollArea, QGroupBox, QSizePolicy, QGridLayout
)
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt
from supabase import create_client
import qrcode
from httpx import ConnectError
from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtMultimedia import QSound
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtCore import QUrl


# ---------------- Supabase ---------------- #
SUPABASE_URL = "https://jmecrsgbzwnvinaoqeyz.supabase.co/"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImptZWNyc2diendudmluYW9xZXl6Iiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2ODE3OTUwNiwiZXhwIjoyMDgzNzU1NTA2fQ.dpVwstUgPuZ5BXE8QfKZvImLdFJ1pOQ7MS0VPO5x3-0"
BUCKET_NAME = "student_data"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
PH_TIMEZONE = timezone(timedelta(hours=8))  # Philippine time UTC+8



# ---------------- BASE PATH for PyInstaller ---------------- #
if getattr(sys, 'frozen', False):
    # Running as EXE
    BASE_PATH = Path(sys._MEIPASS)
else:
    # Running as script
    BASE_PATH = Path(__file__).parent


# ---------------- Local QR Cache ---------------- #
DATA_DIR = Path.home() / "StudentAppData"
DATA_DIR.mkdir(exist_ok=True)

def generate_qr(student, qr_type="id", save_path=None):
    """Generate QR code for student."""
    data = {
        "student_id": student["id"],
        "name": student.get("name"),
        "year_section": student.get("year_section"),
        "course": student.get("course"),
        "age": student.get("age"),
        "helmet_brand": student.get("helmet_brand"),
        "role": student.get("role"),
        "type": qr_type
    }
    qr_img = qrcode.make(json.dumps(data))
    if save_path:
        qr_img.save(save_path)
    return qr_img
# ---------------- QR Scanner Window ---------------- #
class QRScannerWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QR Code Scanner")
        self.setGeometry(50, 50, 1200, 700)
        self.setStyleSheet("background-color: #f0f2f5;")
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(15, 15, 15, 15)
        self.main_layout.setSpacing(12)

        # ---------------- TITLE ---------------- #
        title = QLabel("📷 QR Code Scanner")
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        self.main_layout.addWidget(title)

        # ---------------- INPUT FIELD ---------------- #
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Scan QR code here...")
        self.input_field.setFont(QFont("Segoe UI", 13))
        self.input_field.setFixedHeight(38)
        self.input_field.setStyleSheet("""
            QLineEdit {
                border: 1px solid #aaa;
                border-radius: 8px;
                padding-left: 10px;
                background-color: white;
            }
        """)
        self.input_field.returnPressed.connect(self.process_scan)
        self.main_layout.addWidget(self.input_field)
        self.input_field.setFocus()

        # ---------------- PROFILE + INFO ---------------- #
        profile_info_layout = QHBoxLayout()
        profile_info_layout.setSpacing(15)

        # Profile picture
        self.profile_pic_label = QLabel()
        self.profile_pic_label.setAlignment(Qt.AlignCenter)
        self.profile_pic_label.setFixedSize(140, 140)
        self.profile_pic_label.setStyleSheet(
            "background-color: white; border: 1px solid #ccc; border-radius: 10px;"
        )
        profile_info_layout.addWidget(self.profile_pic_label, 1)

        # Info labels
        info_box = QVBoxLayout()
        info_box.setSpacing(6)
        for attr in ["name", "course", "year", "age", "helmet", "role", "violation", "login_status"]:
            lbl = QLabel()
            lbl.setFont(QFont("Segoe UI", 11))
            setattr(self, f"{attr}_label", lbl)
            info_box.addWidget(lbl)
        profile_info_layout.addLayout(info_box, 2)
        self.main_layout.addLayout(profile_info_layout)

        # ---------------- QR CODE PREVIEW ---------------- #
        qr_layout = QHBoxLayout()
        qr_layout.setSpacing(25)
        self.helmet_qr_label = QLabel("Helmet QR")
        self.helmet_qr_label.setAlignment(Qt.AlignCenter)
        self.helmet_qr_label.setFixedSize(170, 170)
        self.helmet_qr_label.setStyleSheet(
            "background-color: white; border: 1px solid #ccc; border-radius: 10px;"
        )
        self.id_qr_label = QLabel("ID QR")
        self.id_qr_label.setAlignment(Qt.AlignCenter)
        self.id_qr_label.setFixedSize(170, 170)
        self.id_qr_label.setStyleSheet(
            "background-color: white; border: 1px solid #ccc; border-radius: 10px;"
        )
        qr_layout.addWidget(self.helmet_qr_label)
        qr_layout.addWidget(self.id_qr_label)
        self.main_layout.addLayout(qr_layout)

        # ---------------- GALLERY ---------------- #
        self.gallery_container = QScrollArea()
        self.gallery_container.setWidgetResizable(True)
        self.gallery_container.setStyleSheet("background-color: transparent; border: none;")
        self.gallery_container.setMaximumHeight(250)  # optimized for 1366x768

        gallery_widget = QWidget()
        self.gallery_layout = QGridLayout(gallery_widget)
        self.gallery_layout.setContentsMargins(8, 8, 8, 8)
        self.gallery_layout.setSpacing(18)
        self.gallery_groups = {}

        for i, cat in enumerate(["helmet", "plate", "motor"]):
            group = QGroupBox(f"{cat.capitalize()} Images")
            group.setStyleSheet("""
                QGroupBox {
                    font-weight: bold; font-size: 13px;
                    border: 1px solid #ccc;
                    border-radius: 8px;
                    margin-top: 10px;
                    background-color: #fff;
                }
            """)
            vbox = QVBoxLayout()
            vbox.setContentsMargins(8, 8, 8, 8)
            vbox.setSpacing(8)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setStyleSheet("background-color: #fafafa; border: none;")
            frame = QWidget()
            flow = QHBoxLayout(frame)
            flow.setContentsMargins(8, 8, 8, 8)
            flow.setSpacing(8)
            scroll.setWidget(frame)
            vbox.addWidget(scroll)
            group.setLayout(vbox)
            group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            self.gallery_groups[cat] = flow
            self.gallery_layout.addWidget(group, 0, i)

        self.gallery_container.setWidget(gallery_widget)
        self.main_layout.addWidget(self.gallery_container)

        # ---------------- FINALIZE ---------------- #
        self.setLayout(self.main_layout)

        # ---------------- ALARM ---------------- #
        # ---------------- ALARM ---------------- #
        alarm_path = BASE_PATH / "alarm.mp3"  # correct path for EXE or script
        self.alarm = QMediaPlayer()
        self.alarm.setMedia(QMediaContent(QUrl.fromLocalFile(str(alarm_path))))
        self.alarm.setVolume(80)



    # ---------------- SCAN PROCESS ---------------- #
    def process_scan(self):
        scanned_value = self.input_field.text().strip()
        self.input_field.clear()
        if not scanned_value:
            return

        try:
            data = json.loads(scanned_value)
            student_id = data.get("student_id")
            qr_type = data.get("type", "unknown")
        except:
            student_id = scanned_value
            qr_type = "unknown"

        if not student_id:
            self._show_invalid_qr()
            return

        # ---------------- Safe Supabase fetch ---------------- #
        try:
            student_resp = supabase.table("students").select("*").eq("id", student_id).single().execute()
            student = student_resp.data if student_resp.data else None
        except ConnectError:
            self._show_connection_error()
            return
        except Exception as e:
            self._show_unexpected_error(e)
            return

        if not student:
            self._show_not_found()
            return

        # ---------------- LOST HELMET CHECK ---------------- #
        try:
            lost_resp = supabase.table("lost_helmets") \
                .select("id, date_lost") \
                .eq("student_id", student_id) \
                .limit(1) \
                .execute()
            has_lost_helmet = bool(lost_resp.data)
        except Exception as e:
            print("Lost helmet check failed:", e)
            has_lost_helmet = False

        if has_lost_helmet:
            self._play_alarm()
            QMessageBox.warning(
                self,
                "🚨 LOST HELMET ALERT",
                f"""
⚠️ WARNING ⚠️

This student has a LOST HELMET record!

👤 Name: {student.get('name')}
🎓 Student ID: {student_id}
📅 Date Lost: {lost_resp.data[0].get('date_lost')}

Please settle this issue before allowing access.
"""
            )
            self.login_status_label.setText("🚨 LOST HELMET RECORD FOUND")
            return

        # ---------------- DISPLAY STUDENT INFO ---------------- #
        self.name_label.setText(f"Name: {student.get('name')}")
        self.course_label.setText(f"Course: {student.get('course')}")
        self.year_label.setText(f"Year & Section: {student.get('year_section')}")
        self.age_label.setText(f"Age: {student.get('age')}")
        self.helmet_label.setText(f"Helmet Brand: {student.get('helmet_brand')}")
        self.role_label.setText(f"Role: {student.get('role')}")
        self.violation_label.setText(f"Violations: {student.get('violations', 0)}")

        # ---------------- PROFILE IMAGE ---------------- #
        pix = QPixmap()
        profile_image = student.get("profile_image")
        try:
            if profile_image:
                if profile_image.startswith("http"):
                    pix.loadFromData(requests.get(profile_image, timeout=5).content)
                elif os.path.exists(profile_image):
                    pix.load(profile_image)
        except:
            pix = None

        if pix and not pix.isNull():
            self.profile_pic_label.setPixmap(pix.scaled(180, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.profile_pic_label.setText("No Profile Image")

        # ---------------- HANDLE QR TYPE ---------------- #
        violations = student.get("violations", 0)
        role = student.get("role")

        if violations >= 3:
            self.login_status_label.setText(f"🚫 ACCESS DENIED — RESTRICTED | Role: {role}")
            return

        if qr_type == "helmet":
            self.login_status_label.setText(f"✅ Logged in with Helmet QR | Role: {role}")
        elif qr_type == "id":
            violations += 1
            try:
                supabase.table("students").update({"violations": violations}).eq("id", student_id).execute()
            except ConnectError:
                self._show_connection_error()
                return
            except Exception as e:
                self._show_unexpected_error(e)
                return

            self.violation_label.setText(f"Violations: {violations}")

            if violations >= 3:
                self.login_status_label.setText(f"🚫 NOW RESTRICTED — ID QR ABUSE | Role: {role}")
                return
            else:
                self.login_status_label.setText(f"⚠️ ID QR USED — Violation Added | Role: {role}")

        # ---------------- SAVE SCAN LOG ---------------- #
        scanned_at = datetime.now(PH_TIMEZONE).strftime("%Y-%m-%d %H:%M:%S")
        try:
            supabase.table("scanned_qr").insert({
                "student_id": student_id,
                "scan_type": qr_type,
                "scanned_at": scanned_at
            }).execute()
        except ConnectError:
            self._show_connection_error()
            return
        except Exception as e:
            self._show_unexpected_error(e)
            return

        # ---------------- LOAD QR + GALLERY ---------------- #
        self._load_qr_images(student_id)
        self._load_gallery_images(student_id)


    # ---------------- LOAD QR ---------------- #
    def _load_qr_images(self, student_id):
        self.helmet_qr_label.setText("Helmet QR Not Found")
        self.id_qr_label.setText("ID QR Not Found")

        folder = DATA_DIR / student_id
        folder.mkdir(exist_ok=True)
        helmet_path = folder / "qr_helmet.png"
        id_path = folder / "qr_id.png"

        # Download from Supabase
        try:
            helmet_resp = supabase.storage.from_(BUCKET_NAME).download(f"{student_id}/qr_helmet.png")
            if helmet_resp.status_code == 200:
                with open(helmet_path, "wb") as f: f.write(helmet_resp.content)
        except:
            pass

        try:
            id_resp = supabase.storage.from_(BUCKET_NAME).download(f"{student_id}/qr_id.png")
            if id_resp.status_code == 200:
                with open(id_path, "wb") as f: f.write(id_resp.content)
        except:
            pass

        # Generate locally if missing
        try:
            student_resp = supabase.table("students").select("*").eq("id", student_id).single().execute()
            student = student_resp.data if student_resp.data else None
            if student:
                if not helmet_path.exists():
                    generate_qr(student, "helmet", helmet_path)
                if not id_path.exists():
                    generate_qr(student, "id", id_path)
        except:
            pass

        # Display
        for path, lbl in [(helmet_path, self.helmet_qr_label), (id_path, self.id_qr_label)]:
            if path.exists():
                pix = QPixmap(str(path))
                lbl.setPixmap(pix.scaled(220, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation))


    # ---------------- LOAD GALLERY ---------------- #
    def _load_gallery_images(self, student_id):
        # Clear old images
        for cat, layout in self.gallery_groups.items():
            while layout.count():
                item = layout.takeAt(0)
                if item.widget(): item.widget().deleteLater()

        try:
            images_resp = supabase.table("images").select("*").eq("student_id", student_id).execute()
            images = images_resp.data if images_resp.data else []

            images_by_cat = {}
            for img in images:
                cat = img.get("category")
                url = img.get("filename")
                if not cat or not url: continue
                images_by_cat.setdefault(cat, set()).add(url)

            for cat, urls in images_by_cat.items():
                if cat not in self.gallery_groups: continue
                layout = self.gallery_groups[cat]
                for url in urls:
                    try:
                        resp = requests.get(url, timeout=5)
                        if resp.status_code != 200: continue
                        pix = QPixmap()
                        pix.loadFromData(resp.content)
                        if pix.isNull(): continue
                        lbl = QLabel()
                        lbl.setPixmap(pix.scaled(130, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                        lbl.setFixedSize(130, 100)
                        lbl.setAlignment(Qt.AlignCenter)
                        lbl.setStyleSheet("border: 1px solid #ccc; border-radius: 5px; background: white;")
                        layout.addWidget(lbl)
                    except:
                        continue
                layout.setAlignment(Qt.AlignHCenter)
        except Exception as e:
            print("Failed to load gallery images:", e)


    # ---------------- ERROR HANDLERS ---------------- #
    def _show_invalid_qr(self):
        self.name_label.setText("Name: Invalid QR")
        self.login_status_label.setText("❌ Invalid QR Code")
        self.profile_pic_label.setText("-")
        self.helmet_qr_label.clear()
        self.id_qr_label.clear()

    def _show_not_found(self):
        self.name_label.setText("Name: Not found")
        self.login_status_label.setText("❌ Student not found")
        self.profile_pic_label.setText("-")
        self.helmet_qr_label.clear()
        self.id_qr_label.clear()

    def _show_connection_error(self):
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("Connection Error")
        msg.setText("Please check your internet connection")
        msg.exec_()

    def _show_unexpected_error(self, e):
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Critical)
        msg.setWindowTitle("Error")
        msg.setText(f"An unexpected error occurred:\n{str(e)}")
        msg.exec_()

    # ---------------- ALARM ---------------- #

    # Initialize MP3 alarm
   

    

    def _play_alarm(self):
        self.alarm.stop()  # ensure it restarts if already playing
        self.alarm.play()


    def _stop_alarm(self):
        self.alarm.stop()



                      # ---------------- ALARM ---------------- #
 
# ---------------- MAIN ---------------- #
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = QRScannerWindow()
    window.show()
    sys.exit(app.exec_())
