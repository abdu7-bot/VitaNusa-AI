# OP001 — Self-Hosting VPS Portability Kit (Docker, Caddy TLS Reverse Proxy, systemd)

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Priority:** P1
**Class:** `DEPLOY + TEST + DOC`
**Dependency:** `IS010`, `IS011`, `T005`
**Claimed at:** 2026-12-01T18:04:00Z
**Claimed files:** `tasks/active/OP001-self-hosting-vps-portability.md`, `deploy/self-host/Dockerfile.backend`, `deploy/self-host/Caddyfile`, `deploy/self-host/docker-compose.yml`, `deploy/self-host/vitanusa-backend.service`, `deploy/self-host/README.md`, `tests/governance/test_self_host_config.py`, `tasks/audit/OP001.jsonl`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T00:53:05+07:00
**Approved files/objective:**
- `tasks/active/OP001-self-hosting-vps-portability.md`
- `deploy/self-host/Dockerfile.backend`
- `deploy/self-host/Caddyfile`
- `deploy/self-host/docker-compose.yml`
- `deploy/self-host/vitanusa-backend.service`
- `deploy/self-host/README.md`
- `tests/governance/test_self_host_config.py`
- `tasks/audit/OP001.jsonl`
Objective: Menyediakan artefak portabilitas self-hosting penuh (`Dockerfile.backend`, `Caddyfile`, `docker-compose.yml`, unit `systemd` ter-hardening, serta panduan migrasi & rollback) agar VitaNusa AI tidak bergantung pada Render free tier maupun GitHub Pages.

**DEPLOY rollback path (`deploy/self-host/`):**
Artefak `deploy/self-host/` tidak mengubah alur deploy Render atau GitHub Pages yang sudah ada. Untuk membatalkan atau berhenti memakai self-hosting VPS: jalankan `docker compose -f deploy/self-host/docker-compose.yml down` (atau `systemctl disable --now vitanusa-backend`) dan arahkan DNS kembali ke Render / GitHub Pages tanpa menyentuh kode aplikasi.

---

## Acceptance criteria

- [x] `deploy/self-host/Dockerfile.backend` membangun korpus Al-Qur'an + Kutubus Sittah dari revisi immutable ter-pin (`--source-pins` + `--hadith-curation-manifest`), berjalan sebagai user non-root `vitanusa`, menetapkan `VITANUSA_REQUIRE_ISLAMIC_CORPUS=true`, dan menyediakan `HEALTHCHECK` `/health`.
- [x] `deploy/self-host/Caddyfile` dan `docker-compose.yml` menyajikan frontend statis + reverse proxy HTTPS otomatis ke backend (`/ask`, `/health`, `/navigator/*`, `/islamic/*`, `/feedback/*`) dengan header keamanan dan `no-new-privileges: true`.
- [x] `deploy/self-host/vitanusa-backend.service` menyediakan unit `systemd` ter-hardening bagi deployment non-Docker di VPS Linux.
- [x] `deploy/self-host/README.md` mendokumentasikan langkah setup VPS, migrasi env/CORS, backup/verifikasi korpus, serta rollback.
- [x] `tests/governance/test_self_host_config.py` memvalidasi seluruh file self-hosting tanpa secret hardcoded, tercatat di `tasks/audit/OP001.jsonl`, lolos review independen (`PASS`), dan di-commit di `main`.

---

## Validasi & Outcome log

- `python3 -m unittest tests/governance/test_self_host_config.py tests/governance/test_task_audit_and_enforcement.py -v`: `Ran 7 tests in 1.084s` — `OK` setelah perbaikan 3 temuan MEDIUM + 1 LOW (`Caddyfile` `/feedback`, `/var/lib/vitanusa` writable state, `README.md` URL HTTPS + `VITANUSA_TRUSTED_PROXY_IPS`).
- `python3 -m unittest discover -s tests/governance -p 'test_*.py' -v`: `Ran 135 tests` — `OK`.
- Independent re-audit (`43da4009-62a8-4692-82ff-05fb600da93b`): `PASS` (`0 findings`), tercatat di `tasks/audit/OP001.jsonl`.
