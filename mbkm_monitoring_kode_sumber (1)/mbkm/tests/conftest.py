import re
from datetime import date, timedelta
import pytest
from werkzeug.security import generate_password_hash
from mbkm import create_app
from mbkm.db import get_db, init_db

@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "t.sqlite"), "UPLOAD_DIR": str(tmp_path / "up"),
                      "SECRET_KEY": "test"})
    with app.app_context():
        init_db()
        db = get_db()
        for nama, email, role, nim in [("Admin Contoh", "admin@contoh.id", "admin", ""),
                                       ("Mahasiswa Contoh", "mhs@contoh.id", "mahasiswa", "2410000001"),
                                       ("Mahasiswa Dua", "mhs2@contoh.id", "mahasiswa", "2410000002"),
                                       ("Dosen Contoh", "dpl@contoh.id", "dpl", "0011223344"),
                                       ("Pembimbing Mitra", "mitra@contoh.id", "mitra", "")]:
            db.execute("INSERT INTO users (nama,email,password_hash,role,nim_nidn) VALUES (?,?,?,?,?)",
                       (nama, email, generate_password_hash("Rahasia123"), role, nim))
        db.commit()
    return app

@pytest.fixture
def client(app):
    return app.test_client()

def token(client, url="/login"):
    html = client.get(url).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([0-9a-f]+)"', html).group(1)

def login(client, email, pw="Rahasia123"):
    t = token(client)
    return client.post("/login", data={"email": email, "password": pw, "csrf_token": t})

def post(client, url, data, page=None):
    """POST dengan token CSRF yang diambil dari halaman form."""
    t = token(client, page or url)
    d = dict(data); d["csrf_token"] = t
    return client.post(url, data=d)

def hari(n=0):
    return (date.today() + timedelta(days=n)).isoformat()

def seed_program(app, mulai=-10, selesai=60):
    with app.app_context():
        db = get_db()
        db.execute("INSERT INTO mitra (nama_mitra) VALUES ('Mitra Contoh')")
        db.execute("INSERT INTO program (mitra_id,nama_program,jenis,tgl_mulai,tgl_selesai) VALUES (1,'Magang Contoh','Magang',?,?)",
                   (hari(mulai), hari(selesai)))
        db.commit()

def uid(app, email):
    with app.app_context():
        return get_db().execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()["id"]

def peserta_siap(app, mulai=-10, selesai=60):
    """Satu mahasiswa disetujui dengan DPL dan pembimbing mitra."""
    seed_program(app, mulai, selesai)
    with app.app_context():
        db = get_db()
        db.execute("INSERT INTO peserta (user_id,program_id,dpl_id,pembimbing_mitra_id,status) VALUES (?,?,?,?, 'Disetujui')",
                   (uid(app, "mhs@contoh.id"), 1, uid(app, "dpl@contoh.id"), uid(app, "mitra@contoh.id")))
        db.commit()

def logout(client, page="/"):
    client.post("/logout", data={"csrf_token": token(client, page)})
