import sqlite3

conn = sqlite3.connect("db.sqlite3")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY,
    name TEXT,
    email TEXT,
    phone TEXT,
    eb_number TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS meter_readings(
    id INTEGER PRIMARY KEY,
    eb_number TEXT,
    previous INTEGER,
    current INTEGER,
    date TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS bills(
    id INTEGER PRIMARY KEY,
    eb_number TEXT,
    amount INTEGER,
    due_date TEXT,
    status TEXT
)
""")

conn.commit()
conn.close()
print("Database Created")
