from datetime import date, timedelta
from conftest import login, post, peserta_siap, hari, uid, logout
from mbkm.db import get_db

def _logbook(app, tanggal, status="Disetujui", jam=4):
    with app.app_context():
        get_db().execute("INSERT INTO logbook (peserta_id,tanggal,kegiatan,durasi_jam,status) VALUES (1,?,?,?,?)", (tanggal, "Kegiatan", jam, status))
        get_db().commit()

def test_tc11_dashboard_admin_sesuai_data(client, app):
    peserta_siap(app)
    _logbook(app, hari(-1)); _logbook(app, hari(-2), "Menunggu verifikasi")
    login(client, "admin@contoh.id")
    html = client.get("/dashboard").get_data(as_text=True)
    assert "Mahasiswa Contoh" in html and "Peserta aktif" in html
    row = [l for l in html.splitlines() if "Mahasiswa Contoh" in l]
    assert row

def test_fr08_deteksi_peserta_tidak_aktif(client, app):
    peserta_siap(app, mulai=-30)
    _logbook(app, hari(-20))                       # terakhir lapor 20 hari lalu
    login(client, "dpl@contoh.id")
    assert "Tidak aktif melapor" in client.get("/dashboard").get_data(as_text=True)

def test_fr08_peserta_aktif_tidak_ditandai(client, app):
    peserta_siap(app, mulai=-30)
    _logbook(app, hari(-1))
    login(client, "dpl@contoh.id")
    html = client.get("/dashboard").get_data(as_text=True)
    assert "Tidak aktif melapor</span>" not in html

def test_fr08_dashboard_mahasiswa_hanya_data_sendiri(client, app):
    peserta_siap(app); _logbook(app, hari(-1))
    login(client, "mhs2@contoh.id")
    assert "Mahasiswa Contoh" not in client.get("/dashboard").get_data(as_text=True)

def test_fr09_dpl_menilai_dan_mahasiswa_melihat(client, app):
    peserta_siap(app); login(client, "dpl@contoh.id")
    r = post(client, "/penilaian", {"peserta_id": "1", "aspek": "Disiplin", "nilai": "88", "komentar": "Baik"})
    assert r.status_code == 302
    logout(client, "/penilaian"); login(client, "mhs@contoh.id")
    html = client.get("/nilai").get_data(as_text=True)
    assert "Disiplin" in html and "88" in html

def test_fr09_nilai_di_luar_rentang_ditolak(client, app):
    peserta_siap(app); login(client, "dpl@contoh.id")
    for n in ("101", "-1", "abc", ""):
        post(client, "/penilaian", {"peserta_id": "1", "aspek": "Disiplin", "nilai": n}, page="/penilaian")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) c FROM penilaian").fetchone()["c"] == 0

def test_fr09_menilai_peserta_bukan_bimbingan_ditolak(client, app):
    peserta_siap(app)
    with app.app_context():
        get_db().execute("INSERT INTO users (nama,email,password_hash,role) SELECT 'DPL Lain','dpl2@contoh.id',password_hash,'dpl' FROM users LIMIT 1"); get_db().commit()
    login(client, "dpl2@contoh.id")
    post(client, "/penilaian", {"peserta_id": "1", "aspek": "X", "nilai": "80"}, page="/penilaian")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) c FROM penilaian").fetchone()["c"] == 0

def test_tc12_ekspor_rekap_csv_sesuai_data(client, app):
    peserta_siap(app); _logbook(app, hari(-1), jam=3); _logbook(app, hari(-2), jam=5)
    login(client, "admin@contoh.id")
    r = client.get("/admin/rekap.csv")
    assert r.status_code == 200 and r.mimetype == "text/csv"
    baris = r.get_data(as_text=True).strip().splitlines()
    assert baris[0].startswith("Nama,NIM") and len(baris) == 2
    assert "Mahasiswa Contoh" in baris[1] and ",2,2,8.0," in baris[1]

def test_fr11_csv_menetralkan_formula_berbahaya(client, app):
    peserta_siap(app)
    with app.app_context():
        get_db().execute("UPDATE users SET nama='=HYPERLINK(\"x\")' WHERE email='mhs@contoh.id'"); get_db().commit()
    login(client, "admin@contoh.id")
    assert "'=HYPERLINK" in client.get("/admin/rekap.csv").get_data(as_text=True)

def test_fr11_rekap_hanya_admin(client, app):
    login(client, "dpl@contoh.id")
    assert client.get("/admin/rekap.csv").status_code == 403
