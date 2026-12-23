import sqlite3

def run(query, params=()):
    con = sqlite3.connect("app.db")
    try:
        with con:
            return con.execute(query, params).fetchall()
    finally:
        con.close()

run("""CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL)""")

run("""CREATE TABLE IF NOT EXISTS checks (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    score INTEGER,
    missing TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP)""")