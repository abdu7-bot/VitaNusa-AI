# T008 — Backend Security Hardening (Write-failure Visibility, HSTS, CORS)

**Priority:** P2
**Class:** `CODE + TEST + DOC`
**State:** DONE
**Dependency:** VN-BACKEND-003
**Owner:** Kilo
**Claimed at:** 2026-12-02T07:53:10Z
**Claimed files:** `tasks/active/T008-backend-security-hardening.md`, `backend/app/feedback.py`, `backend/app/audit_log.py`, `backend/app/security_middleware.py`, `backend/app/main.py`, `backend/tests/test_security_middleware.py`, `tasks/TODO.md`, `tasks/audit/T008.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T07:53:10Z
**Approval basis:** Instruksi pemilik repo pada sesi ini: "kerjakan apa yang bisa di kerjakan dan selesaikan" (2026-12-02T07:53:10Z), menyetujui remediasi keamanan backend dari VN-BACKEND-003 yang tidak memerlukan keputusan arsitektur baru.
**Approved files/objective:**
- `backend/app/feedback.py`, `backend/app/audit_log.py` — P3-F: ganti `except OSError: pass` menjadi `logging.warning(...)` (tanpa data sensitif) agar kegagalan tulis terdeteksi.
- `backend/app/security_middleware.py` — P3-D: tambah header `Strict-Transport-Security` hanya saat `APP_ENV=production`.
- `backend/app/main.py` — P2-D: hilangkan `allow_origin_regex` localhost saat `APP_ENV=production`.
Objective: Menutup temuan P2-D/P3-D/P3-F VN-BACKEND-003 tanpa perubahan arsitektur/dependency.

---

## Objective

Meningkatkan deteksi kegagalan penulisan (P3-F), menambah HSTS di produksi (P3-D), dan memperketat CORS di produksi (P2-D).

## Scope

1. `tasks/active/T008-backend-security-hardening.md` — catatan task, approval, validasi.
2. `backend/app/feedback.py` — log `OSError` (bukan silent).
3. `backend/app/audit_log.py` — log `OSError` (bukan silent).
4. `backend/app/security_middleware.py` — HSTS header saat produksi.
5. `backend/app/main.py` — CORS tanpa regex localhost saat produksi.
6. `tasks/TODO.md` — daftarkan T008.
7. `tasks/audit/T008.jsonl` — log audit berantai hash.

## Acceptance criteria

- [x] `feedback._append` dan `audit_log._append` mencatat `logging.warning` saat `OSError` (tanpa membocorkan isi).
- [x] `SecurityMiddleware` menambah `Strict-Transport-Security` hanya bila `APP_ENV=production`.
- [x] CORS tidak lagi mengizinkan `localhost`/`127.0.0.1` regex saat `APP_ENV=production`.
- [x] `py_compile` OK; `tests.test_security_middleware` tetap hijau; tidak ada perubahan dependency/Firebase/Rules.
- [x] Review terpisah lulus (`PASS`) sebelum commit tunggal T008.

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `backend/app/feedback.py`: `import logging` + `_LOGGER`; `_append` kini `_LOGGER.warning("feedback queue append failed", exc_info=True)` (P3-F).
- `backend/app/audit_log.py`: `import logging` + `_LOGGER`; `_append` kini log warning (P3-F).
- `backend/app/security_middleware.py`: tambah `Strict-Transport-Security: max-age=31536000; includeSubDomains` hanya saat `APP_ENV=production` (P3-D).
- `backend/app/main.py`: `_LOCALHOST_CORS_REGEX` hanya diisi saat `APP_ENV != "production"` (P2-D).
- `backend/tests/test_security_middleware.py`: 2 test HSTS baru.

**Hasil validasi (jujur):**
- `python -m py_compile app/feedback.py app/audit_log.py app/security_middleware.py app/main.py tests/test_security_middleware.py` → OK.
- `python -m unittest tests.test_security_middleware` → `5/5 OK`.
- `tests.test_backend_security` → tidak dijalankan lokal (pre-existing pydantic v1; CI py3.12).
- Catatan: `backend/app/security_middleware.py` telah ditulis ulang oleh worker lain (versi `BaseHTTPMiddleware`) sejak audit VN-BACKEND-003; edit P3-D diadaptasi ke struktur terkini.

## Review checklist

- [x] Independent review oleh non-implementer (`independent-reviewer-dca39650`) → `PASS` (0 findings).
- [x] Audit log `tasks/audit/T008.jsonl` berantai hash `vitanusa.audit.v1` terverifikasi (4 entri).
- [x] Catatan: `check_task_state_consistency` global merah karena `tasks/active/VN-RECOVERY-003-frontend-boot-fix.md` (worker lain) — di luar lingkup T008.