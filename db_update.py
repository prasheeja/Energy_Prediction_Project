import sqlite3

# Connect to your existing SQLite database
conn = sqlite3.connect("energy_project.db")
cursor = conn.cursor()

# Add time_period column to history table
try:
    cursor.execute("ALTER TABLE history ADD COLUMN time_period TEXT")
    print("✅ time_period column added successfully")
except Exception as e:
    print("⚠️", e)

conn.commit()
conn.close()
