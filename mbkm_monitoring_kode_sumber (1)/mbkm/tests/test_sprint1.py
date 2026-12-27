from conftest import login, post, token
from mbkm.db import get_db

def test_tc01_login_valid_masuk_dashboard(client):
    r = login(client, "mhs@contoh.id")
    assert r.status_code == 302
    assert client.get("/").status_code in (200, 302)

def test_tc02_login_password_salah_ditolak(client):
    r = login(client, "mhs@contoh.id", "salah-salah")
    assert r.status_code == 200 and "Email atau password salah" in r.get_data(as_text=True)
    assert client.get("/admin/users").status_code == 302   # tetap belum login

def test_tc03_mahasiswa_tidak_boleh_halaman_admin(client):
    login(client, "mhs@contoh.id")
    assert client.get("/admin/users").status_code == 403

def test_fr01_post_tanpa_csrf_ditolak(client):
    assert client.post("/login", data={"email": "mhs@contoh.id", "password": "Rahasia123"}).status_code == 400

def test_fr01_sql_injection_tidak_lolos(client):
    r = login(client, "' OR '1'='1' --", "x")
    assert r.status_code == 200

def test_fr02_admin_tambah_dan_nonaktifkan_pengguna(client, app):
    login(client, "admin@contoh.id")
    r = post(client, "/admin/users", {"nama": "Baru", "email": "baru@contoh.id", "role": "mahasiswa",
                                      "password": "Password123", "nim_nidn": "1"})
    assert r.status_code == 302
    with app.app_context():
        u = get_db().execute("SELECT * FROM users WHERE email='baru@contoh.id'").fetchone()
        assert u and u["password_hash"] != "Password123"
    post(client, f"/admin/users/{u['id']}/toggle", {}, page="/admin/users")
    client.post("/logout", data={"csrf_token": token(client, "/admin/users")})
    assert login(client, "baru@contoh.id", "Password123").status_code == 200   # nonaktif tak bisa login

def test_fr02_validasi_email_duplikat_dan_password_pendek(client):
    login(client, "admin@contoh.id")
    r = post(client, "/admin/users", {"nama": "X", "email": "mhs@contoh.id", "role": "mahasiswa", "password": "Password123"}, page="/admin/users")
    assert "Email sudah terdaftar" in r.get_data(as_text=True)
    r = post(client, "/admin/users", {"nama": "X", "email": "x@contoh.id", "role": "mahasiswa", "password": "pendek"}, page="/admin/users")
    assert "minimal 8" in r.get_data(as_text=True)

def test_fr12_ubah_profil_dan_password(client):
    login(client, "mhs@contoh.id")
    r = post(client, "/profil", {"nama": "Nama Baru", "password_lama": "Rahasia123", "password_baru": "PasswordBaru1"})
    assert r.status_code == 302
    client.post("/logout", data={"csrf_token": token(client, "/profil")})
    assert login(client, "mhs@contoh.id", "PasswordBaru1").status_code == 302

def test_fr12_password_lama_salah(client):
    login(client, "mhs@contoh.id")
    r = post(client, "/profil", {"nama": "A", "password_lama": "salah", "password_baru": "PasswordBaru1"})
    assert "Password lama tidak sesuai" in r.get_data(as_text=True)
