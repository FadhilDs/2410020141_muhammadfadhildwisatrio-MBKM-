from datetime import date
from flask import Blueprint, flash, redirect, render_template, request, url_for
from .db import get_db
from .notif import notify
from .security import role_required

bp = Blueprint("admin_program", __name__, url_prefix="/admin")

def _tgl(s):
    try:
        return date.fromisoformat(s)
    except (ValueError, TypeError):
        return None

@bp.route("/mitra", methods=("GET", "POST"))
@role_required("admin")
def mitra():
    db = get_db()
    if request.method == "POST":
        nama = request.form.get("nama_mitra", "").strip()
        if not nama:
            flash("Nama mitra wajib diisi.", "error")
        else:
            db.execute("INSERT INTO mitra (nama_mitra, alamat, kontak) VALUES (?,?,?)",
                       (nama, request.form.get("alamat", "").strip(), request.form.get("kontak", "").strip()))
            db.commit()
            flash("Mitra berhasil ditambahkan.", "ok")
            return redirect(url_for("admin_program.mitra"))
    return render_template("mitra.html", rows=db.execute("SELECT * FROM mitra ORDER BY id").fetchall())

@bp.route("/program", methods=("GET", "POST"))
@role_required("admin")
def program():
    db = get_db()
    if request.method == "POST":
        f = request.form
        nama, jenis = f.get("nama_program", "").strip(), f.get("jenis", "").strip()
        mulai, selesai = _tgl(f.get("tgl_mulai")), _tgl(f.get("tgl_selesai"))
        ada_mitra = f.get("mitra_id", "").isdigit() and db.execute("SELECT 1 FROM mitra WHERE id=?", (f["mitra_id"],)).fetchone()
        if not nama or not jenis or not ada_mitra:
            flash("Nama program, jenis, dan mitra wajib diisi.", "error")
        elif mulai is None or selesai is None or selesai < mulai:
            flash("Tanggal tidak valid: tanggal selesai harus sama dengan atau setelah tanggal mulai.", "error")
        else:
            db.execute("INSERT INTO program (mitra_id, nama_program, jenis, tgl_mulai, tgl_selesai) VALUES (?,?,?,?,?)",
                       (int(f["mitra_id"]), nama, jenis, mulai.isoformat(), selesai.isoformat()))
            db.commit()
            flash("Program berhasil ditambahkan.", "ok")
            return redirect(url_for("admin_program.program"))
    rows = db.execute("SELECT p.*, m.nama_mitra FROM program p JOIN mitra m ON m.id = p.mitra_id ORDER BY p.id").fetchall()
    mitra_rows = db.execute("SELECT id, nama_mitra FROM mitra ORDER BY nama_mitra").fetchall()
    return render_template("program.html", rows=rows, mitra_rows=mitra_rows)

@bp.route("/peserta")
@role_required("admin")
def peserta():
    db = get_db()
    rows = db.execute("""SELECT ps.*, u.nama AS mhs, u.nim_nidn AS nim, pr.nama_program, d.nama AS dpl, mt.nama AS pmitra
        FROM peserta ps JOIN users u ON u.id = ps.user_id JOIN program pr ON pr.id = ps.program_id
        LEFT JOIN users d ON d.id = ps.dpl_id LEFT JOIN users mt ON mt.id = ps.pembimbing_mitra_id
        ORDER BY ps.id DESC""").fetchall()
    dpls = db.execute("SELECT id, nama FROM users WHERE role='dpl' AND aktif=1 ORDER BY nama").fetchall()
    mitras = db.execute("SELECT id, nama FROM users WHERE role='mitra' AND aktif=1 ORDER BY nama").fetchall()
    return render_template("peserta.html", rows=rows, dpls=dpls, mitras=mitras)

@bp.route("/peserta/<int:pid>/proses", methods=("POST",))
@role_required("admin")
def proses(pid):
    db = get_db()
    ps = db.execute("SELECT * FROM peserta WHERE id = ?", (pid,)).fetchone()
    if ps is None:
        flash("Data peserta tidak ditemukan.", "error")
        return redirect(url_for("admin_program.peserta"))
    aksi = request.form.get("aksi")
    if aksi == "tolak":
        db.execute("UPDATE peserta SET status='Ditolak' WHERE id=?", (pid,))
        notify(db, ps["user_id"], "Pendaftaran program Anda ditolak.")
    elif aksi == "setujui":
        dpl, pm = request.form.get("dpl_id", ""), request.form.get("pembimbing_mitra_id", "")
        dpl_ok = dpl.isdigit() and db.execute("SELECT 1 FROM users WHERE id=? AND role='dpl' AND aktif=1", (dpl,)).fetchone()
        if not dpl_ok:
            flash("DPL wajib dipilih untuk menyetujui pendaftaran.", "error")
            return redirect(url_for("admin_program.peserta"))
        pm_val = int(pm) if pm.isdigit() and db.execute("SELECT 1 FROM users WHERE id=? AND role='mitra'", (pm,)).fetchone() else None
        db.execute("UPDATE peserta SET status='Disetujui', dpl_id=?, pembimbing_mitra_id=? WHERE id=?", (int(dpl), pm_val, pid))
        notify(db, ps["user_id"], "Pendaftaran program Anda disetujui. Anda dapat mengisi logbook.")
        notify(db, int(dpl), "Anda ditetapkan sebagai DPL peserta baru.")
    else:
        flash("Aksi tidak dikenal.", "error")
        return redirect(url_for("admin_program.peserta"))
    db.commit()
    flash("Pendaftaran diproses.", "ok")
    return redirect(url_for("admin_program.peserta"))
