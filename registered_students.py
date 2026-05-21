import os, io, json, requests
from pathlib import Path
from functools import partial
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QPushButton, QDialog, QLabel, QGroupBox,
    QHBoxLayout, QDialogButtonBox, QScrollArea, QGridLayout, QSpacerItem,
    QSizePolicy, QLineEdit, QComboBox
)
from PyQt5.QtGui import QPixmap, QColor, QFont
from PyQt5.QtCore import Qt, QSize
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import httpx
import qrcode
from supabase import create_client
from concurrent.futures import ThreadPoolExecutor
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from pathlib import Path
from PyQt5.QtWidgets import QMessageBox

# ---------------- Supabase ---------------- #
SUPABASE_URL = "https://jmecrsgbzwnvinaoqeyz.supabase.co/"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImptZWNyc2diendudmluYW9xZXl6Iiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2ODE3OTUwNiwiZXhwIjoyMDgzNzU1NTA2fQ.dpVwstUgPuZ5BXE8QfKZvImLdFJ1pOQ7MS0VPO5x3-0"
BUCKET_NAME = "student_data"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------------- Local Cache ---------------- #
DATA_DIR = Path.home() / "StudentAppData"
DATA_DIR.mkdir(exist_ok=True)

# ---------------- QR Helper ---------------- #
def generate_qr(student, qr_type="id", save_path=None):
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

def save_pix_to_pdf(c, pix: QPixmap, x, y, w, h):
    buf = io.BytesIO()
    pix.save(buf, "PNG")
    buf.seek(0)
    c.drawImage(buf, x, y, width=w, height=h)

# ---------------- Image Viewer ---------------- #
class ImageViewerDialog(QDialog):
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Image Viewer")
        self.resize(800, 600)
        layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)
        container = QWidget()
        vbox = QVBoxLayout(container)
        scroll.setWidget(container)
        self.img_label = QLabel()
        self.img_label.setAlignment(Qt.AlignCenter)
        vbox.addWidget(self.img_label)
        pix = QPixmap()
        try:
            if image_path.startswith("http"):
                data = requests.get(image_path).content
                pix.loadFromData(data)
            elif os.path.exists(image_path):
                pix.load(image_path)
        except:
            pix = None
        if pix and not pix.isNull():
            self.img_label.setPixmap(pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.img_label.setText("Image not found")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.img_label.pixmap():
            self.img_label.setPixmap(self.img_label.pixmap().scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

# ---------------- Student Info Dialog ---------------- #
class StudentInfoDialog(QDialog):
    def __init__(self, student, images_by_cat, parent=None):
        super().__init__(parent)
        self.student = student
        self.images_by_cat = images_by_cat or {}
        self.inputs = {}

        self.profile_path = student.get("profile_image")
        self.qr_folder = DATA_DIR / student["id"]
        self.qr_folder.mkdir(exist_ok=True)
        self.qr_paths = {
            "helmet": self.qr_folder / "qr_helmet.png",
            "id": self.qr_folder / "qr_id.png"
        }

        self.setWindowTitle(f"Student Info - {student['name']}")
        self.setMinimumSize(900, 600)
        self.setMaximumSize(1200, 700)   # fits 1366x768 safely
        self.resize(1100, 680)

        outer_layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        outer_layout.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)
        self.main_layout = QVBoxLayout(content)

        self.profile_lbl = QLabel(alignment=Qt.AlignCenter)
        self.profile_lbl.setStyleSheet(
            "border:1px solid #dcdcdc; border-radius:8px; padding:4px;"
        )
        self.main_layout.addWidget(self.profile_lbl, alignment=Qt.AlignHCenter)

        self._build_info_grid()
        self._build_qr_codes()
        self.gallery_groups = {}
        self._build_galleries()

        # ---- Buttons ----
        bottom = QHBoxLayout()
        bottom.addItem(QSpacerItem(10, 10, QSizePolicy.Expanding, QSizePolicy.Minimum))

        self.edit_btn = QPushButton("Edit")
        self.save_btn = QPushButton("Save")
        self.save_btn.setDisabled(True)

        self.edit_btn.clicked.connect(self.enable_editing)
        self.save_btn.clicked.connect(self.save_changes)

        close_btns = QDialogButtonBox(QDialogButtonBox.Close)
        close_btns.rejected.connect(self.reject)

        bottom.addWidget(self.edit_btn)
        bottom.addWidget(self.save_btn)
        bottom.addWidget(close_btns)

        self.main_layout.addLayout(bottom)

        self._update_images()

        

    # ---------- Student Info ----------
    def _build_info_grid(self):
        info_group = QGroupBox("Student Information")
        layout = QGridLayout()

        fields = [
            "id", "name", "year_section", "course",
            "age", "helmet_brand", "role", "created_at", "status"
        ]

        for i, k in enumerate(fields):
            label = QLabel(k.replace("_", " ").capitalize() + ":")
            label.setFont(QFont("Arial", 10, QFont.Bold))

            if k == "role":
                w = QComboBox()
                w.addItems(["Driver", "Back Ride"])

                current_role = str(self.student.get(k, "Driver"))
                if current_role not in ["Driver", "Back Ride"]:
                    current_role = "Driver"

                w.setCurrentText(current_role)
                

                
            elif k == "status":
                w = QComboBox()
                w.addItems(["Active", "Restricted"])
                w.setCurrentText(
                    "Restricted" if self.student.get("violations", 0) >= 3 else "Active"
                )
            else:
                w = QLineEdit(str(self.student.get(k, "")))

            w.setDisabled(True)
            self.inputs[k] = w

            layout.addWidget(label, i // 2, (i % 2) * 2, alignment=Qt.AlignRight)
            layout.addWidget(w, i // 2, (i % 2) * 2 + 1)

        info_group.setLayout(layout)
        self.main_layout.addWidget(info_group)

    # ---------- QR ----------
    def _build_qr_codes(self):
        group = QGroupBox("QR Codes")
        layout = QHBoxLayout()
        self.qr_labels = {}

        for key, title in [("helmet", "Helmet QR"), ("id", "ID QR")]:
            v = QVBoxLayout()
            lbl = QLabel(alignment=Qt.AlignCenter)
            lbl.setStyleSheet("border:1px solid #eee; padding:6px;")
            t = QLabel(title, alignment=Qt.AlignCenter)
            t.setFont(QFont("Arial", 10, QFont.Bold))
            v.addWidget(lbl)
            v.addWidget(t)
            layout.addLayout(v)
            self.qr_labels[key] = lbl

        group.setLayout(layout)
        self.main_layout.addWidget(group)

    # ---------- Galleries ----------
    def _build_galleries(self):
        for cat in ["helmet", "plate", "motor"]:
            self._build_gallery(cat)

    def _build_gallery(self, category):
        paths = list(dict.fromkeys(self.images_by_cat.get(category, [])))
        if not paths:
            return

        group = QGroupBox(f"{category.capitalize()} Images")
        v = QVBoxLayout()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedHeight(140)

        frame = QWidget()
        h = QHBoxLayout(frame)
        h.setAlignment(Qt.AlignHCenter)

        for p in paths:
            pix = QPixmap()
            try:
                if p.startswith("http"):
                    pix.loadFromData(requests.get(p).content)
                elif os.path.exists(p):
                    pix.load(p)
            except:
                pass

            if not pix.isNull():
                lbl = QLabel()
                lbl.setObjectName("gallery_img")
                lbl.path = p
                lbl.setFixedSize(self._scaled_size_for_gallery())

                lbl.setPixmap(pix.scaled(lbl.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
                lbl.setCursor(Qt.PointingHandCursor)
                lbl.mousePressEvent = partial(self.open_full_image, p)
                h.addWidget(lbl)

        frame.setLayout(h)
        scroll.setWidget(frame)
        v.addWidget(scroll)
        group.setLayout(v)
        self.main_layout.addWidget(group)

    # ---------- Edit Logic ----------
    def enable_editing(self):
        for k, w in self.inputs.items():
           if k != "created_at":
               w.setDisabled(False)

        self.edit_btn.setDisabled(True)
        self.save_btn.setDisabled(False)



    def save_changes(self):
        old_id = self.student["id"]
        new_id = self.inputs["id"].text().strip()

        if not new_id:
            QMessageBox.warning(self, "Invalid ID", "Student ID cannot be empty.")
            return

        data = {}

        for k, w in self.inputs.items():
            if k in ["created_at", "status"]:
                continue
            data[k] = w.currentText() if isinstance(w, QComboBox) else w.text()

        # 🔥 THIS IS THE MISSING PIECE
        status_text = self.inputs["status"].currentText()
        data["violations"] = 3 if status_text == "Restricted" else 0



        try:
            supabase.table("students") \
                .update(data) \
                .eq("id", old_id) \
                .execute()

            if new_id != old_id:
                supabase.table("images") \
                    .update({"student_id": new_id}) \
                    .eq("student_id", old_id) \
                    .execute()

                old_folder = DATA_DIR / old_id
                new_folder = DATA_DIR / new_id
                if old_folder.exists():
                    old_folder.rename(new_folder)

                self.student["id"] = new_id
                generate_qr(self.student, "helmet", new_folder / "qr_helmet.png")
                generate_qr(self.student, "id", new_folder / "qr_id.png")

            QMessageBox.information(self, "Saved", "Student updated successfully.")

            for w in self.inputs.values():
                w.setDisabled(True)

            self.edit_btn.setDisabled(False)
            self.save_btn.setDisabled(True)
            self.accept()

        except Exception as e:
            QMessageBox.warning(self, "Error", str(e))


        



    # ---------- Images ----------
    def _scaled_size_for_profile(self):
        w = max(120, int(self.width() * 0.18))
        return QSize(w, w)

    def _scaled_size_for_qr(self):
        return self._scaled_size_for_profile()


    def _scaled_size_for_gallery(self):
        max_w = min(self.width(), 1200)
        w = max(100, int(max_w * 0.12))
        return QSize(w, int(w * 0.75))

    def _update_images(self):
        pix = QPixmap()
        if self.profile_path:
            try:
                if self.profile_path.startswith("http"):
                    pix.loadFromData(requests.get(self.profile_path).content)
                elif os.path.exists(self.profile_path):
                    pix.load(self.profile_path)
            except:
                pass

        if not pix.isNull():
            self.profile_lbl.setPixmap(
                pix.scaled(self._scaled_size_for_profile(),
                           Qt.KeepAspectRatio,
                           Qt.SmoothTransformation)
            )

        for k, lbl in self.qr_labels.items():
            path = self.qr_paths[k]
            if not path.exists():
                generate_qr(self.student, k, path)
            lbl.setPixmap(
                QPixmap(str(path)).scaled(
                    self._scaled_size_for_qr(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
            )

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._update_images()

    def open_full_image(self, path, event):
        ImageViewerDialog(path, self).exec_()


    # ---------------- Image Scaling ---------------- #
    def _scaled_size_for_profile(self): w = max(120,int(self.width()*0.18)); return QSize(w,w)
    def _scaled_size_for_qr(self): w = max(120,int(self.width()*0.18)); return QSize(w,w)
    def _scaled_size_for_gallery(self): w = max(110,int(self.width()*0.14)); return QSize(w,int(w*0.75))

    # ---------------- Update Images ---------------- #
    def _update_images(self):
        prof_size = self._scaled_size_for_profile()
        pix = QPixmap()
        if self.profile_path:
            try:
                if self.profile_path.startswith("http"):
                    data = requests.get(self.profile_path).content
                    pix.loadFromData(data)
                elif os.path.exists(self.profile_path):
                    pix.load(self.profile_path)
            except:
                pix = None
        if pix and not pix.isNull():
            self.profile_lbl.setPixmap(pix.scaled(prof_size,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        else:
            self.profile_lbl.clear()
            self.profile_lbl.setFixedSize(prof_size)

        qr_size = self._scaled_size_for_qr()
        for k,lbl in self.qr_labels.items():
            path = self.qr_paths.get(k)
            if path.exists():
                pix = QPixmap(str(path))
                lbl.setPixmap(pix.scaled(qr_size,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            else:
                generate_qr(self.student,k,path)
                pix = QPixmap(str(path))
                lbl.setPixmap(pix.scaled(qr_size,Qt.KeepAspectRatio,Qt.SmoothTransformation))

        gallery_size = self._scaled_size_for_gallery()
        for lbl in self.findChildren(QLabel,"gallery_img"):
            p = getattr(lbl,"path",None)
            pix = QPixmap()
            if p:
                try:
                    if p.startswith("http"):
                        data = requests.get(p).content
                        pix.loadFromData(data)
                    elif os.path.exists(p):
                        pix.load(p)
                except:
                    pix = None
            if pix and not pix.isNull():
                lbl.setPixmap(pix.scaled(gallery_size,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            else:
                lbl.clear()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._update_images()

    def open_full_image(self, image_path, event):
        if image_path:
            viewer = ImageViewerDialog(image_path,self)
            viewer.exec_()

# ---------------- Registered Students ---------------- #
class RegisteredStudents(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Registered Students")
        self.resize(1200, 780)
        self.students_data = []
        self.image_cache_dir = DATA_DIR / "cache"
        self.image_cache_dir.mkdir(exist_ok=True)
        self.setup_ui()
        self.load_students()

    def setup_ui(self):
        root = QVBoxLayout(self)
        # Search & Filter
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Search (ID / Name):"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Type student ID or name...")
        self.search_input.textChanged.connect(self.filter_students)
        search_layout.addWidget(self.search_input)

        search_layout.addWidget(QLabel("Filter by Status:"))
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All","Active","Restricted"])
        self.status_filter.currentIndexChanged.connect(self.filter_students)
        search_layout.addWidget(self.status_filter)
        root.addLayout(search_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(["ID","Name","Year & Section","Course","Role","Registered At","Status","Actions"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.cellDoubleClicked.connect(self.view_selected_student)
        root.addWidget(self.table)

    # ---------------- Load Students ---------------- #
    def load_students(self):
        try:
            res = supabase.table("students").select("*").order("created_at", desc=True).execute()
            self.students_data = res.data or []
            self.display_students(self.students_data)
        except httpx.ConnectError:
            QMessageBox.warning(self, "Connection Error", "Failed to connect to the server.\nPlease check your internet connection.")
            self.students_data = []
            self.display_students(self.students_data)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"An unexpected error occurred:\n{e}")
            self.students_data = []
            self.display_students(self.students_data)

    # ---------------- Display Students ---------------- #
    def display_students(self, students):
        self.table.setRowCount(len(students))
        actions_col_index = 7
        self.table.horizontalHeader().setSectionResizeMode(actions_col_index, QHeaderView.Fixed)
        self.table.setColumnWidth(actions_col_index, 360)
        for i in range(self.table.columnCount() - 1):
            self.table.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)

        for r, s in enumerate(students):
            status = "Restricted" if s.get("violations", 0) >= 3 else "Active"
            values = [
                s.get("id"), s.get("name"), s.get("year_section"),
                s.get("course"), s.get("role"), s.get("created_at"), status
            ]
            for c, val in enumerate(values):
                item = QTableWidgetItem(str(val))
                item.setFlags(item.flags() ^ Qt.ItemIsEditable)
                if status == "Restricted":
                    item.setBackground(QColor("#fff3e0"))
                self.table.setItem(r, c, item)

            # ---------------- Actions ---------------- #
            action_widget = QWidget()
            action_layout = QHBoxLayout()
            action_layout.setContentsMargins(2,2,2,2)
            action_layout.setSpacing(5)
            action_layout.setAlignment(Qt.AlignCenter)
            action_widget.setLayout(action_layout)

            btn_style = """
                QPushButton {
                    font-weight: bold;
                    font-size: 8pt;
                    border-radius: 6px;
                    color: black;
                }
                QPushButton:hover {
                    background-color: #eee;
                }
            """
            def make_button(text,color,callback):
                btn = QPushButton(text)
                btn.setStyleSheet(btn_style + f"background-color: {color};")
                btn.setMinimumHeight(35)
                btn.setMinimumWidth(100)
                btn.clicked.connect(callback)
                return btn

            if status == "Restricted":
                btn_unrestrict = make_button("Unrestrict", "#f57c00", partial(self.unrestrict_student, s["id"]))
                action_layout.addWidget(btn_unrestrict)

            btn_download = make_button("Download QR", "#1976d2", partial(self.download_qr_pdf, s["id"]))
            action_layout.addWidget(btn_download)
            btn_delete = make_button("Delete", "#d32f2f", partial(self.delete_student, s["id"]))
            action_layout.addWidget(btn_delete)

            self.table.setCellWidget(r, actions_col_index, action_widget)
            self.table.setRowHeight(r, action_widget.sizeHint().height() + 10)

    # ---------------- Actions ---------------- #
    def unrestrict_student(self, student_id):
        try:
            supabase.table("students").update({"violations":0}).eq("id",student_id).execute()
            self.load_students()
        except httpx.ConnectError:
            QMessageBox.warning(self, "Connection Error", "Cannot update student.\nPlease check your internet connection.")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to update student:\n{e}")

    def download_qr_pdf(self, student_id):
        # Find the student
        s = next((x for x in self.students_data if x["id"] == student_id), None)
        if not s:
            QMessageBox.warning(self, "Error", "Student not found.")
            return

        # Create folder for QR codes
        folder = DATA_DIR / str(student_id)
        folder.mkdir(exist_ok=True)

        # QR code file paths
        helmet_qr = folder / "qr_helmet.png"
        id_qr = folder / "qr_id.png"

        # Generate QR codes if missing
        if not helmet_qr.exists(): generate_qr(s, "helmet", helmet_qr)
        if not id_qr.exists(): generate_qr(s, "id", id_qr)

        # PDF path
        pdf_path = Path.home() / "Downloads" / f"{student_id}_qrcodes.pdf"

        try:
            c = canvas.Canvas(str(pdf_path), pagesize=letter)
            w, h = letter

            # Title
            c.setFont("Helvetica-Bold", 20)
            c.drawCentredString(w/2, h-50, "Student QR Codes")

            # Student ID
            c.setFont("Helvetica", 14)
            c.drawCentredString(w/2, h-80, f"Student ID: {student_id}")

            # Draw QR codes
            c.drawImage(ImageReader(str(helmet_qr)), w*0.25-100, h-300, width=200, height=200)
            c.drawImage(ImageReader(str(id_qr)), w*0.75-100, h-300, width=200, height=200)

            c.showPage()
            c.save()

            QMessageBox.information(self, "Downloaded", f"QR Codes saved to {pdf_path}")

        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to generate PDF:\n{e}")

    def delete_student(self, student_id):
        try:
            supabase.table("students").delete().eq("id",student_id).execute()
            try: supabase.storage.from_(BUCKET_NAME).remove([f"{student_id}/qr_helmet.png",f"{student_id}/qr_id.png"])
            except: pass
            self.load_students()
        except httpx.ConnectError:
            QMessageBox.warning(self, "Connection Error", "Cannot delete student.\nPlease check your internet connection.")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to delete student:\n{e}")

    # ---------------- View Student (fast) ---------------- #
    def view_selected_student(self):
        sel = self.table.selectedItems()
        if not sel: return
        sid = sel[0].text()
        student = next((x for x in self.students_data if x["id"]==sid), None)
        if not student: return

        images_by_cat = {}
        try:
            res = supabase.table("images").select("*").eq("student_id", sid).execute()

            # cache URLs locally with threads
            def fetch_urls(img):
                cat = img.get("category")
                url = img.get("filename")
                if url.startswith("http"):
                    cache_path = self.image_cache_dir / f"{sid}_{cat}_{Path(url).name}"
                    if not cache_path.exists():
                        try:
                            data = httpx.get(url, timeout=10).content
                            cache_path.write_bytes(data)
                        except: pass
                    url = str(cache_path)
                return (cat, url)

            with ThreadPoolExecutor(max_workers=6) as ex:
                results = ex.map(fetch_urls, res.data or [])
            for cat,url in results:
                images_by_cat.setdefault(cat, []).append(url)

        except httpx.ConnectError:
            QMessageBox.warning(self,"Connection Error","Cannot load images.\nPlease check your internet connection.")
        except Exception as e:
            QMessageBox.warning(self,"Error",f"Failed to load images:\n{e}")

        # Show dialog
        dlg = StudentInfoDialog(student, images_by_cat, self)
        if dlg.exec_() == QDialog.Accepted:
            self.load_students()   # 🔥 refresh table


    # ---------------- Filter Students ---------------- #
    def filter_students(self):
        text = self.search_input.text().strip().lower()
        selected_status = self.status_filter.currentText()
        filtered = [s for s in self.students_data if (text in s.get("id","").lower() or text in s.get("name","").lower())
                    and (selected_status=="All" or (("Restricted" if s.get("violations",0)>=3 else "Active")==selected_status))]
        self.display_students(filtered)
