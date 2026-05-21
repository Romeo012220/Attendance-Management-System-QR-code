import sqlite3

DB_FILE = "students.db"  # <-- replace with your actual DB file path

conn = sqlite3.connect(DB_FILE)
cur = conn.cursor()

# Add new columns if they don't exist
try:
    cur.execute("ALTER TABLE students ADD COLUMN photo_path TEXT")
except sqlite3.OperationalError:
    print("photo_path already exists")

try:
    cur.execute("ALTER TABLE students ADD COLUMN helmet_photo_path TEXT")
except sqlite3.OperationalError:
    print("helmet_photo_path already exists")

conn.commit()
conn.close()

print("Database updated successfully!")
