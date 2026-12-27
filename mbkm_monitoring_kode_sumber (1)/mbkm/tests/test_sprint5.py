import io
from datetime import date, timedelta
from conftest import login, post, peserta_siap, hari, uid, logout
from mbkm.db import get_db
from mbkm.notif import kirim_pengingat

def test_fr10_notifikasi_tampil_dan_ditandai_dibaca(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    post(client, "/logbook", {"peserta_id": "1", "tanggal": hari(-1), "kegiatan": "Kerja", "durasi_jam": "2"}); logout(client, "/logbook")
    login(client, "dpl@contoh.id")
    html = client.get("/notifikasi").get_data(as_text=True)
    assert "menunggu verifikasi" in html and "Notifikasi (1)" in client.get("/dashboard").get_data(as_text=True)
    post(client, "/notifikasi/baca", {}, page="/notifikasi")
    assert "Notifikasi (" not in client.get("/dashboard").get_data(as_text=True)

def test_fr10_notifikasi_hanya_milik_sendiri(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    post(client, "/logbook", {"peserta_id": "1", "tanggal": hari(-1), "kegiatan": "Rahasia", "durasi_jam": "2"}); logout(client, "/logbook")
    login(client, "mhs2@contoh.id")
    assert "menunggu verifikasi" not in client.get("/notifikasi").get_data(as_text=True)

def test_fr10_pengingat_untuk_yang_belum_lapor(client, app):
    peserta_siap(app, mulai=-10)
    with app.app_context():
        assert kirim_pengingat(get_db(), hari_batas=3) == 1
        get_db().execute("INSERT INTO logbook (peserta_id,tanggal,kegiatan,durasi_jam) VALUES (1,?,?,2)", (hari(-1), "x")); get_db().commit()
        assert kirim_pengingat(get_db(), hari_batas=3) == 0

def test_nfr02_password_tersimpan_sebagai_hash(app):
    with app.app_context():
        for r in get_db().execute("SELECT password_hash FROM users").fetchall():
            assert "Rahasia123" not in r["password_hash"] and r["password_hash"].split(":")[0] in ("scrypt", "pbkdf2")

def test_nfr02_header_keamanan_dan_cookie(client):
    r = client.get("/login")
    assert r.headers["X-Frame-Options"] == "DENY" and "default-src" in r.headers["Content-Security-Policy"]
    assert "HttpOnly" in r.headers.get("Set-Cookie", "")

def test_nfr02_xss_dilepas_pada_tampilan(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    post(client, "/logbook", {"peserta_id": "1", "tanggal": hari(-1), "kegiatan": "<script>alert(1)</script>", "durasi_jam": "2"})
    html = client.get("/logbook").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html

def test_nfr02_berkas_sangat_besar_ditolak_413(client, app):
    peserta_siap(app); login(client, "mhs@contoh.id")
    r = post(client, "/laporan", {"peserta_id": "1", "jenis": "akhir", "berkas": (io.BytesIO(b"%PDF" + b"0" * (4 * 1024 * 1024)), "x.pdf")}, page="/laporan")
    assert r.status_code == 413

def test_nfr02_halaman_terbatas_butuh_login(client):
    for url in ("/dashboard", "/logbook", "/admin/users", "/verifikasi", "/notifikasi", "/admin/rekap.csv"):
        assert client.get(url).status_code == 302, url

def test_nfr05_backup_dan_restore_basis_data(app, tmp_path):
    import sqlite3
    peserta_siap(app)
    with app.app_context():
        asal = sqlite3.connect(app.config["DATABASE"]); cadangan = sqlite3.connect(tmp_path / "bak.sqlite")
        asal.backup(cadangan); cadangan.close(); asal.close()
        hitung = lambda c: [c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("users", "program", "peserta")]
        c2 = sqlite3.connect(tmp_path / "bak.sqlite")
        assert hitung(c2) == [5, 1, 1]
