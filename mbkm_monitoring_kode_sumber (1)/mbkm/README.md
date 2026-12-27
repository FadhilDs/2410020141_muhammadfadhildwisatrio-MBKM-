# Aplikasi Monitoring MBKM

Pengembangan lanjutan aplikasi monitoring MBKM (Flask + SQLite), dikerjakan dengan Agile Scrum dalam 5 sprint.

## Menjalankan
    pip install -r requirements.txt
    python seed.py                 # data contoh (fiktif); kata sandi semua akun: Rahasia123
    flask --app mbkm run           # buka http://127.0.0.1:5000  (admin@contoh.id)
    python -m pytest -q            # pengujian otomatis
    flask --app mbkm kirim-pengingat   # pengingat logbook (jadwalkan harian)

## Akun contoh
admin@contoh.id (admin/PPM), mhs1@contoh.id (mahasiswa), dpl1@contoh.id (DPL), mitra1@contoh.id (pembimbing mitra).

## Catatan
Untuk produksi: set SECRET_KEY, jalankan di belakang HTTPS, dan gunakan WSGI server (mis. gunicorn).
