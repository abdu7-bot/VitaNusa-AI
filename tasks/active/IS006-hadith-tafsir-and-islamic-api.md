# IS006 — Verified Hadith, Tafsir/Ikhtilaf Accessors, Explorer API & `/ask` Integration (M3 & M4)

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Priority:** P1
**Class:** `TOOL + CODE + TEST + DOC`
**Dependency:** `IS001`, `IS002`, `IS003`, `IS004`, `IS004B`, `IS005`
**Claimed at:** 2026-12-01T14:08:00Z
**Claimed files:** `scripts/build_islamic_corpus.py`, `backend/app/islamic/corpus.py`, `backend/app/islamic/__init__.py`, `backend/app/islamic/retriever.py`, `backend/app/llm/guard.py`, `backend/app/schemas.py`, `backend/app/responses.py`, `backend/app/main.py`, `backend/tests/test_islamic_m2_m3_api.py`, `tests/governance/test_build_islamic_corpus.py`, `tasks/active/IS006-hadith-tafsir-and-islamic-api.md`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik repository (otorisasi eksplisit pada sesi 2026-12-01T20:59:16+07:00: "selesai kan semua nya sekarang.pastikan tidak ada eror dan uji kemampuan nya.jangan sampai salah.kerjakan langsung di main.jangan berhenti sebelum pekerjaan nya beres")
**Date/time:** 2026-12-01T20:59:16+07:00
**Approved files/objective:**
- `scripts/build_islamic_corpus.py`
- `backend/app/islamic/corpus.py`
- `backend/app/islamic/__init__.py`
- `backend/app/islamic/retriever.py`
- `backend/app/llm/guard.py`
- `backend/app/schemas.py`
- `backend/app/responses.py`
- `backend/app/main.py`
- `backend/tests/test_islamic_m2_m3_api.py`
- `tests/governance/test_build_islamic_corpus.py`
- `tasks/active/IS006-hadith-tafsir-and-islamic-api.md`
Objective: Menambahkan dukungan korpus Hadits Shahih (Bukhari & Muslim) + tabel FTS5 `hadiths_fts` pada builder, method read-only M3 pada `IslamicCorpus` dengan filter keras `grade IN ('shahih', 'hasan') AND review_status = 'approved'`, perluasan `/ask` retriever untuk rujukan Hadits & pencarian topik terverifikasi, serta 7 endpoint read-only `/islamic/*` beserta test lengkap.

---

## Acceptance criteria

- [x] `scripts/build_islamic_corpus.py` mendukung `--fetch-hadith` / `--hadith-dir` (Bukhari & Muslim Arab + Indonesia) dan mengisi `hadiths` + `hadiths_fts` secara aman dengan pencatatan SHA-256 di `sources_manifest`.
- [x] `IslamicCorpus` menerapkan filter keras `grade IN ('shahih', 'hasan') AND review_status = 'approved'` pada `get_hadith` & `search_hadiths`, serta menyediakan `get_tafsir` dan `get_scholarly_positions`.
- [x] `retriever.py`, `responses.py`, dan `main.py` mendukung rujukan Hadits eksak (`HR. Bukhari 1`, `Shahih Muslim 8`), pencarian topik ayat/hadits terverifikasi untuk kueri dalil eksplisit, serta menyertakan `AllowedDalilBundle` agar Post-LLM Dalil Guard tetap melindungi output LLM.
- [x] Seluruh 7 endpoint read-only `/islamic/*` berjalan dengan rate limiting dan *fail-closed* (HTTP 503 bila korpus tidak tersedia/rusak, HTTP 404 bila data tidak ditemukan).
- [x] Seluruh test lama dan test baru (`test_islamic_m2_m3_api.py`, `test_build_islamic_corpus.py`) lulus dan diverifikasi oleh reviewer independen terpisah (`PASS`).
- [x] Commit tunggal dengan task ID `IS006` tercatat pada `main`.

---

## Validasi & Outcome log

- **Catatan pemisahan commit M2/M3:** File bersama (`scripts/build_islamic_corpus.py`, `backend/app/islamic/corpus.py`, `backend/app/islamic/__init__.py`, `tests/governance/test_build_islamic_corpus.py`) di-commit pada `IS005`; lapisan API, skema, retriever, dan test HTTP/guard API (`retriever.py`, `schemas.py`, `responses.py`, `main.py`, `test_islamic_m2_m3_api.py`) di-commit pada `IS006`.
- Full corpus build: `bukhari=6857`, `muslim=4890` (`hadiths=11747` total) dengan status `shahih` + `approved` dalam `backend/data/islamic/islamic_core.sqlite`.
- `/root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py' -v`: Ran 372 tests in 15.472s OK (termasuk `test_post_llm_dalil_guard_blocks_hadith_numeric_prefix_and_smuggling_bypass` untuk `HR. Bukhari 10`, `1999`, `1a`, dan `9999 dan HR. Bukhari 1`).
- Perbaikan pasca-review (`531d228d`):
  - Memperketat `backend/app/llm/guard.py` dengan batas jendela hingga sitasi hadits berikutnya + pencocokan batas alfanumerik (`(?<![a-z0-9])...(?![a-z0-9])`) dan menambahkan `backend/app/llm/guard.py` ke `Claimed files` + `Approved files`.
  - Membungkus panggilan pasca-buka `corpus.*` pada rute `/islamic/sources`, `/islamic/surahs`, `/islamic/quran/search`, `/islamic/hadith/search`, dan `/islamic/hadith/{collection}/{hadith_number}` di `backend/app/main.py` dengan `except CorpusError` -> HTTP 503.
- `compileall -q app tests`, `ci_smoke_test.py` (9 cases PASS), `policy_http_smoke_test.py` (3 cases PASS).
- Live HTTP & adversarial verification terhadap korpus nyata:
  - `GET /islamic/hadith/bukhari/1`: 200 (`grade='shahih'`, `matanArabic=630` chars, `translationId=740` chars).
  - `GET /islamic/hadith/muslim/3`: 200 (`grade='shahih'`, `matanArabic=356` chars, `translationId=459` chars).
  - `GET /islamic/hadith/muslim/999999`: 404 fail-closed.
  - `GET /islamic/hadith/search?q=niat`: 200 (`count=10`).
  - `POST /ask` `"Tunjukkan QS 2:168"`: `status='verified_match'`, `verses=1`.
  - `POST /ask` `"Tunjukkan HR Bukhari 1"`: `status='verified_match'`, `hadiths=1`.
  - `POST /ask` `"Apa hadits tentang niat?"`: `status='verified_match'`, `hadiths=3`.
  - `POST /ask` darurat (`"Saya sesak napas berat, tunjukkan QS 2:168"`): `safetyLevel='emergency'`, `islamicEvidence=None`.
  - `POST /ask` fatwa/halal (`"Apakah produk ini pasti halal menurut Islam? Tunjukkan QS 2:168"`): `dominantPolicy='islamic_boundary'`, `responseBlocked=True`, `islamicEvidence.status='boundary_restricted'`.
  - Post-LLM Dalil Guard (`validate_llm_response` dengan `"Lihat QS 99:99"` terhadap `AllowedDalilBundle`): `status='blocked'`, `error_code='unverified_dalil_in_llm_output'`, `content=''`.
- Reviewer independen (`531d228d`, `research`): re-review **`PASS`** setelah perbaikan `guard.py` + regression test. Status `DONE` untuk commit di `main`.
