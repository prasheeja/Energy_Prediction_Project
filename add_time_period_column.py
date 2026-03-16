import sqlite3

# Connect to existing SQLite database
conn = sqlite3.connect("energy_project.db")
cursor = conn.cursor()

# Add time_period column to history table
cursor.execute("""
ALTER TABLE history ADD COLUMN time_period TEXT
""")

conn.commit()
conn.close()

print("✅ time_period column added successfully")
