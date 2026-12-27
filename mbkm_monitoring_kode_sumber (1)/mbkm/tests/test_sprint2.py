from conftest import login, post, seed_program, hari, uid
from mbkm.db import get_db

def test_tc04_admin_tambah_program_valid(client, app):
    login(client, "admin@contoh.id")
    post(client, "/admin/mitra", {"nama_mitra": "PT Contoh", "alamat": "Malang"})
    r = post(client, "/admin/program", {"nama_program": "Magang Merdeka", "jenis": "Magang", "mitra_id": "1",
                                        "tgl_mulai": hari(0), "tgl_selesai": hari(30)})
    assert r.status_code == 302
    assert "Magang Merdeka" in client.get("/admin/program").get_data(as_text=True)

def test_fr03_tanggal_terbalik_dan_mitra_tidak_ada_ditolak(client, app):
    seed_program(app)
    login(client, "admin@contoh.id")
    r = post(client, "/admin/program", {"nama_program": "X", "jenis": "Magang", "mitra_id": "1",
                                        "tgl_mulai": hari(10), "tgl_selesai": hari(1)}, page="/admin/program")
    assert "Tanggal tidak valid" in r.get_data(as_text=True)
    r = post(client, "/admin/program", {"nama_program": "X", "jenis": "Magang", "mitra_id": "99",
                                        "tgl_mulai": hari(1), "tgl_selesai": hari(2)}, page="/admin/program")
    assert "wajib diisi" in r.get_data(as_text=True)

def test_tc05_mahasiswa_daftar_program_aktif(client, app):
    seed_program(app)
    login(client, "mhs@contoh.id")
    r = post(client, "/program/1/daftar", {}, page="/program")
    assert r.status_code == 302
    with app.app_context():
        ps = get_db().execute("SELECT * FROM peserta").fetchone()
        assert ps["status"] == "Menunggu"

def test_fr04_daftar_dua_kali_ditolak(client, app):
    seed_program(app)
    login(client, "mhs@contoh.id")
    post(client, "/program/1/daftar", {}, page="/program")
    r = post(client, "/program/1/daftar", {}, page="/program")
    assert "sudah terdaftar" in client.get("/program").get_data(as_text=True).lower()
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) c FROM peserta").fetchone()["c"] == 1

def test_fr04_program_berakhir_tidak_bisa_didaftar(client, app):
    seed_program(app, mulai=-60, selesai=-5)
    login(client, "mhs@contoh.id")
    post(client, "/program/1/daftar", {}, page="/program")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) c FROM peserta").fetchone()["c"] == 0

def test_fr04_admin_setujui_dengan_dpl(client, app):
    seed_program(app)
    login(client, "mhs@contoh.id"); post(client, "/program/1/daftar", {}, page="/program")
    client.post("/logout", data={"csrf_token": __import__("conftest").token(client, "/program")})
    login(client, "admin@contoh.id")
    r = post(client, "/admin/peserta/1/proses", {"aksi": "setujui"}, page="/admin/peserta")      # tanpa DPL
    with app.app_context():
        assert get_db().execute("SELECT status FROM peserta").fetchone()["status"] == "Menunggu"
    post(client, "/admin/peserta/1/proses", {"aksi": "setujui", "dpl_id": str(uid(app, "dpl@contoh.id"))}, page="/admin/peserta")
    with app.app_context():
        ps = get_db().execute("SELECT * FROM peserta").fetchone()
        assert ps["status"] == "Disetujui" and ps["dpl_id"] == uid(app, "dpl@contoh.id")

def test_fr04_dosen_tidak_boleh_mendaftar(client, app):
    seed_program(app)
    login(client, "dpl@contoh.id")
    assert client.get("/program").status_code == 403
