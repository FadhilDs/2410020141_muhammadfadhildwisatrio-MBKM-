import io
from conftest import login, post, peserta_siap, hari, uid, logout
from mbkm.db import get_db

def _isi(app, **kw):
    d = {"peserta_id": "1", "tanggal": hari(-1), "kegiatan": "Membuat modul laporan", "durasi_jam": "4"}
    d.update(kw)
    return d

def test_tc06_logbook_valid_tersimpan_menunggu(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    r = post(client, "/logbook", _isi(app))
    assert r.status_code == 302
    with app.app_context():
        lb = get_db().execute("SELECT * FROM logbook").fetchone()
        assert lb["status"] == "Menunggu verifikasi"
        assert get_db().execute("SELECT COUNT(*) c FROM notifikasi WHERE user_id=?", (uid(app, "dpl@contoh.id"),)).fetchone()["c"] == 1

def test_tc07_logbook_tidak_valid_ditolak(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    for bad in ({"kegiatan": "   "}, {"durasi_jam": "0"}, {"durasi_jam": "25"}, {"durasi_jam": "abc"},
                {"tanggal": hari(3)}, {"tanggal": hari(-30)}, {"tanggal": "bukan-tanggal"}):
        post(client, "/logbook", _isi(app, **bad), page="/logbook")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) c FROM logbook").fetchone()["c"] == 0

def test_fr05_batas_durasi_24_jam_diterima(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    post(client, "/logbook", _isi(app, durasi_jam="24"))
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) c FROM logbook").fetchone()["c"] == 1

def test_fr05_logbook_tanggal_sama_ditolak(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    post(client, "/logbook", _isi(app)); r = post(client, "/logbook", _isi(app), page="/logbook")
    assert "sudah ada" in r.get_data(as_text=True)

def test_fr05_mahasiswa_belum_disetujui_tidak_bisa_isi(client, app):
    login(client, "mhs@contoh.id")
    r = post(client, "/logbook", _isi(app), page="/logbook")
    assert "belum menjadi peserta aktif" in r.get_data(as_text=True)

def test_tc08_dpl_setujui_logbook_dan_mahasiswa_diberi_notifikasi(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id"); post(client, "/logbook", _isi(app)); logout(client, "/logbook")
    login(client, "dpl@contoh.id")
    r = post(client, "/verifikasi/1", {"aksi": "setuju", "catatan": ""}, page="/verifikasi")
    assert r.status_code == 302
    with app.app_context():
        assert get_db().execute("SELECT status FROM logbook").fetchone()["status"] == "Disetujui"
        assert get_db().execute("SELECT COUNT(*) c FROM notifikasi WHERE user_id=?", (uid(app, "mhs@contoh.id"),)).fetchone()["c"] == 1

def test_tc09_revisi_tanpa_catatan_ditolak(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id"); post(client, "/logbook", _isi(app)); logout(client, "/logbook")
    login(client, "dpl@contoh.id")
    r = post(client, "/verifikasi/1", {"aksi": "revisi", "catatan": ""}, page="/verifikasi")
    with app.app_context():
        assert get_db().execute("SELECT status FROM logbook").fetchone()["status"] == "Menunggu verifikasi"
    post(client, "/verifikasi/1", {"aksi": "revisi", "catatan": "Tambahkan detail"}, page="/verifikasi")
    with app.app_context():
        assert get_db().execute("SELECT status FROM logbook").fetchone()["status"] == "Revisi"

def test_fr06_pembimbing_lain_tidak_boleh_memverifikasi(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id"); post(client, "/logbook", _isi(app)); logout(client, "/logbook")
    login(client, "admin@contoh.id")
    assert client.post("/verifikasi/1", data={"aksi": "setuju"}).status_code in (400, 403)
    logout(client, "/admin/users")
    with app.app_context():
        get_db().execute("INSERT INTO users (nama,email,password_hash,role) SELECT 'DPL Lain','dpl2@contoh.id',password_hash,'dpl' FROM users LIMIT 1")
        get_db().commit()
    login(client, "dpl2@contoh.id")
    assert post(client, "/verifikasi/1", {"aksi": "setuju"}, page="/verifikasi").status_code == 403

def test_fr06_mahasiswa_revisi_dan_kirim_ulang(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id"); post(client, "/logbook", _isi(app)); logout(client, "/logbook")
    login(client, "mitra@contoh.id"); post(client, "/verifikasi/1", {"aksi": "revisi", "catatan": "Perjelas"}, page="/verifikasi"); logout(client, "/verifikasi")
    login(client, "mhs@contoh.id")
    post(client, "/logbook/1/edit", {"tanggal": hari(-1), "kegiatan": "Membuat modul laporan beserta pengujian", "durasi_jam": "5"}, page="/logbook")
    with app.app_context():
        lb = get_db().execute("SELECT * FROM logbook").fetchone()
        assert lb["status"] == "Menunggu verifikasi" and lb["durasi_jam"] == 5

def test_tc10_unggah_pdf_valid_dan_tolak_non_pdf(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    pdf = (io.BytesIO(b"%PDF-1.4 isi"), "laporan.pdf")
    r = post(client, "/laporan", {"peserta_id": "1", "jenis": "mingguan", "berkas": pdf})
    assert r.status_code == 302
    for berkas in ((io.BytesIO(b"bukan pdf"), "laporan.txt"), (io.BytesIO(b"bukan pdf"), "palsu.pdf")):
        post(client, "/laporan", {"peserta_id": "1", "jenis": "mingguan", "berkas": berkas}, page="/laporan")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) c FROM laporan").fetchone()["c"] == 1

def test_fr07_pdf_lebih_dari_2mb_ditolak(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    besar = (io.BytesIO(b"%PDF" + b"0" * (2 * 1024 * 1024 + 10)), "besar.pdf")
    r = post(client, "/laporan", {"peserta_id": "1", "jenis": "akhir", "berkas": besar}, page="/laporan")
    assert "2 MB" in r.get_data(as_text=True)

def test_fr07_unduh_hanya_pihak_terkait(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    post(client, "/laporan", {"peserta_id": "1", "jenis": "akhir", "berkas": (io.BytesIO(b"%PDF-1.4 x"), "l.pdf")})
    assert client.get("/laporan/1/unduh").status_code == 200
    logout(client, "/laporan"); login(client, "mhs2@contoh.id")
    assert client.get("/laporan/1/unduh").status_code == 403
