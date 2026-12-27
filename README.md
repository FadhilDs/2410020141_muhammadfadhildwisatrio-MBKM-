# Aplikasi Monitoring MBKM UNIKAMA

Aplikasi web untuk memantau kegiatan mahasiswa MBKM: pendaftaran program, logbook, verifikasi pembimbing, laporan, penilaian, dan rekap. Dikerjakan dengan Agile Scrum (5 sprint) sebagai project mata kuliah Rekayasa Perangkat Lunak.

Project ini adalah pengembangan lanjutan dari penelitian Santoso dkk. (2022). Aplikasinya dibangun ulang karena kode versi sebelumnya tidak tersedia. Ini project akademik, bukan sistem resmi UNIKAMA, dan seluruh data contohnya fiktif.

## Fitur

| Peran | Fitur |
|---|---|
| Admin | Kelola pengguna, mitra, dan program; persetujuan peserta; dashboard; rekap dan ekspor CSV |
| Mahasiswa | Daftar program, isi logbook, unggah laporan PDF, lihat nilai |
| DPL | Verifikasi logbook dan memberi penilaian |
| Pembimbing mitra | Verifikasi logbook dan memberi penilaian |

Semua pengguna mendapat notifikasi dalam aplikasi dan dapat mengubah profil serta kata sandi.

## Teknologi

Python, Flask, SQLite, Jinja2, pytest, dan Gunicorn (untuk uji beban).

## Cara menjalankan

Jalankan dari folder yang berisi `requirements.txt`.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python seed.py                   # membuat data contoh (menghapus basis data lama)
flask --app mbkm run
```

Buka http://127.0.0.1:5000.

## Akun contoh

Kata sandi semua akun: `Rahasia123` (hanya untuk percobaan lokal).

| Peran | Email |
|---|---|
| Admin | admin@contoh.id |
| Mahasiswa | mhs1@contoh.id |
| DPL | dpl1@contoh.id |
| Pembimbing mitra | mitra1@contoh.id |

## Pengujian

```bash
python -m pytest -v              # 47 kasus uji
```

Uji beban (Linux/macOS), memakai dua terminal:

```bash
# Terminal 1
python seed.py 50
gunicorn -w 2 --threads 4 -b 127.0.0.1:8000 "mbkm:create_app()"

# Terminal 2
pip install requests
python loadtest.py 50
```

## Pengingat logbook

```bash
flask --app mbkm kirim-pengingat
```

Perintah ini dapat dijadwalkan harian, misalnya dengan cron.

## Struktur

```
mbkm/          modul aplikasi, templates, dan schema.sql
tests/         pengujian otomatis per sprint
seed.py        data contoh
loadtest.py    uji beban
```

## Catatan keamanan

Sebelum dipakai di luar komputer lokal, atur variabel lingkungan `SECRET_KEY`, gunakan HTTPS dan server WSGI, serta jangan memuat data atau akun contoh.

## Penulis

Muhammad Fadhil Dwi Satrio (2410020141), Sistem Informasi, Universitas Islam Kalimantan Muhammad Arsyad Al Banjari.

## Rujukan

Santoso, H., Pungki, D., Aziz, A., & Zaini, A. (2022). Implementasi Agile Scrum pada proses pengembangan aplikasi monitoring MBKM di UNIKAMA. *RAINSTEK*, 4(4), 208–215.
