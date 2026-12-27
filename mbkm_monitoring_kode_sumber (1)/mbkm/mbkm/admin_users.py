import re
from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash
from .db import get_db
from .security import role_required

bp = Blueprint("admin_users", __name__, url_prefix="/admin")
ROLES = ("admin", "mahasiswa", "dpl", "mitra")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

@bp.route("/users", methods=("GET", "POST"))
@role_required("admin")
def users():
    db = get_db()
    if request.method == "POST":
        f = request.form
        nama, email, role = f.get("nama", "").strip(), f.get("email", "").strip().lower(), f.get("role", "")
        pw, nim = f.get("password", ""), f.get("nim_nidn", "").strip()
        if not nama or not EMAIL_RE.match(email) or role not in ROLES:
            flash("Nama, email yang valid, dan peran wajib diisi.", "error")
        elif len(pw) < 8:
            flash("Password minimal 8 karakter.", "error")
        elif db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            flash("Email sudah terdaftar.", "error")
        else:
            db.execute("INSERT INTO users (nama, email, password_hash, role, nim_nidn) VALUES (?,?,?,?,?)",
                       (nama, email, generate_password_hash(pw), role, nim))
            db.commit()
            flash("Pengguna berhasil ditambahkan.", "ok")
            return redirect(url_for("admin_users.users"))
    rows = db.execute("SELECT * FROM users ORDER BY id").fetchall()
    return render_template("users.html", rows=rows, roles=ROLES)

@bp.route("/users/<int:uid>/toggle", methods=("POST",))
@role_required("admin")
def toggle(uid):
    from flask import g
    if uid == g.user["id"]:
        flash("Anda tidak dapat menonaktifkan akun Anda sendiri.", "error")
        return redirect(url_for("admin_users.users"))
    db = get_db()
    db.execute("UPDATE users SET aktif = 1 - aktif WHERE id = ?", (uid,))
    db.commit()
    flash("Status pengguna diperbarui.", "ok")
    return redirect(url_for("admin_users.users"))
