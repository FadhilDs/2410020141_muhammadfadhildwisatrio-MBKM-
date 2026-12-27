from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from .db import get_db
from .notif import notify
from .security import role_required

bp = Blueprint("pembimbing", __name__)

@bp.route("/verifikasi")
@role_required("dpl", "mitra")
def verifikasi():
    db = get_db()
    q = """SELECT l.*, u.nama AS mhs, pr.nama_program FROM logbook l
           JOIN peserta ps ON ps.id = l.peserta_id JOIN users u ON u.id = ps.user_id JOIN program pr ON pr.id = ps.program_id
           WHERE (ps.dpl_id = ? OR ps.pembimbing_mitra_id = ?) AND l.status {} ORDER BY l.tanggal"""
    menunggu = db.execute(q.format("= 'Menunggu verifikasi'"), (g.user["id"],) * 2).fetchall()
    riwayat = db.execute(q.format("<> 'Menunggu verifikasi'") + " DESC", (g.user["id"],) * 2).fetchall()
    return render_template("verifikasi.html", menunggu=menunggu, riwayat=riwayat)

@bp.route("/verifikasi/<int:lid>", methods=("POST",))
@role_required("dpl", "mitra")
def proses(lid):
    db = get_db()
    lb = db.execute("""SELECT l.*, ps.dpl_id, ps.pembimbing_mitra_id, ps.user_id FROM logbook l
                       JOIN peserta ps ON ps.id = l.peserta_id WHERE l.id = ?""", (lid,)).fetchone()
    if lb is None:
        abort(404)
    if g.user["id"] not in (lb["dpl_id"], lb["pembimbing_mitra_id"]):
        abort(403)
    aksi, catatan = request.form.get("aksi"), request.form.get("catatan", "").strip()
    if lb["status"] != "Menunggu verifikasi":
        flash("Logbook ini sudah diverifikasi.", "error")
    elif aksi == "revisi" and not catatan:
        flash("Catatan wajib diisi saat meminta revisi.", "error")
    elif aksi in ("setuju", "revisi"):
        status = "Disetujui" if aksi == "setuju" else "Revisi"
        db.execute("UPDATE logbook SET status=?, catatan=? WHERE id=?", (status, catatan or None, lid))
        notify(db, lb["user_id"], f"Logbook tanggal {lb['tanggal']} berstatus {status}.")
        db.commit()
        flash(f"Logbook ditandai {status}.", "ok")
    else:
        flash("Aksi tidak dikenal.", "error")
    return redirect(url_for("pembimbing.verifikasi"))
