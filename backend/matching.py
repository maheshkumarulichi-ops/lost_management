import os, sqlite3
from flask import g
from werkzeug.security import generate_password_hash

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "campus.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, roll TEXT UNIQUE, pw TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, owner INTEGER, type TEXT, cat TEXT,
  name TEXT, colour TEXT, brand TEXT, place TEXT, descr TEXT, img TEXT);
CREATE TABLE IF NOT EXISTS claims(id INTEGER PRIMARY KEY, item INTEGER, user INTEGER, proof TEXT,
  status TEXT DEFAULT 'Pending');
"""

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

def close(_=None):
    if "db" in g:
        g.db.close()

def init_db():
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    pw = os.environ.get("ADMIN_PASSWORD")
    if pw:
        con.execute("INSERT OR IGNORE INTO users(roll,pw,role) VALUES('admin',?,'admin')",
                    (generate_password_hash(pw),))
    con.commit()
    con.close()
