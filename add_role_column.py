import sqlite3
from utils import DB_FILE  # This should point to your existing database

# Connect to your database
conn = sqlite3.connect(DB_FILE)
cur = conn.cursor()

# Try to add the 'role' column
try:
    cur.execute("ALTER TABLE students ADD COLUMN role TEXT")
    print("Column 'role' added successfully!")
except sqlite3.OperationalError:
    print("Column 'role' already exists.")

# Commit changes and close connection
conn.commit()
conn.close()
