from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from .db import get_db
from .notif import notify
from .security import role_required

bp = Blueprint("penilaian", __name__)

def _bimbingan(db):
    return db.execute("""SELECT ps.id, u.nama, pr.nama_program FROM peserta ps JOIN users u ON u.id = ps.user_id
        JOIN program pr ON pr.id = ps.program_id WHERE ps.status='Disetujui' AND (ps.dpl_id=? OR ps.pembimbing_mitra_id=?)
        ORDER BY u.nama""", (g.user["id"],) * 2).fetchall()

@bp.route("/penilaian", methods=("GET", "POST"))
@role_required("dpl", "mitra")
def penilaian():
    db = get_db()
    daftar = _bimbingan(db)
    if request.method == "POST":
        f = request.form
        ps = next((p for p in daftar if str(p["id"]) == f.get("peserta_id", "")), None)
        aspek, komentar = f.get("aspek", "").strip(), f.get("komentar", "").strip()
        nilai = f.get("nilai", "")
        if ps is None:
            flash("Peserta tidak termasuk bimbingan Anda.", "error")
        elif not aspek:
            flash("Aspek penilaian wajib diisi.", "error")
        elif not nilai.isdigit() or not (0 <= int(nilai) <= 100):
            flash("Nilai harus berupa bilangan bulat 0 sampai 100.", "error")
        else:
            row = db.execute("SELECT user_id FROM peserta WHERE id=?", (ps["id"],)).fetchone()
            db.execute("INSERT INTO penilaian (peserta_id, penilai_id, aspek, nilai, komentar) VALUES (?,?,?,?,?)",
                       (ps["id"], g.user["id"], aspek, int(nilai), komentar or None))
            notify(db, row["user_id"], f"Anda menerima penilaian aspek {aspek} dari {g.user['nama']}.")
            db.commit()
            flash("Penilaian tersimpan.", "ok")
            return redirect(url_for("penilaian.penilaian"))
    riwayat = db.execute("""SELECT pn.*, u.nama FROM penilaian pn JOIN peserta ps ON ps.id = pn.peserta_id JOIN users u ON u.id = ps.user_id
                            WHERE pn.penilai_id = ? ORDER BY pn.id DESC""", (g.user["id"],)).fetchall()
    return render_template("penilaian.html", daftar=daftar, riwayat=riwayat)

@bp.route("/nilai")
@role_required("mahasiswa")
def nilai_saya():
    db = get_db()
    rows = db.execute("""SELECT pn.*, pe.nama AS penilai FROM penilaian pn JOIN peserta ps ON ps.id = pn.peserta_id
                         JOIN users pe ON pe.id = pn.penilai_id WHERE ps.user_id = ? ORDER BY pn.id DESC""", (g.user["id"],)).fetchall()
    rata = round(sum(r["nilai"] for r in rows) / len(rows), 1) if rows else None
    return render_template("nilai.html", rows=rows, rata=rata)
