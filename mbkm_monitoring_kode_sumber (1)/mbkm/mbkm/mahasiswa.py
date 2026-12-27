from datetime import date
from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from .db import get_db
from .notif import notify_role
from .security import role_required

bp = Blueprint("mahasiswa", __name__)

@bp.route("/program")
@role_required("mahasiswa")
def program():
    db = get_db()
    aktif = db.execute("""SELECT p.*, m.nama_mitra FROM program p JOIN mitra m ON m.id = p.mitra_id
                          WHERE p.tgl_selesai >= ? ORDER BY p.tgl_mulai""", (date.today().isoformat(),)).fetchall()
    saya = db.execute("""SELECT ps.*, pr.nama_program FROM peserta ps JOIN program pr ON pr.id = ps.program_id
                         WHERE ps.user_id = ? ORDER BY ps.id DESC""", (g.user["id"],)).fetchall()
    terdaftar = {r["program_id"] for r in saya}
    return render_template("mhs_program.html", aktif=aktif, saya=saya, terdaftar=terdaftar)

@bp.route("/program/<int:pid>/daftar", methods=("POST",))
@role_required("mahasiswa")
def daftar(pid):
    db = get_db()
    pr = db.execute("SELECT * FROM program WHERE id = ?", (pid,)).fetchone()
    if pr is None or pr["tgl_selesai"] < date.today().isoformat():
        flash("Program tidak tersedia untuk pendaftaran.", "error")
    elif db.execute("SELECT 1 FROM peserta WHERE user_id=? AND program_id=?", (g.user["id"], pid)).fetchone():
        flash("Anda sudah terdaftar pada program ini.", "error")
    else:
        db.execute("INSERT INTO peserta (user_id, program_id) VALUES (?,?)", (g.user["id"], pid))
        notify_role(db, "admin", f"Pendaftaran baru dari {g.user['nama']} pada program {pr['nama_program']}.")
        db.commit()
        flash("Pendaftaran terkirim dan menunggu persetujuan admin.", "ok")
    return redirect(url_for("mahasiswa.program"))

# ---------------- Sprint 3: logbook dan laporan ----------------
import os
import uuid
from datetime import date, datetime
from flask import abort, current_app, send_from_directory
from .notif import notify
from .security import login_required

def _peserta_aktif(db):
    return db.execute("""SELECT ps.*, pr.nama_program, pr.tgl_mulai, pr.tgl_selesai FROM peserta ps
        JOIN program pr ON pr.id = ps.program_id WHERE ps.user_id = ? AND ps.status = 'Disetujui' ORDER BY ps.id""",
                      (g.user["id"],)).fetchall()

def _beritahu_pembimbing(db, ps, pesan):
    for k in ("dpl_id", "pembimbing_mitra_id"):
        if ps[k]:
            notify(db, ps[k], pesan)

def _validasi_logbook(db, ps, f, abaikan_id=None):
    """Mengembalikan (data, pesan_error)."""
    try:
        tgl = date.fromisoformat(f.get("tanggal", ""))
    except ValueError:
        return None, "Tanggal tidak valid."
    if tgl > date.today():
        return None, "Tanggal tidak boleh di masa depan."
    if not (ps["tgl_mulai"] <= tgl.isoformat() <= ps["tgl_selesai"]):
        return None, "Tanggal berada di luar periode program."
    kegiatan = f.get("kegiatan", "").strip()
    if not kegiatan:
        return None, "Uraian kegiatan wajib diisi."
    if len(kegiatan) > 2000:
        return None, "Uraian kegiatan maksimal 2000 karakter."
    try:
        durasi = float(f.get("durasi_jam", "").replace(",", "."))
    except ValueError:
        return None, "Durasi harus berupa angka."
    if not (0 < durasi <= 24):
        return None, "Durasi harus lebih dari 0 dan maksimal 24 jam."
    dup = db.execute("SELECT id FROM logbook WHERE peserta_id=? AND tanggal=?", (ps["id"], tgl.isoformat())).fetchone()
    if dup and dup["id"] != abaikan_id:
        return None, "Logbook pada tanggal tersebut sudah ada."
    return (tgl.isoformat(), kegiatan, durasi), None

@bp.route("/logbook", methods=("GET", "POST"))
@role_required("mahasiswa")
def logbook():
    db = get_db()
    pesertas = _peserta_aktif(db)
    if request.method == "POST":
        pid = request.form.get("peserta_id", "")
        ps = next((p for p in pesertas if str(p["id"]) == pid), None)
        if ps is None:
            flash("Anda belum menjadi peserta aktif pada program mana pun.", "error")
        else:
            data, err = _validasi_logbook(db, ps, request.form)
            if err:
                flash(err, "error")
            else:
                db.execute("INSERT INTO logbook (peserta_id, tanggal, kegiatan, durasi_jam) VALUES (?,?,?,?)", (ps["id"], *data))
                _beritahu_pembimbing(db, ps, f"Logbook baru dari {g.user['nama']} menunggu verifikasi.")
                db.commit()
                flash("Logbook tersimpan dan menunggu verifikasi.", "ok")
                return redirect(url_for("mahasiswa.logbook"))
    rows = db.execute("""SELECT l.* FROM logbook l JOIN peserta ps ON ps.id = l.peserta_id
                         WHERE ps.user_id = ? ORDER BY l.tanggal DESC""", (g.user["id"],)).fetchall()
    return render_template("mhs_logbook.html", rows=rows, pesertas=pesertas, hari_ini=date.today().isoformat())

@bp.route("/logbook/<int:lid>/edit", methods=("POST",))
@role_required("mahasiswa")
def logbook_edit(lid):
    db = get_db()
    lb = db.execute("""SELECT l.*, ps.user_id FROM logbook l JOIN peserta ps ON ps.id = l.peserta_id WHERE l.id = ?""", (lid,)).fetchone()
    if lb is None or lb["user_id"] != g.user["id"]:
        abort(403)
    ps = next((p for p in _peserta_aktif(db) if p["id"] == lb["peserta_id"]), None)
    if lb["status"] != "Revisi" or ps is None:
        flash("Hanya logbook berstatus Revisi yang dapat diubah.", "error")
    else:
        data, err = _validasi_logbook(db, ps, request.form, abaikan_id=lid)
        if err:
            flash(err, "error")
        else:
            db.execute("UPDATE logbook SET tanggal=?, kegiatan=?, durasi_jam=?, status='Menunggu verifikasi' WHERE id=?", (*data, lid))
            _beritahu_pembimbing(db, ps, f"Logbook revisi dari {g.user['nama']} menunggu verifikasi.")
            db.commit()
            flash("Logbook diperbarui dan dikirim ulang.", "ok")
    return redirect(url_for("mahasiswa.logbook"))

@bp.route("/laporan", methods=("GET", "POST"))
@role_required("mahasiswa")
def laporan():
    db = get_db()
    pesertas = _peserta_aktif(db)
    if request.method == "POST":
        ps = next((p for p in pesertas if str(p["id"]) == request.form.get("peserta_id", "")), None)
        jenis, file = request.form.get("jenis", ""), request.files.get("berkas")
        if ps is None:
            flash("Anda belum menjadi peserta aktif pada program mana pun.", "error")
        elif jenis not in ("mingguan", "akhir"):
            flash("Jenis laporan tidak valid.", "error")
        elif file is None or not file.filename:
            flash("Pilih berkas laporan terlebih dahulu.", "error")
        elif not file.filename.lower().endswith(".pdf"):
            flash("Format berkas harus PDF.", "error")
        else:
            isi = file.read(current_app.config["MAX_PDF_BYTES"] + 1)
            if len(isi) > current_app.config["MAX_PDF_BYTES"]:
                flash("Ukuran berkas melebihi batas 2 MB.", "error")
            elif not isi.startswith(b"%PDF"):
                flash("Isi berkas bukan PDF yang valid.", "error")
            else:
                nama = uuid.uuid4().hex + ".pdf"
                with open(os.path.join(current_app.config["UPLOAD_DIR"], nama), "wb") as fh:
                    fh.write(isi)
                db.execute("INSERT INTO laporan (peserta_id, jenis, berkas, nama_asli, tgl_unggah) VALUES (?,?,?,?,?)",
                           (ps["id"], jenis, nama, os.path.basename(file.filename), datetime.now().strftime("%Y-%m-%d %H:%M")))
                _beritahu_pembimbing(db, ps, f"{g.user['nama']} mengunggah laporan {jenis}.")
                db.commit()
                flash("Laporan berhasil diunggah.", "ok")
                return redirect(url_for("mahasiswa.laporan"))
    rows = db.execute("""SELECT lp.* FROM laporan lp JOIN peserta ps ON ps.id = lp.peserta_id
                         WHERE ps.user_id = ? ORDER BY lp.id DESC""", (g.user["id"],)).fetchall()
    return render_template("mhs_laporan.html", rows=rows, pesertas=pesertas)

@bp.route("/laporan/<int:lid>/unduh")
@login_required
def unduh(lid):
    db = get_db()
    lp = db.execute("""SELECT lp.*, ps.user_id, ps.dpl_id, ps.pembimbing_mitra_id FROM laporan lp
                       JOIN peserta ps ON ps.id = lp.peserta_id WHERE lp.id = ?""", (lid,)).fetchone()
    if lp is None:
        abort(404)
    boleh = g.user["role"] == "admin" or g.user["id"] in (lp["user_id"], lp["dpl_id"], lp["pembimbing_mitra_id"])
    if not boleh:
        abort(403)
    return send_from_directory(current_app.config["UPLOAD_DIR"], lp["berkas"], as_attachment=True, download_name=lp["nama_asli"])
