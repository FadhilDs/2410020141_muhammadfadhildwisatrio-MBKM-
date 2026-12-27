from datetime import date
from flask import Blueprint, current_app, g, render_template
from .db import get_db
from .security import login_required

bp = Blueprint("dashboard", __name__)

SQL_PROGRES = """SELECT ps.id, u.nama, u.nim_nidn, pr.nama_program, pr.tgl_mulai, pr.tgl_selesai, d.nama AS dpl,
    COUNT(l.id) AS jml, SUM(CASE WHEN l.status='Disetujui' THEN 1 ELSE 0 END) AS disetujui,
    COALESCE(SUM(CASE WHEN l.status='Disetujui' THEN l.durasi_jam END), 0) AS jam, MAX(l.tanggal) AS terakhir
    FROM peserta ps JOIN users u ON u.id = ps.user_id JOIN program pr ON pr.id = ps.program_id
    LEFT JOIN users d ON d.id = ps.dpl_id LEFT JOIN logbook l ON l.peserta_id = ps.id
    WHERE ps.status = 'Disetujui' {extra} GROUP BY ps.id ORDER BY u.nama"""

def progres(db, extra="", params=()):
    """Ringkasan progres peserta; menandai peserta yang tidak aktif melapor (deteksi dini)."""
    batas = current_app.config["INAKTIF_HARI"]
    hasil = []
    for r in db.execute(SQL_PROGRES.format(extra=extra), params).fetchall():
        d = dict(r)
        acuan = date.fromisoformat(d["terakhir"] or d["tgl_mulai"])
        aktif_program = d["tgl_mulai"] <= date.today().isoformat() <= d["tgl_selesai"]
        d["tidak_aktif"] = aktif_program and (date.today() - acuan).days >= batas
        hasil.append(d)
    return hasil

@bp.route("/dashboard")
@login_required
def home():
    db, role, uid = get_db(), g.user["role"], g.user["id"]
    ctx = {"role": role}
    if role == "admin":
        one = lambda q: db.execute(q).fetchone()[0]
        ctx["stat"] = [("Peserta aktif", one("SELECT COUNT(*) FROM peserta WHERE status='Disetujui'")),
                       ("Pendaftaran menunggu", one("SELECT COUNT(*) FROM peserta WHERE status='Menunggu'")),
                       ("Logbook menunggu verifikasi", one("SELECT COUNT(*) FROM logbook WHERE status='Menunggu verifikasi'")),
                       ("Laporan terunggah", one("SELECT COUNT(*) FROM laporan"))]
        ctx["rows"] = progres(db)
    elif role in ("dpl", "mitra"):
        ctx["rows"] = progres(db, "AND (ps.dpl_id = ? OR ps.pembimbing_mitra_id = ?)", (uid, uid))
        ctx["stat"] = [("Peserta bimbingan", len(ctx["rows"])),
                       ("Perlu verifikasi", db.execute("""SELECT COUNT(*) FROM logbook l JOIN peserta ps ON ps.id = l.peserta_id
                           WHERE l.status='Menunggu verifikasi' AND (ps.dpl_id=? OR ps.pembimbing_mitra_id=?)""", (uid, uid)).fetchone()[0]),
                       ("Tidak aktif melapor", sum(1 for r in ctx["rows"] if r["tidak_aktif"]))]
    else:
        ctx["rows"] = progres(db, "AND ps.user_id = ?", (uid,))
        ctx["stat"] = [("Program diikuti", len(ctx["rows"])),
                       ("Logbook disetujui", sum(r["disetujui"] or 0 for r in ctx["rows"])),
                       ("Total jam disetujui", sum(r["jam"] for r in ctx["rows"]))]
    return render_template("dashboard.html", **ctx)
