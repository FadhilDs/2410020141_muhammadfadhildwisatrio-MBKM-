from datetime import datetime

def notify(db, user_id, pesan):
    """Menyimpan notifikasi untuk satu pengguna (tampilan daftar ditambahkan pada Sprint 5)."""
    db.execute("INSERT INTO notifikasi (user_id, pesan, dibuat) VALUES (?,?,?)",
               (user_id, pesan, datetime.now().strftime("%Y-%m-%d %H:%M")))

def notify_role(db, role, pesan):
    for r in db.execute("SELECT id FROM users WHERE role = ? AND aktif = 1", (role,)).fetchall():
        notify(db, r["id"], pesan)

# ---------------- Sprint 5: tampilan notifikasi dan pengingat ----------------
from datetime import date, timedelta
from flask import Blueprint, flash, g, redirect, render_template, url_for
from .db import get_db
from .security import login_required

bp = Blueprint("notif", __name__)

@bp.route("/notifikasi")
@login_required
def notifikasi():
    db = get_db()
    rows = db.execute("SELECT * FROM notifikasi WHERE user_id = ? ORDER BY id DESC LIMIT 100", (g.user["id"],)).fetchall()
    return render_template("notifikasi.html", rows=rows)

@bp.route("/notifikasi/baca", methods=("POST",))
@login_required
def baca_semua():
    db = get_db()
    db.execute("UPDATE notifikasi SET dibaca = 1 WHERE user_id = ?", (g.user["id"],))
    db.commit()
    return redirect(url_for("notif.notifikasi"))

def kirim_pengingat(db, hari_batas=3, hari_ini=None):
    """Pengingat bagi mahasiswa aktif yang belum mengisi logbook dalam `hari_batas` hari. Mengembalikan jumlah pengingat."""
    hari_ini = hari_ini or date.today()
    ambang = (hari_ini - timedelta(days=hari_batas)).isoformat()
    n = 0
    rows = db.execute("""SELECT ps.user_id, MAX(l.tanggal) AS terakhir, pr.tgl_mulai FROM peserta ps
        JOIN program pr ON pr.id = ps.program_id LEFT JOIN logbook l ON l.peserta_id = ps.id
        WHERE ps.status='Disetujui' AND pr.tgl_mulai <= ? AND pr.tgl_selesai >= ? GROUP BY ps.id""",
        (hari_ini.isoformat(), hari_ini.isoformat())).fetchall()
    for r in rows:
        if (r["terakhir"] or r["tgl_mulai"]) <= ambang:
            notify(db, r["user_id"], f"Pengingat: Anda belum mengisi logbook dalam {hari_batas} hari terakhir.")
            n += 1
    db.commit()
    return n

def register_cli(app):
    import click

    @app.cli.command("kirim-pengingat")
    @click.option("--hari", default=3)
    def kirim_pengingat_cmd(hari):
        """Mengirim pengingat logbook (dijadwalkan harian melalui cron)."""
        click.echo(f"{kirim_pengingat(get_db(), hari)} pengingat dikirim.")
