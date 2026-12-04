# T086 — Guarded curated health-domain search & live Admin observability panel

**Priority:** P8
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T085
**Owner:** Antigravity
**Claimed at:** 2026-12-04T13:15:00Z
**Claimed files:** `backend/app/search/curated_domains.py`, `backend/app/schemas.py`, `backend/app/main.py`, `backend/tests/test_curated_web_search.py`, `admin/admin-observability.js`, `admin/index.html`, `tests/admin-observability.test.mjs`, `tasks/active/T086-admin-observability-and-curated-search.md`, `tasks/audit/T086.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T05:58:52Z
**Approval basis:** Persetujuan eksplisit pemilik repository (`"kumpulkan seluruh teknologi yang ada di dunia ini dan integrasi kan ke vitanusa Ai"` -> `"semuanya"`) untuk melaksanakan `T083`–`T086` dengan arsitektur 100% lokal (allowlist domain otoritatif + panel observabilitas `/health/dashboard` di Admin UI).
**Approved files/objective:** Membuat `backend/app/search/curated_domains.py` (`extract_domain`, `is_curated_domain`, `filter_curated_results`), menambahkan `curatedOnly: bool = False` pada `SearchPreviewRequest` di `backend/app/schemas.py` serta menerapkannya pada `POST /search/preview` di `backend/app/main.py` (`backend/tests/test_curated_web_search.py`), membuat `admin/admin-observability.js` bebas `innerHTML` dan menghubungkannya pada `admin/index.html` (`tests/admin-observability.test.mjs`).

---

## Objective

Memperkuat keamanan hasil pencarian web dengan filter domain otoritatif serta menghadirkan panel observabilitas live di Admin Dashboard:

1. `backend/app/search/curated_domains.py`: daftar domain otoritatif kesehatan/Islam (`who.int`, `cdc.gov`, `nih.gov`, `pubmed.ncbi.nlm.nih.gov`, `kemkes.go.id`, `bpom.go.id`, `halal.go.id`, `kemenag.go.id`, `quran.kemenag.go.id`, `nhs.uk`, `nice.org.uk`, `mayoclinic.org`) beserta `extract_domain`, `is_curated_domain`, `filter_curated_results`, dan `filter_router_response_curated`.
2. `backend/app/schemas.py` & `backend/app/main.py`: menambahkan `curatedOnly: bool = False` ke `SearchPreviewRequest` dan menyaring `results` per provider maupun top-level di `/search/preview` saat `curatedOnly=True`.
3. `backend/tests/test_curated_web_search.py`: memverifikasi pencocokan subdomain (`iris.who.int`, `ncbi.nlm.nih.gov`), penolakan spoofing (`who.int.evil.com`), serta perilaku endpoint `/search/preview` ketika `curatedOnly=True` vs `False`.
4. `admin/admin-observability.js` & `admin/index.html`: membuat modul UI ringan yang mengambil `GET /health/dashboard` dan menampilkannya lewat DOM `textContent` API murni (nol `innerHTML`) beserta tombol Muat Ulang dan unit test `tests/admin-observability.test.mjs`.

## Acceptance criteria

- [x] `is_curated_domain` akurat untuk subdomain resmi dan menolak domain tiruan/spoofing.
- [x] `POST /search/preview` dengan `curatedOnly: true` hanya mengembalikan hasil dari domain terkurasi tanpa merusak kontrak default `curatedOnly: false`.
- [x] `admin/admin-observability.js` aman dari XSS (nol `innerHTML`), mendukung state offline/error secara rapi, dan terpasang pada `admin/index.html`.
- [x] Seluruh unit test baru & regresi (`test_curated_web_search.py`, `admin-observability.test.mjs`, `admin-knowledge-scroll.test.mjs`, `npm run check`, `npm run test:anti-patterns`) lulus.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_curated_web_search.py -v`: **3/3 OK** (0.191s).
- `cd /root/VitaNusa-AI && node --test tests/admin-observability.test.mjs tests/admin-knowledge-scroll.test.mjs`: **8/8 PASS**.
- `cd /root/VitaNusa-AI && npm run check`: **PASS** (`vite build` + `admin-knowledge-scroll.test.mjs` 6/6) & `npm run test:anti-patterns`: **14/14 PASS**.
- `git diff --check -- backend/app/search/curated_domains.py backend/app/schemas.py backend/app/main.py backend/tests/test_curated_web_search.py admin/admin-observability.js admin/index.html tests/admin-observability.test.mjs`: bersih (exit 0).

## Review checklist

- [x] Scope — hanya menyentuh file pada `Claimed files` dengan human approval tercatat sebelum edit.
- [x] Correctness — curated search filter, subdomain safety check, dan Admin observability rendering akurat.
- [x] Regression — suite lama dan baru tetap hijau.
- [x] Architecture consistency — stdlib + native DOM, tanpa dependensi eksternal baru dan tanpa `innerHTML`.
- [x] Documentation consistency — `T086` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
