"""Mengisi basis data dengan data contoh (fiktif). Kata sandi seluruh akun contoh: Rahasia123."""
import sys
from datetime import date, timedelta
from werkzeug.security import generate_password_hash
from mbkm import create_app
from mbkm.db import get_db, init_db

def hari(n):
    return (date.today() + timedelta(days=n)).isoformat()

def seed(app, load=0):
    with app.app_context():
        init_db()
        db = get_db()
        pw = generate_password_hash("Rahasia123")
        def user(nama, email, role, nim=""):
            return db.execute("INSERT INTO users (nama,email,password_hash,role,nim_nidn) VALUES (?,?,?,?,?)", (nama, email, pw, role, nim)).lastrowid
        user("Admin PPM", "admin@contoh.id", "admin")
        m = [user(n, f"mhs{i+1}@contoh.id", "mahasiswa", f"24100{i+1:05d}") for i, n in
             enumerate(["Andi Pratama", "Siti Rahma", "Budi Santoso", "Dewi Lestari", "Rizky Maulana"])]
        d1, d2 = user("Dr. Hendra Wijaya", "dpl1@contoh.id", "dpl", "0011220001"), user("Dra. Maya Sari", "dpl2@contoh.id", "dpl", "0011220002")
        p1, p2 = user("Pak Agus (PT Nusantara Digital)", "mitra1@contoh.id", "mitra"), user("Bu Rina (Dinas Kominfo)", "mitra2@contoh.id", "mitra")
        mt1 = db.execute("INSERT INTO mitra (nama_mitra,alamat,kontak) VALUES ('PT Nusantara Digital','Malang','0341-000001')").lastrowid
        mt2 = db.execute("INSERT INTO mitra (nama_mitra,alamat,kontak) VALUES ('Dinas Kominfo','Malang','0341-000002')").lastrowid
        pr1 = db.execute("INSERT INTO program (mitra_id,nama_program,jenis,tgl_mulai,tgl_selesai) VALUES (?,?,?,?,?)",
                         (mt1, "Magang Pengembang Web", "Magang", hari(-30), hari(60))).lastrowid
        pr2 = db.execute("INSERT INTO program (mitra_id,nama_program,jenis,tgl_mulai,tgl_selesai) VALUES (?,?,?,?,?)",
                         (mt2, "Studi Independen Data Analyst", "Studi Independen", hari(-25), hari(65))).lastrowid
        db.execute("INSERT INTO program (mitra_id,nama_program,jenis,tgl_mulai,tgl_selesai) VALUES (?,?,?,?,?)",
                   (mt1, "Proyek Desa Digital", "Proyek Desa", hari(5), hari(95)))
        def peserta(u, pr, dpl, pm, status="Disetujui"):
            return db.execute("INSERT INTO peserta (user_id,program_id,dpl_id,pembimbing_mitra_id,status) VALUES (?,?,?,?,?)", (u, pr, dpl, pm, status)).lastrowid
        ps = [peserta(m[0], pr1, d1, p1), peserta(m[1], pr1, d1, p1), peserta(m[2], pr2, d2, p2), peserta(m[3], pr2, d2, p2)]
        peserta(m[4], pr1, None, None, "Menunggu")
        kegiatan = ["Menyusun rancangan basis data", "Membuat halaman login", "Mengikuti rapat mingguan dengan mitra",
                    "Menguji fitur pelaporan", "Membuat dokumentasi API", "Menganalisis data penjualan", "Membuat dashboard ringkasan"]
        pola = {ps[0]: range(1, 11), ps[1]: range(1, 8), ps[2]: [1, 2, 3, 4, 5, 9, 10, 11, 12], ps[3]: [18, 19, 20, 21]}   # ps[3]: lama tidak melapor
        for pid, hs in pola.items():
            for k, h in enumerate(hs):
                status = "Disetujui" if k % 4 != 3 else ("Revisi" if k % 8 == 3 else "Menunggu verifikasi")
                if h <= 1: status = "Menunggu verifikasi"
                db.execute("INSERT INTO logbook (peserta_id,tanggal,kegiatan,durasi_jam,status,catatan) VALUES (?,?,?,?,?,?)",
                           (pid, hari(-h), kegiatan[(pid + k) % len(kegiatan)], 4 + (k % 3), status, "Mohon perjelas hasil kerja." if status == "Revisi" else None))
        db.execute("INSERT INTO penilaian (peserta_id,penilai_id,aspek,nilai,komentar) VALUES (?,?,?,?,?)", (ps[0], d1, "Disiplin", 88, "Konsisten melapor."))
        db.execute("INSERT INTO penilaian (peserta_id,penilai_id,aspek,nilai,komentar) VALUES (?,?,?,?,?)", (ps[0], p1, "Kompetensi teknis", 85, "Baik."))
        db.execute("INSERT INTO notifikasi (user_id,pesan,dibaca,dibuat) VALUES (?,?,0,?)", (m[0], "Logbook tanggal %s berstatus Disetujui." % hari(-2), hari(-1) + " 09:10"))
        for i in range(load):
            u = user(f"Beban {i}", f"load{i}@contoh.id", "mahasiswa", f"9{i:05d}")
            pid = peserta(u, pr1, d1, p1)
            for h in range(1, 6):
                db.execute("INSERT INTO logbook (peserta_id,tanggal,kegiatan,durasi_jam,status) VALUES (?,?,?,?,?)", (pid, hari(-h), "Kegiatan uji beban", 3, "Disetujui"))
        db.commit()

if __name__ == "__main__":
    app = create_app()
    import os
    if os.path.exists(app.config["DATABASE"]): os.remove(app.config["DATABASE"])
    seed(app, load=int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    print("Data contoh dimuat:", app.config["DATABASE"])
