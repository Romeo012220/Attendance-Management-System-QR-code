import os, sqlite3, uuid, json, sys
from datetime import datetime
from PIL import Image
import qrcode
from io import BytesIO
from PyQt5.QtGui import QPixmap, QImage

# ---------------- Paths compatible with PyInstaller ---------------- #
def resource_path(relative_path):
    """Get absolute path to resource, works for dev and PyInstaller"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# App directory (works in script and EXE)
APP_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
DATA_DIR = os.path.join(APP_DIR, "student_data")
DB_FILE = os.path.join(APP_DIR, "students.db")

# ---------------- Directory & DB Setup ---------------- #
def ensure_dirs():
    os.makedirs(DATA_DIR, exist_ok=True)

def init_db():
    """Create DB file and tables if they don't exist."""
    ensure_dirs()
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # Students table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id TEXT PRIMARY KEY,
        name TEXT,
        year_section TEXT,
        course TEXT,
        age INTEGER,
        helmet_brand TEXT,
        profile_image TEXT,
        role TEXT,
        created_at TEXT,
        violations INTEGER DEFAULT 0
    )
    """)

    # Images table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS images (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        category TEXT,
        filename TEXT,
        FOREIGN KEY(student_id) REFERENCES students(id)
    )
    """)

    # Scanned QR table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS scanned_qr (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        scan_type TEXT,
        scanned_at TEXT,
        FOREIGN KEY(student_id) REFERENCES students(id)
    )
    """)

    conn.commit()
    conn.close()


# ---------------- Helper Functions ---------------- #
def generate_unique_student_id():
    return str(uuid.uuid4())

def generate_qr_image(data_dict, size=400):
    qr = qrcode.QRCode(box_size=10, border=2)
    qr.add_data(json.dumps(data_dict))
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    img = img.resize((size, size), Image.NEAREST)
    return img

def pil_image_to_qpixmap(pil_img):
    buf = BytesIO()
    pil_img.save(buf, format='PNG')
    qimg = QImage.fromData(buf.getvalue())
    return QPixmap.fromImage(qimg)
