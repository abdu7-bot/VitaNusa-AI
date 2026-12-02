# Self-Hosting VPS Portability Guide (`OP001`)

Panduan ini menghilangkan ketergantungan pada Render (free tier) maupun GitHub Pages. Anda dapat memindahkan seluruh aplikasi VitaNusa AI ke VPS Linux kecil (1 vCPU / 1 GB RAM) dalam hitungan menit dengan HTTPS otomatis melalui Caddy.

---

## Opsi A — Docker Compose + Caddy (Disarankan)

1. Build frontend statis dengan origin HTTPS produksi (`quran-explorer.js` mewajibkan URL origin `http://`/`https://` penuh pada domain publik; same-origin kosong hanya diizinkan pada `localhost`):
   ```bash
   npm ci
   VITE_NUSA_BACKEND_ASK_URL=https://domain-anda.example/ask \
   VITE_ISLAMIC_API_BASE=https://domain-anda.example \
   npm run build
   ```
   *(Sebagai alternatif atau bila domain frontend/backend terpisah, Anda juga dapat mengatur `<meta name="vitanusa-api-base" content="https://domain-anda.example">` pada `quran.html`.)*

2. Jalankan stack produksi ter-hardening (atur `VITANUSA_TRUSTED_PROXY_IPS` sesuai subnet/IP gateway Docker Caddy agar pembatasan laju memakai IP klien asli):
   ```bash
   VITANUSA_DOMAIN=domain-anda.example \
   VITANUSA_ALLOWED_ORIGINS=https://domain-anda.example \
   VITANUSA_TRUSTED_PROXY_IPS=172.16.0.0/12 \
   docker compose -f deploy/self-host/docker-compose.yml up -d --build
   ```

3. Verifikasi startup, isi korpus, dan lisensi:
   ```bash
   curl -fsS https://domain-anda.example/health
   ```
   Pastikan JSON mengembalikan `"status": "healthy"`, `"islamicCorpus": "ready"`, dan `"islamicCorpusAudit": {"licenseAudit": "passed", ...}`.

---

## Opsi B — Bare-Metal Linux + `systemd` + Reverse Proxy

1. Pasang backend dan bangun korpus dari revisi immutable ter-pin:
   ```bash
   python3 -m venv /opt/vitanusa/.venv
   /opt/vitanusa/.venv/bin/pip install -r /opt/vitanusa/backend/requirements.txt
   /opt/vitanusa/.venv/bin/python /opt/vitanusa/scripts/build_islamic_corpus.py \
     --fetch-tanzil --fetch-morphology --fetch-hadith \
     --source-pins /opt/vitanusa/docs/architecture/islamic-source-pins.json \
     --hadith-curation-manifest /opt/vitanusa/docs/architecture/hadith-curation-manifest.json \
     --output-dir /opt/vitanusa/backend/data/islamic \
     --built-by "vps-systemd-build"
   ```
2. Salin `deploy/self-host/vitanusa-backend.service` ke `/etc/systemd/system/`, sesuaikan `VITANUSA_ALLOWED_ORIGINS` dan domain di Caddy/Nginx, lalu aktifkan:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now vitanusa-backend
   ```

---

## Keamanan & Rollback

- Container backend berjalan sebagai non-root (`vitanusa`), `read_only: true`, `no-new-privileges: true`, dan `cap_drop: ALL`, dengan state tulis runtime terisolasi di volume `vitanusa_state` (`/var/lib/vitanusa`).
- Database SQLite korpus hanya dibuka dalam mode read-only (`?mode=ro` + `PRAGMA query_only = ON`) dan wajib lolos audit lisensi + SHA-256 saat startup (`VITANUSA_REQUIRE_ISLAMIC_CORPUS=true`).
- Untuk rollback ke Render / GitHub Pages tanpa menyentuh kode aplikasi: hentikan stack (`docker compose -f deploy/self-host/docker-compose.yml down` atau `systemctl disable --now vitanusa-backend`) dan arahkan kembali DNS domain ke layanan sebelumnya.
