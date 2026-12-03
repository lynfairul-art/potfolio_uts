# Portofolio / CV Dinamis

Website portofolio dengan halaman publik untuk menampilkan profil dan dasbor admin untuk mengedit isinya.
Dibuat untuk UTS Pemrograman Web.

## Fitur

- **Halaman publik** (`/`): profil, skills, pengalaman kerja, proyek, dan riwayat pendidikan.
- **Dasbor admin** (`/admin`): login, edit profil, dan CRUD penuh untuk skills, pengalaman, proyek, dan pendidikan.
- **Validasi** di sisi server (wajib isi, panjang maksimal, format email dan URL, rentang level 0-100) plus validasi bawaan HTML5.
- **Keamanan dasar**: password di-hash, token CSRF pada semua form POST, query SQL berparameter, output di-escape oleh Jinja2.
- **API JSON** (read-only): `/api/portfolio`, `/api/skills`, `/api/projects/1`, dst.
- **Responsif**: tampilan menyesuaikan layar HP sampai desktop.

## Teknologi

| Bagian | Teknologi |
| --- | --- |
| Backend | Python 3 + Flask |
| Database | SQLite |
| Frontend | HTML5, CSS3, sedikit JavaScript |
| Data | JSON (`seed.json` untuk data awal, endpoint `/api/*` untuk keluaran) |

## Cara menjalankan secara lokal

```bash
# 1. Clone repositori
git clone <url-repo-kamu>
cd portfolio

# 2. Buat virtual environment (disarankan)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Pasang dependensi
pip install -r requirements.txt

# 4. Jalankan aplikasi
python app.py
```

Buka <http://127.0.0.1:5000>. Database `portfolio.db` dibuat otomatis dan diisi dari `seed.json` saat pertama kali jalan.

### Login admin

Buka <http://127.0.0.1:5000/admin/login>.

- Username: `admin`
- Password: `admin123`

Ganti lewat environment variable sebelum deploy:

| Variable | Fungsi | Default |
| --- | --- | --- |
| `ADMIN_USER` | Username admin | `admin` |
| `ADMIN_PASSWORD` | Password admin | `admin123` |
| `SECRET_KEY` | Kunci sesi Flask | nilai dev (wajib diganti di produksi) |
| `DATABASE_PATH` | Lokasi file SQLite | `portfolio.db` |

## Struktur proyek

```
portfolio/
├── app.py              # Aplikasi Flask: routes, CRUD, validasi, API
├── schema.sql          # Skema tabel SQLite
├── seed.json           # Data awal (format JSON)
├── requirements.txt
├── Procfile            # Untuk deploy (gunicorn)
├── templates/          # Template HTML5 (Jinja2)
└── static/
    ├── css/style.css
    └── js/main.js
```

## Deploy

- **PythonAnywhere**: paling aman untuk SQLite karena file sistemnya permanen. Upload kode, buat virtualenv, lalu arahkan WSGI ke `app.app`.
- **Render / Railway**: start command `gunicorn app:app`. Pada paket gratis disk bisa tereset saat redeploy, jadi data yang diubah lewat dasbor bisa hilang kecuali memakai persistent disk (set `DATABASE_PATH` ke path disk tersebut).
