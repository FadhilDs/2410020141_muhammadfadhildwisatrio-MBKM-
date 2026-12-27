from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from .db import get_db
from .security import login_required

bp = Blueprint("auth", __name__)

@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ? AND aktif = 1", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Email atau password salah.", "error")
        else:
            session.clear()
            session["uid"] = user["id"]
            return redirect(url_for("dashboard.home") if "dashboard.home" in _eps() else url_for("auth.beranda"))
    return render_template("login.html")

def _eps():
    from flask import current_app
    return current_app.view_functions

@bp.route("/")
@login_required
def beranda():
    if "dashboard.home" in _eps():
        return redirect(url_for("dashboard.home"))
    return render_template("beranda.html")

@bp.route("/logout", methods=("POST",))
def logout():
    session.clear()
    return redirect(url_for("auth.login"))

@bp.route("/profil", methods=("GET", "POST"))
@login_required
def profil():
    db = get_db()
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        lama = request.form.get("password_lama", "")
        baru = request.form.get("password_baru", "")
        if not nama:
            flash("Nama wajib diisi.", "error")
        elif baru and not check_password_hash(g.user["password_hash"], lama):
            flash("Password lama tidak sesuai.", "error")
        elif baru and len(baru) < 8:
            flash("Password baru minimal 8 karakter.", "error")
        else:
            db.execute("UPDATE users SET nama = ? WHERE id = ?", (nama, g.user["id"]))
            if baru:
                db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (generate_password_hash(baru), g.user["id"]))
            db.commit()
            flash("Profil berhasil diperbarui.", "ok")
            return redirect(url_for("auth.profil"))
    return render_template("profil.html")
