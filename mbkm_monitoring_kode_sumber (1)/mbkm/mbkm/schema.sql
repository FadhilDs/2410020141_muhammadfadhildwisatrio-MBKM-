-- Skema basis data (Sprint 0, sesuai ERD laporan)
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nama TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('admin','mahasiswa','dpl','mitra')),
  nim_nidn TEXT,
  aktif INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS mitra (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nama_mitra TEXT NOT NULL,
  alamat TEXT,
  kontak TEXT
);
CREATE TABLE IF NOT EXISTS program (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  mitra_id INTEGER NOT NULL REFERENCES mitra(id),
  nama_program TEXT NOT NULL,
  jenis TEXT NOT NULL,
  tgl_mulai TEXT NOT NULL,
  tgl_selesai TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS peserta (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id),
  program_id INTEGER NOT NULL REFERENCES program(id),
  dpl_id INTEGER REFERENCES users(id),
  pembimbing_mitra_id INTEGER REFERENCES users(id),
  status TEXT NOT NULL DEFAULT 'Menunggu' CHECK (status IN ('Menunggu','Disetujui','Ditolak')),
  UNIQUE (user_id, program_id)
);
CREATE TABLE IF NOT EXISTS logbook (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  peserta_id INTEGER NOT NULL REFERENCES peserta(id),
  tanggal TEXT NOT NULL,
  kegiatan TEXT NOT NULL,
  durasi_jam REAL NOT NULL CHECK (durasi_jam > 0 AND durasi_jam <= 24),
  status TEXT NOT NULL DEFAULT 'Menunggu verifikasi' CHECK (status IN ('Menunggu verifikasi','Disetujui','Revisi')),
  catatan TEXT,
  UNIQUE (peserta_id, tanggal)
);
CREATE TABLE IF NOT EXISTS laporan (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  peserta_id INTEGER NOT NULL REFERENCES peserta(id),
  jenis TEXT NOT NULL CHECK (jenis IN ('mingguan','akhir')),
  berkas TEXT NOT NULL,
  nama_asli TEXT NOT NULL,
  tgl_unggah TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS penilaian (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  peserta_id INTEGER NOT NULL REFERENCES peserta(id),
  penilai_id INTEGER NOT NULL REFERENCES users(id),
  aspek TEXT NOT NULL,
  nilai INTEGER NOT NULL CHECK (nilai BETWEEN 0 AND 100),
  komentar TEXT
);
CREATE TABLE IF NOT EXISTS notifikasi (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id),
  pesan TEXT NOT NULL,
  dibaca INTEGER NOT NULL DEFAULT 0,
  dibuat TEXT NOT NULL
);
