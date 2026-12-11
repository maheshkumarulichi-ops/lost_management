import os, re, secrets, sqlite3, uuid
from functools import wraps
from flask import Flask, g, jsonify, request, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
UPLOADS = os.path.join(BASE, "uploads")
os.makedirs(UPLOADS, exist_ok=True)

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

def words(text):
    return {w for w in re.split(r"\W+", text.lower()) if len(w) > 2}

def match(lost, found):
    """Attribute and keyword comparison. A suggestion, not proof of ownership."""
    if lost["cat"] != found["cat"]:
        return None
    hits = ["Category"]
    for key, label in (("colour", "Colour"), ("brand", "Brand"), ("place", "Location")):
        if lost[key] and lost[key].strip().lower() == found[key].strip().lower():
            hits.append(label)
    if words(lost["name"] + " " + lost["descr"]) & words(found["name"] + " " + found["descr"]):
        hits.append("Description")
    return hits if len(hits) > 2 else None

app = Flask(__name__, static_folder="static")
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
                  MAX_CONTENT_LENGTH=3 * 1024 * 1024, SESSION_COOKIE_SAMESITE="Lax")
app.teardown_appcontext(close)

def fail(msg, code=400):
    return jsonify(error=msg), code

def login_required(role=None):
    def deco(f):
        @wraps(f)
        def inner(*a, **k):
            if "uid" not in session:
                return fail("Please log in.", 401)
            if role and session["role"] != role:
                return fail("Not allowed.", 403)
            return f(*a, **k)
        return inner
    return deco

@app.get("/")
def home():
    return app.send_static_file("index.html")

@app.get("/uploads/<name>")
@login_required()
def upload(name):
    return send_from_directory(UPLOADS, name)

@app.post("/api/<any(register,login):action>")
def auth(action):
    d = request.get_json(silent=True) or {}
    roll, pw = str(d.get("roll", "")).strip(), str(d.get("password", ""))
    if action == "register":
        if not roll or len(pw) < 8 or roll.lower() == "admin":
            return fail("Enter a roll number and a password of 8+ characters.")
        try:
            db().execute("INSERT INTO users(roll,pw,role) VALUES(?,?,'student')",
                         (roll, generate_password_hash(pw)))
            db().commit()
        except sqlite3.IntegrityError:
            return fail("That roll number is already registered.")
    u = db().execute("SELECT * FROM users WHERE roll=?", (roll,)).fetchone()
    if not u or not check_password_hash(u["pw"], pw):
        return fail("Wrong roll number or password.", 401)
    session.clear()
    session.update(uid=u["id"], role=u["role"])
    return jsonify(ok=True)

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)

@app.get("/api/data")
@login_required()
def data():
    uid, admin = session["uid"], session["role"] == "admin"
    items = [dict(r) for r in db().execute("SELECT * FROM items ORDER BY id DESC")]
    claims = [dict(r) for r in db().execute("SELECT * FROM claims")]
    taken = {c["item"]: c["status"] for c in claims if c["status"] != "Rejected"}
    for i in items:
        i["mine"] = i.pop("owner") == uid
        i["claim"] = taken.get(i["id"])
    matches = [{"lost": l["name"], "found": f["id"], "hits": h}
               for l in items if l["mine"] and l["type"] == "Lost"
               for f in items if f["type"] == "Found" and not f["mine"]
               for h in [match(l, f)] if h]
    visible = claims if admin else [c for c in claims if c["user"] == uid]
    return jsonify(role=session["role"], items=items, claims=visible, matches=matches)

def image_ext(head):
    if head.startswith(b"\x89PNG"): return "png"
    if head.startswith(b"\xff\xd8\xff"): return "jpg"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP": return "webp"

@app.post("/api/items")
@login_required("student")
def add_item():
    f = request.form
    v = {k: f.get(k, "").strip()[:200] for k in ("type", "cat", "name", "colour", "brand", "place", "descr")}
    if v["type"] not in ("Lost", "Found") or not all(v[k] for k in v if k != "brand"):
        return fail("Fill in all required fields.")
    img, photo = "", request.files.get("photo")
    if photo and photo.filename:
        ext = image_ext(photo.stream.read(12))
        photo.stream.seek(0)
        if not ext:
            return fail("Photo must be PNG, JPG or WEBP.")
        img = f"{uuid.uuid4().hex}.{ext}"
        photo.save(os.path.join(UPLOADS, img))
    db().execute("INSERT INTO items(owner,type,cat,name,colour,brand,place,descr,img) VALUES(?,?,?,?,?,?,?,?,?)",
                 (session["uid"], *v.values(), img))
    db().commit()
    return jsonify(ok=True)

@app.post("/api/claims")
@login_required("student")
def add_claim():
    d = request.get_json(silent=True) or {}
    proof = str(d.get("proof", "")).strip()[:200]
    item = db().execute("SELECT * FROM items WHERE id=? AND type='Found' AND owner!=?",
                        (d.get("item"), session["uid"])).fetchone()
    busy = item and db().execute("SELECT 1 FROM claims WHERE item=? AND status!='Rejected'",
                                 (item["id"],)).fetchone()
    if not item or busy or not proof:
        return fail("This item cannot be claimed.")
    db().execute("INSERT INTO claims(item,user,proof) VALUES(?,?,?)", (item["id"], session["uid"], proof))
    db().commit()
    return jsonify(ok=True)

@app.post("/api/claims/<int:cid>")
@login_required("admin")
def set_claim(cid):
    new = (request.get_json(silent=True) or {}).get("status")
    old = db().execute("SELECT status FROM claims WHERE id=?", (cid,)).fetchone()
    allowed = {"Pending": ("Approved", "Rejected"), "Approved": ("Returned",)}
    if not old or new not in allowed.get(old["status"], ()):
        return fail("Invalid status change.")
    db().execute("UPDATE claims SET status=? WHERE id=?", (new, cid))
    db().commit()
    return jsonify(ok=True)

@app.delete("/api/items/<int:iid>")
@login_required("admin")
def delete_item(iid):
    db().execute("DELETE FROM claims WHERE item=?", (iid,))
    db().execute("DELETE FROM items WHERE id=?", (iid,))
    db().commit()
    return jsonify(ok=True)

init_db()
if __name__ == "__main__":
    app.run(port=5000)
