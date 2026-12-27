import importlib
import os
from flask import Flask, g, render_template
from . import db, security

# Modul yang aktif; bertambah pada setiap sprint.
MODULES = ["auth", "admin_users", "admin_program", "mahasiswa", "pembimbing", "dashboard", "penilaian", "rekap", "notif"]

MENU = {
    "admin": [("Dashboard", "dashboard.home"), ("Pengguna", "admin_users.users"), ("Mitra", "admin_program.mitra"),
              ("Program", "admin_program.program"), ("Peserta", "admin_program.peserta"), ("Rekap", "rekap.rekap")],
    "mahasiswa": [("Beranda", "dashboard.home"), ("Program", "mahasiswa.program"), ("Logbook", "mahasiswa.logbook"),
                  ("Laporan", "mahasiswa.laporan"), ("Nilai", "penilaian.nilai_saya")],
    "dpl": [("Beranda", "dashboard.home"), ("Verifikasi", "pembimbing.verifikasi"), ("Penilaian", "penilaian.penilaian")],
    "mitra": [("Beranda", "dashboard.home"), ("Verifikasi", "pembimbing.verifikasi"), ("Penilaian", "penilaian.penilaian")],
}

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-ganti-di-produksi"),
        DATABASE=os.path.join(app.instance_path, "mbkm.sqlite"),
        UPLOAD_DIR=os.path.join(app.instance_path, "uploads"),
        MAX_CONTENT_LENGTH=3 * 1024 * 1024,
        MAX_PDF_BYTES=2 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        INAKTIF_HARI=7,
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)
    db.init_app(app)
    security.init_app(app)
    for name in MODULES:
        app.register_blueprint(importlib.import_module(f"{__name__}.{name}").bp)

    from . import notif
    notif.register_cli(app)

    @app.errorhandler(413)
    def terlalu_besar(e):
        return render_template("error.html", kode=413, pesan="Ukuran berkas melebihi batas yang diizinkan."), 413

    @app.after_request
    def header_keamanan(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'")
        return resp

    @app.context_processor
    def inject_menu():
        items = []
        if g.get("user") is not None:
            items = [(label, ep) for label, ep in MENU.get(g.user["role"], []) if ep in app.view_functions]
        belum = 0
        if g.get("user") is not None:
            belum = db.get_db().execute("SELECT COUNT(*) FROM notifikasi WHERE user_id=? AND dibaca=0", (g.user["id"],)).fetchone()[0]
        return {"menu_items": items, "notif_count": belum}

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", kode=403, pesan="Anda tidak berhak mengakses halaman ini."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", kode=404, pesan="Halaman tidak ditemukan."), 404

    return app
