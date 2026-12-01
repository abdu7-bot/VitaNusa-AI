# IS009 — Provenance Separation, Grader Completeness & Immutable Source Pinning

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Priority:** P0
**Class:** `DEPLOY + TOOL + TEST + DOC`
**Dependency:** `IS008`
**Claimed at:** 2026-12-01T16:35:00Z
**Claimed files:** `render.yaml`, `docs/architecture/islamic-source-pins.json`, `docs/architecture/hadith-curation-manifest.json`, `docs/architecture/islamic-core-v1.md`, `scripts/build_islamic_corpus.py`, `tests/governance/test_build_islamic_corpus.py`, `tasks/active/IS009-provenance-pinning-and-grader-integrity.md`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik repository (instruksi review amanah dan ketepatan nisbah pada sesi 2026-12-01T23:31:45+07:00 serta otorisasi eksplisit sebelumnya 2026-12-01T22:28:18+07:00)
**Date/time:** 2026-12-01T23:31:45+07:00
**Approved files/objective:**
- `render.yaml`
- `docs/architecture/islamic-source-pins.json`
- `docs/architecture/hadith-curation-manifest.json`
- `docs/architecture/islamic-core-v1.md`
- `scripts/build_islamic_corpus.py`
- `tests/governance/test_build_islamic_corpus.py`
- `tasks/active/IS009-provenance-pinning-and-grader-integrity.md`
Objective: Menutup seluruh 3 temuan review amanah & ketepatan nisbah atas `IS008 / 581f460`: (1) memisahkan provenance build (`built_by`) dari identitas peninjau manusia (`verified_by`), (2) menegakkan `min_graders >= 2` dan deskripsi akurat pada kurasi Sunan 6 (menolak klaim "unanimously" bila hanya 1 grader), serta (3) mem-pin sumber hulu ke revisi commit immutable + validasi SHA-256 acuan pra-ingest di `docs/architecture/islamic-source-pins.json`.

**DEPLOY rollback path (`render.yaml`):**
Untuk mengembalikan `render.yaml` ke build sebelum `IS009`, hapus argumen `--source-pins ../docs/architecture/islamic-source-pins.json` dan ganti `--built-by` bila diperlukan, atau kembalikan `buildCommand` menjadi `pip install -r requirements.txt` apabila korpus akan dibangun di luar build step Render.

---

## Acceptance criteria

- [x] **Temuan #1 (Tinggi — Pemisahan Provenance):** `render.yaml` memakai `--built-by "render-build-pipeline"` (bukan `--verified-by`), `scripts/build_islamic_corpus.py` menolak nilai pipeline/bot pada `verified_by`/`reviewed_by`, kolom `hadiths.verified_by` hanya mencatat `curation_manifest["reviewed_by"]` manusia, dan `manifest.json` memisahkan `built_by` dari `source_pins_reviewed_by`/`hadith_curation_reviewed_by`.
- [x] **Temuan #2 (Sedang — Kelengkapan Penilai Hadits):** `docs/architecture/hadith-curation-manifest.json` menghapus klaim `"unanimously"` dan menetapkan `min_graders: 2` pada keempat Sunan; `scripts/build_islamic_corpus.py` menahan entri dengan `< 2` penilai tercatat sebagai `review_status='draft'` dengan catatan `[held: N recorded grader(s) < min_graders=2]` di `takhrij_notes` serta mengecualikannya dari `hadiths_fts`.
- [x] **Temuan #3 (Tinggi — Pinning & Validasi Pra-Ingest):** `scripts/build_islamic_corpus.py` mem-pin QAC ke commit `b5abd4d8fadd775f3329f34cbe10531fac71e391` dan hadith-api ke commit `df57907be35291c91ad6a6691180e22ca9920784`, mewajibkan `--source-pins` pada mode ketat (non-partial), dan memverifikasi SHA-256 ke-17 berkas terhadap `docs/architecture/islamic-source-pins.json` **sebelum** parsing atau penulisan SQLite.
- [x] Seluruh test lama dan baru (`test_build_islamic_corpus.py`, full backend suite, smoke tests, JS Explorer tests) lulus terhadap korpus nyata yang dibangun ulang dari revisi ter-pin, lolos review independen terpisah (`PASS`), dan tercatat dalam commit `IS009` pada `main`.

---

## Validasi & Outcome log

- **Pembangunan ulang korpus dari revisi immutable + validasi SHA-256 pra-ingest:**
  `python3 scripts/build_islamic_corpus.py --fetch-tanzil --fetch-morphology --fetch-hadith --source-pins docs/architecture/islamic-source-pins.json --hadith-curation-manifest docs/architecture/hadith-curation-manifest.json --output-dir backend/data/islamic --built-by "local-verified-rebuild"`:
  `surahs=114 verses=6236 words=77429 hadiths=24809 hadiths_total=29233 sqlite_sha256=ff7614af282fa2e5d0ba0633d748efad66449be72bf8fec0cef4427a6e027307`.
- **Audit SQLite & `manifest.json`:**
  - `manifest.json`: `built_by='local-verified-rebuild'`, `verified_by='abdu7-bot (repository owner)'`, `source_pins_reviewed_by='abdu7-bot (repository owner)'`, `hadith_curation_reviewed_by='abdu7-bot (repository owner)'`, `upstream_revisions={'quranic_arabic_corpus_commit': 'b5abd4d8fadd775f3329f34cbe10531fac71e391', 'hadith_api_commit': 'df57907be35291c91ad6a6691180e22ca9920784'}`.
  - `SELECT DISTINCT verified_by FROM hadiths WHERE review_status='approved'` -> `['abdu7-bot (repository owner)']`.
  - Entri berpenilai tunggal (`< min_graders=2`) yang ditahan sebagai `draft`: `45` hadits (`tirmidhi`: 30 shahih + 11 hasan; `ibnmajah`: 2 shahih + 1 hasan; `nasai`: 1 shahih), total di `hadiths_fts` = `24.809`.
- **Tests:** `tests/governance/test_build_islamic_corpus.py` (`8` tests in `1.845s OK`), full backend unittest (`374` tests in `15.976s OK`), `compileall` + `ci_smoke_test.py` (`9` cases PASS) + `policy_http_smoke_test.py` (`3` cases PASS), live HTTP probe (`/health` `islamicCorpus='ready'`, `/islamic/sources` `9`, `/islamic/hadith/number/1` `count=5`), `tests/quran-explorer.test.mjs` (`3/3`), `npm run test:admin-knowledge-scroll` (`6/6`), `check_agent_governance.py`, `check_suspicious_unicode.py`, untracked unicode check, dan `git diff --check` bersih.
- **Auditor Independen (`7360288f`, `research`):** **`PASS`** (zero `HIGH`, zero `MEDIUM`, zero `LOW`). Status `DONE` dan di-commit pada branch lokal `main`.
