import csv
import io
from flask import Blueprint, Response, render_template
from .db import get_db
from .security import role_required

bp = Blueprint("rekap", __name__, url_prefix="/admin")

SQL = """SELECT u.nama, u.nim_nidn AS nim, pr.nama_program AS program, d.nama AS dpl,
  (SELECT COUNT(*) FROM logbook l WHERE l.peserta_id = ps.id) AS jml_logbook,
  (SELECT COUNT(*) FROM logbook l WHERE l.peserta_id = ps.id AND l.status='Disetujui') AS disetujui,
  (SELECT COALESCE(SUM(durasi_jam),0) FROM logbook l WHERE l.peserta_id = ps.id AND l.status='Disetujui') AS jam,
  (SELECT COUNT(*) FROM laporan lp WHERE lp.peserta_id = ps.id) AS jml_laporan,
  (SELECT ROUND(AVG(nilai),1) FROM penilaian pn WHERE pn.peserta_id = ps.id) AS rata_nilai
  FROM peserta ps JOIN users u ON u.id = ps.user_id JOIN program pr ON pr.id = ps.program_id
  LEFT JOIN users d ON d.id = ps.dpl_id WHERE ps.status = 'Disetujui' ORDER BY u.nama"""

def _aman(v):
    """Mencegah CSV/formula injection pada aplikasi spreadsheet."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s

@bp.route("/rekap")
@role_required("admin")
def rekap():
    return render_template("rekap.html", rows=get_db().execute(SQL).fetchall())

@bp.route("/rekap.csv")
@role_required("admin")
def rekap_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Nama", "NIM", "Program", "DPL", "Jumlah logbook", "Logbook disetujui", "Total jam disetujui", "Jumlah laporan", "Rata-rata nilai"])
    for r in get_db().execute(SQL).fetchall():
        w.writerow([_aman(x) for x in tuple(r)])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=rekap_mbkm.csv"})
