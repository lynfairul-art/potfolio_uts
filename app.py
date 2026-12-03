"""Portofolio / CV Dinamis - Flask + SQLite + JSON."""
import json
import os
import re
import secrets
import sqlite3
from functools import wraps

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "portfolio.db"))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "ganti-secret-key-ini-di-produksi")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.json.ensure_ascii = False
app.json.sort_keys = False

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_HASH = generate_password_hash(os.environ.get("ADMIN_PASSWORD", "admin123"))

# ---------------------------------------------------------------- konfigurasi
PROFILE_FIELDS = [
    {"name": "name", "label": "Nama lengkap", "type": "text", "required": True, "maxlen": 80},
    {"name": "title", "label": "Profesi / headline", "type": "text", "required": True, "maxlen": 100},
    {"name": "about", "label": "Tentang saya", "type": "textarea", "required": True, "maxlen": 1000},
    {"name": "email", "label": "Email", "type": "email", "required": True, "maxlen": 120},
    {"name": "phone", "label": "Nomor telepon", "type": "text", "maxlen": 30},
    {"name": "location", "label": "Lokasi", "type": "text", "maxlen": 80},
    {"name": "github", "label": "Tautan GitHub", "type": "url", "maxlen": 200, "hint": "Diawali http:// atau https://"},
    {"name": "linkedin", "label": "Tautan LinkedIn", "type": "url", "maxlen": 200, "hint": "Diawali http:// atau https://"},
]

ENTITIES = {
    "skills": {
        "table": "skills", "label": "Skill", "plural": "Skills",
        "order": "category COLLATE NOCASE, level DESC, name COLLATE NOCASE",
        "columns": ["name", "category", "level"],
        "fields": [
            {"name": "name", "label": "Nama skill", "type": "text", "required": True, "maxlen": 60},
            {"name": "category", "label": "Kategori", "type": "text", "required": True, "maxlen": 40,
             "hint": "Contoh: Backend, Frontend, Tools"},
            {"name": "level", "label": "Level (0-100)", "type": "number", "required": True, "min": 0, "max": 100},
        ],
    },
    "experiences": {
        "table": "experiences", "label": "Pengalaman", "plural": "Pengalaman kerja",
        "order": "id DESC",
        "columns": ["position", "company", "period"],
        "fields": [
            {"name": "company", "label": "Perusahaan / instansi", "type": "text", "required": True, "maxlen": 100},
            {"name": "position", "label": "Posisi", "type": "text", "required": True, "maxlen": 100},
            {"name": "period", "label": "Periode", "type": "text", "required": True, "maxlen": 40,
             "hint": "Contoh: Jan 2024 - Sekarang"},
            {"name": "description", "label": "Deskripsi", "type": "textarea", "maxlen": 1000},
        ],
    },
    "projects": {
        "table": "projects", "label": "Proyek", "plural": "Proyek",
        "order": "id DESC",
        "columns": ["title", "tech", "link"],
        "fields": [
            {"name": "title", "label": "Judul proyek", "type": "text", "required": True, "maxlen": 100},
            {"name": "description", "label": "Deskripsi", "type": "textarea", "required": True, "maxlen": 1000},
            {"name": "tech", "label": "Teknologi", "type": "text", "required": True, "maxlen": 120,
             "hint": "Pisahkan dengan koma, contoh: Flask, SQLite"},
            {"name": "link", "label": "Tautan proyek", "type": "url", "maxlen": 200,
             "hint": "Opsional. Diawali http:// atau https://"},
        ],
    },
    "education": {
        "table": "education", "label": "Pendidikan", "plural": "Riwayat pendidikan",
        "order": "id DESC",
        "columns": ["school", "major", "period"],
        "fields": [
            {"name": "school", "label": "Sekolah / universitas", "type": "text", "required": True, "maxlen": 100},
            {"name": "major", "label": "Jurusan / program", "type": "text", "required": True, "maxlen": 100},
            {"name": "period", "label": "Periode", "type": "text", "required": True, "maxlen": 40,
             "hint": "Contoh: 2023 - Sekarang"},
            {"name": "description", "label": "Keterangan", "type": "textarea", "maxlen": 500},
        ],
    },
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
URL_RE = re.compile(r"^https?://[^\s]+\.[^\s]+$")


# ------------------------------------------------------------------ database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Buat tabel dan isi data awal dari seed.json bila masih kosong."""
    db = sqlite3.connect(DB_PATH)
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
        db.executescript(f.read())
    if db.execute("SELECT COUNT(*) FROM profile").fetchone()[0] == 0:
        with open(os.path.join(BASE_DIR, "seed.json"), encoding="utf-8") as f:
            seed = json.load(f)
        cols = [f["name"] for f in PROFILE_FIELDS]
        db.execute(
            f"INSERT INTO profile (id, {','.join(cols)}) VALUES (1, {','.join(['?'] * len(cols))})",
            [seed["profile"].get(c, "") for c in cols],
        )
        for key, ent in ENTITIES.items():
            cols = [f["name"] for f in ent["fields"]]
            for item in seed.get(key, []):
                db.execute(
                    f"INSERT INTO {ent['table']} ({','.join(cols)}) VALUES ({','.join(['?'] * len(cols))})",
                    [item.get(c, "") for c in cols],
                )
    db.commit()
    db.close()


def load_portfolio():
    db = get_db()
    data = {"profile": dict(db.execute("SELECT * FROM profile WHERE id = 1").fetchone())}
    for key, ent in ENTITIES.items():
        rows = db.execute(f"SELECT * FROM {ent['table']} ORDER BY {ent['order']}").fetchall()
        data[key] = [dict(r) for r in rows]
    return data


# ---------------------------------------------------------------- validasi
def validate(fields, form):
    """Kembalikan (data, errors). Semua input divalidasi di sisi server."""
    data, errors = {}, {}
    for f in fields:
        name, label = f["name"], f["label"]
        raw = (form.get(name) or "").strip()
        data[name] = raw
        if not raw:
            if f.get("required"):
                errors[name] = f"{label} wajib diisi."
            continue
        if f["type"] == "number":
            if not re.fullmatch(r"\d{1,4}", raw):
                errors[name] = f"{label} harus berupa angka bulat."
                continue
            value = int(raw)
            if not f["min"] <= value <= f["max"]:
                errors[name] = f"{label} harus antara {f['min']} dan {f['max']}."
                continue
            data[name] = value
            continue
        if len(raw) > f.get("maxlen", 200):
            errors[name] = f"{label} maksimal {f.get('maxlen', 200)} karakter."
        elif f["type"] == "email" and not EMAIL_RE.match(raw):
            errors[name] = "Format email tidak valid."
        elif f["type"] == "url" and not URL_RE.match(raw):
            errors[name] = "Tautan harus diawali http:// atau https://."
    return data, errors


# --------------------------------------------------------- keamanan / sesi
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            flash("Masuk dulu untuk membuka dasbor.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.before_request
def csrf_protect():
    if request.method == "POST":
        token = session.get("_csrf")
        if not token or not secrets.compare_digest(token, request.form.get("_csrf", "")):
            abort(400, "Sesi formulir kedaluwarsa. Muat ulang halaman lalu coba lagi.")


@app.context_processor
def inject_globals():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return {"csrf_token": session["_csrf"], "is_admin": bool(session.get("admin")),
            "entities": ENTITIES}


@app.errorhandler(HTTPException)
def handle_error(err):
    if request.path.startswith("/api/"):
        return jsonify({"error": err.description}), err.code
    return render_template("error.html", code=err.code, message=err.description), err.code


def get_entity(key):
    if key not in ENTITIES:
        abort(404, "Halaman tidak ditemukan.")
    return ENTITIES[key]


# ------------------------------------------------------------- halaman publik
@app.get("/")
def index():
    data = load_portfolio()
    skills_by_cat = {}
    for s in data["skills"]:
        skills_by_cat.setdefault(s["category"], []).append(s)
    return render_template("index.html", profile=data["profile"], skills_by_cat=skills_by_cat,
                           experiences=data["experiences"], projects=data["projects"],
                           education=data["education"])


# --------------------------------------------------------------- API (JSON)
@app.get("/api/portfolio")
def api_portfolio():
    return jsonify(load_portfolio())


@app.get("/api/<entity>")
def api_list(entity):
    ent = get_entity(entity)
    rows = get_db().execute(f"SELECT * FROM {ent['table']} ORDER BY {ent['order']}").fetchall()
    return jsonify([dict(r) for r in rows])


@app.get("/api/<entity>/<int:item_id>")
def api_detail(entity, item_id):
    ent = get_entity(entity)
    row = get_db().execute(f"SELECT * FROM {ent['table']} WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        abort(404, "Data tidak ditemukan.")
    return jsonify(dict(row))


# -------------------------------------------------------------- autentikasi
@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if session.get("admin"):
        return redirect(url_for("dashboard"))
    error = None
    if request.method == "POST":
        user = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if user == ADMIN_USER and check_password_hash(ADMIN_HASH, password):
            session.clear()
            session["admin"] = True
            flash("Berhasil masuk.", "success")
            return redirect(url_for("dashboard"))
        error = "Username atau password salah."
    return render_template("login.html", error=error)


@app.post("/admin/logout")
def logout():
    session.clear()
    flash("Kamu sudah keluar.", "success")
    return redirect(url_for("index"))


# ------------------------------------------------------------------- dasbor
@app.get("/admin")
@login_required
def dashboard():
    db = get_db()
    cards = []
    for key, ent in ENTITIES.items():
        count = db.execute(f"SELECT COUNT(*) FROM {ent['table']}").fetchone()[0]
        cards.append({"key": key, "label": ent["plural"], "count": count})
    return render_template("dashboard.html", cards=cards)


@app.route("/admin/profile", methods=["GET", "POST"])
@login_required
def edit_profile():
    db = get_db()
    values = dict(db.execute("SELECT * FROM profile WHERE id = 1").fetchone())
    errors = {}
    if request.method == "POST":
        values, errors = validate(PROFILE_FIELDS, request.form)
        if not errors:
            sets = ", ".join(f"{f['name']} = ?" for f in PROFILE_FIELDS)
            db.execute(f"UPDATE profile SET {sets} WHERE id = 1",
                       [values[f["name"]] for f in PROFILE_FIELDS])
            db.commit()
            flash("Profil berhasil disimpan.", "success")
            return redirect(url_for("dashboard"))
    return render_template("form.html", heading="Edit profil", fields=PROFILE_FIELDS,
                           values=values, errors=errors, cancel=url_for("dashboard"))


@app.get("/admin/<entity>")
@login_required
def list_items(entity):
    ent = get_entity(entity)
    rows = get_db().execute(f"SELECT * FROM {ent['table']} ORDER BY {ent['order']}").fetchall()
    labels = {f["name"]: f["label"] for f in ent["fields"]}
    return render_template("list.html", key=entity, ent=ent, rows=[dict(r) for r in rows],
                           labels=labels)


@app.route("/admin/<entity>/new", methods=["GET", "POST"])
@login_required
def create_item(entity):
    ent = get_entity(entity)
    values, errors = {}, {}
    if request.method == "POST":
        values, errors = validate(ent["fields"], request.form)
        if not errors:
            cols = [f["name"] for f in ent["fields"]]
            db = get_db()
            db.execute(
                f"INSERT INTO {ent['table']} ({','.join(cols)}) VALUES ({','.join(['?'] * len(cols))})",
                [values[c] for c in cols])
            db.commit()
            flash(f"{ent['label']} berhasil ditambahkan.", "success")
            return redirect(url_for("list_items", entity=entity))
    return render_template("form.html", heading=f"Tambah {ent['label'].lower()}",
                           fields=ent["fields"], values=values, errors=errors,
                           cancel=url_for("list_items", entity=entity))


@app.route("/admin/<entity>/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def update_item(entity, item_id):
    ent = get_entity(entity)
    db = get_db()
    row = db.execute(f"SELECT * FROM {ent['table']} WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        abort(404, "Data tidak ditemukan.")
    values, errors = dict(row), {}
    if request.method == "POST":
        values, errors = validate(ent["fields"], request.form)
        if not errors:
            sets = ", ".join(f"{f['name']} = ?" for f in ent["fields"])
            db.execute(f"UPDATE {ent['table']} SET {sets} WHERE id = ?",
                       [values[f["name"]] for f in ent["fields"]] + [item_id])
            db.commit()
            flash(f"{ent['label']} berhasil diperbarui.", "success")
            return redirect(url_for("list_items", entity=entity))
    return render_template("form.html", heading=f"Edit {ent['label'].lower()}",
                           fields=ent["fields"], values=values, errors=errors,
                           cancel=url_for("list_items", entity=entity))


@app.post("/admin/<entity>/<int:item_id>/delete")
@login_required
def delete_item(entity, item_id):
    ent = get_entity(entity)
    db = get_db()
    cur = db.execute(f"DELETE FROM {ent['table']} WHERE id = ?", (item_id,))
    db.commit()
    if cur.rowcount:
        flash(f"{ent['label']} berhasil dihapus.", "success")
    else:
        flash("Data tidak ditemukan.", "error")
    return redirect(url_for("list_items", entity=entity))


init_db()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
