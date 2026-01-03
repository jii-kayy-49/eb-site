import sqlite3
conn = sqlite3.connect("db.sqlite3")
cur = conn.cursor()

cur.execute("""
CREATE TABLE users (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT,
 email TEXT,
 phone TEXT,
 eb_number TEXT UNIQUE,
 area TEXT,
 password TEXT
)
""")

cur.execute("""
CREATE TABLE admins (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 username TEXT,
 password TEXT
)
""")

cur.execute("""
CREATE TABLE meter_readings (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 eb_number TEXT,
 previous INTEGER,
 current INTEGER,
 date TEXT
)
""")

cur.execute("""
CREATE TABLE bills (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 eb_number TEXT,
 amount INTEGER,
 due_date TEXT,
 status TEXT
)
""")

cur.execute("""
CREATE TABLE shutdowns (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 area TEXT,
 start_date TEXT,
 end_date TEXT,
 description TEXT
)
""")

cur.execute("INSERT INTO admins VALUES (NULL,'admin','admin123')")
conn.commit()
conn.close()
