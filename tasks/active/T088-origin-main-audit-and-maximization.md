# T088 — Audit origin/main and maximize observability & telemetry

**Priority:** P8
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T087
**Owner:** Antigravity
**Claimed at:** 2026-12-04T14:16:30Z
**Claimed files:** `backend/app/observability.py`, `admin/admin-observability.js`, `backend/tests/test_observability_dashboard.py`, `tests/admin-observability.test.mjs`, `tasks/active/T088-origin-main-audit-and-maximization.md`, `tasks/audit/T088.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T13:34:38+07:00
**Approval basis:** Perintah eksplisit pemilik repository (`"silahkan riview ulang.lalu temukan bugnya.setelahbitu langsung merge ke origin main.lalu review ulang seluruh kode yang ada di origin main.lalu maksimalkan."`) untuk mengaudit ulang `origin/main` dan memaksimalkan observabilitas serta kesiapan sistem tanpa merusak kontrak lama.
**Approved files/objective:** Memperluas metrik `/ask/stream` & telemetri subsistem (`sseStreaming`, `curatedWebSearch`, `localEmbeddingsConfigured`, serta ringkasan `runtime.localLlmMode` / `localLlmModel` / `webSearchMode`) pada `backend/app/observability.py` (`backend/tests/test_observability_dashboard.py`) beserta label & tampilan model aktif berbasis DOM `textContent` aman di `admin/admin-observability.js` (`tests/admin-observability.test.mjs`).

---

## Objective

Mengaudit hasil penggabungan di `origin/main` dan memaksimalkan visibilitas kesehatan subsistem AI lokal:

1. `backend/app/observability.py`: menghitung `/ask` maupun `/ask/stream` sebagai `askRequests`, menambahkan flag `sseStreaming`, `curatedWebSearch`, dan `localEmbeddingsConfigured` pada `capabilities`, serta menambahkan blok `runtime` (`localLlmMode`, `localLlmModel`, `embeddingModel`, `webSearchMode`) di `build_health_dashboard(...)` dengan menjaga seluruh field lama (`status`, `service`, `islamicCorpus`, `knowledgeIndexChunks`, `metrics`) 100% kompatibel.
2. `admin/admin-observability.js`: menambahkan label `sseStreaming` (`Streaming SSE (/ask/stream)`) dan `curatedWebSearch` (`Pencarian Web Terkurasi`) di `CAPABILITY_LABELS`, serta menampilkan model LLM lokal aktif (`runtime.localLlmModel` + `localLlmMode`) pada kartu status secara aman memakai `textContent`.
3. `backend/tests/test_observability_dashboard.py` & `tests/admin-observability.test.mjs`: memverifikasi metrik `/ask/stream`, kapabilitas baru, dan rendering `runtime.localLlmModel`.

## Acceptance criteria

- [x] `POST /ask/stream` menambah `askRequests` pada `/health/dashboard`.
- [x] `GET /health/dashboard` menyertakan `sseStreaming`, `curatedWebSearch`, `localEmbeddingsConfigured`, dan blok `runtime`.
- [x] `admin/admin-observability.js` merender `runtime` & seluruh 6 kapabilitas dengan aman (nol `innerHTML`).
- [x] `test_observability_dashboard.py`, `admin-observability.test.mjs`, `npm run check`, dan `npm run test:anti-patterns` lulus 100%, lalu di-push ke `origin/main`.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_observability_dashboard.py -v`: **1/1 OK** (2.685s).
- `cd /root/VitaNusa-AI && node --test tests/admin-observability.test.mjs tests/admin-knowledge-scroll.test.mjs`: **8/8 PASS**.
- `cd /root/VitaNusa-AI && npm run check`: **PASS** (`vite build` + `admin-knowledge-scroll.test.mjs` 6/6) & `npm run test:anti-patterns`: **14/14 PASS**.
- `git diff --check -- backend/app/observability.py admin/admin-observability.js backend/tests/test_observability_dashboard.py tests/admin-observability.test.mjs`: bersih (exit 0).

## Review checklist

- [x] Scope — hanya mengubah file di `Claimed files` dengan approval manusia tercatat.
- [x] Correctness — telemetri `/health/dashboard` & Admin UI akurat dan aman.
- [x] Regression — seluruh kontrak lama `GET /health` dan `GET /health/dashboard` tetap hijau.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
