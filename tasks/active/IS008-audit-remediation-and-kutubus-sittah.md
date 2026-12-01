# IS008 — Remediation of 6 Audit Findings & Full Kutubus Sittah (Sunan 6) Provenance

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Priority:** P0
**Class:** `DEPLOY + TOOL + CODE + TEST + DOC`
**Dependency:** `IS001`, `IS002`, `IS003`, `IS004`, `IS004B`, `IS005`, `IS006`, `IS007`
**Claimed at:** 2026-12-01T15:37:00Z
**Claimed files:** `render.yaml`, `docs/architecture/hadith-curation-manifest.json`, `docs/architecture/islamic-core-v1.md`, `scripts/build_islamic_corpus.py`, `backend/app/islamic/corpus.py`, `backend/app/islamic/retriever.py`, `backend/app/llm/guard.py`, `backend/app/main.py`, `quran.html`, `assets/js/modules/quran-explorer.js`, `backend/tests/test_islamic_m2_m3_api.py`, `backend/tests/test_llm_guard.py`, `tests/governance/test_build_islamic_corpus.py`, `tests/quran-explorer.test.mjs`, `tasks/active/IS008-audit-remediation-and-kutubus-sittah.md`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik repository (otorisasi eksplisit pada sesi 2026-12-01T22:28:18+07:00 untuk seluruh 6 temuan audit beserta Al-Qur'an dan seluruh Hadits Kutubus Sittah / Sunan 6: `"silahkan kerjakan sampai selesai.pastikan Al Qur'an Dan seluruh hadist sunan 6"`)
**Date/time:** 2026-12-01T22:28:18+07:00
**Approved files/objective:**
- `render.yaml`
- `docs/architecture/hadith-curation-manifest.json`
- `docs/architecture/islamic-core-v1.md`
- `scripts/build_islamic_corpus.py`
- `backend/app/islamic/corpus.py`
- `backend/app/islamic/retriever.py`
- `backend/app/llm/guard.py`
- `backend/app/main.py`
- `quran.html`
- `assets/js/modules/quran-explorer.js`
- `backend/tests/test_islamic_m2_m3_api.py`
- `backend/tests/test_llm_guard.py`
- `tests/governance/test_build_islamic_corpus.py`
- `tests/quran-explorer.test.mjs`
- `tasks/active/IS008-audit-remediation-and-kutubus-sittah.md`
Objective: Menutup seluruh 6 temuan audit (`render.yaml` + startup validation, anti-auto-shahih/approved tanpa metadata/manifes kurasi, konfigurasi API base Explorer pada hosting statis, validasi pasangan surah+ayat di Dalil Guard, pencarian nomor multi-koleksi pada "Semua", dan kejelasan batasan tafsir) sekaligus memperluas korpus dan retrieval ke seluruh 6 kitab Kutubus Sittah (`bukhari`, `muslim`, `abudawud`, `tirmidhi`, `nasai`, `ibnmajah`).

**DEPLOY rollback path (`render.yaml`):**
Untuk mengembalikan konfigurasi deployment ke perilaku sebelumnya, ubah kembali `buildCommand` di `render.yaml` menjadi `pip install -r requirements.txt` dan hapus env var `VITANUSA_ISLAMIC_CORPUS_DIR` serta `VITANUSA_REQUIRE_ISLAMIC_CORPUS` sehingga backend kembali membolehkan startup tanpa korpus lokal (*fail-closed* `corpus_unavailable` per-request).

---

## Acceptance criteria

- [x] **Temuan #1 (Kritis):** `render.yaml` membangun korpus terverifikasi saat deploy (`VITANUSA_ISLAMIC_CORPUS_DIR=data/islamic`, `VITANUSA_REQUIRE_ISLAMIC_CORPUS=true`), dan `backend/app/main.py` memvalidasi korpus serta manifest pada startup (`lifespan` fail-fast bila `VITANUSA_REQUIRE_ISLAMIC_CORPUS=true`).
- [x] **Temuan #2 (Tinggi) & Kutubus Sittah:** `scripts/build_islamic_corpus.py` + `docs/architecture/hadith-curation-manifest.json` mendukung seluruh 6 kitab Kutubus Sittah (`bukhari`, `muslim`, `abudawud`, `tirmidhi`, `nasai`, `ibnmajah`), mengklasifikasikan derajat per entri secara konservatif, menolak pelabelan `shahih`/`approved` otomatis tanpa bukti metadata atau manifes kurasi, serta mengecualikan hadits `dhaif`/`maudhu`/`unknown`/non-approved dari `hadiths_fts` dan retrieval.
- [x] **Temuan #3 (Tinggi):** `quran.html` dan `assets/js/modules/quran-explorer.js` membaca konfigurasi API backend dari `window`/`meta`/env Vite, tidak menembak origin publik statis secara diam-diam maupun fallback ke `localhost` untuk pengunjung publik, serta menampilkan galat konfigurasi eksplisit bila belum disetel.
- [x] **Temuan #4 (Sedang):** `backend/app/llm/guard.py` memetakan 114 nama surah dan memvalidasi rujukan `surah ayat N` / `ayat N` terhadap pasangan `surah:ayah` eksak di `AllowedDalilBundle` (memblokir `"Al-Mulk ayat 168"` meski `2:168` diizinkan).
- [x] **Temuan #5 (Sedang):** Backend menyediakan `GET /islamic/hadith/number/{hadith_number}` multi-koleksi dan `quran-explorer.js` memanggilnya saat mode `"Semua (Kutubus Sittah)"` dipakai untuk mencari nomor hadits.
- [x] **Temuan #6 (Rendah):** `docs/architecture/islamic-core-v1.md` dan `quran.html` mendokumentasikan secara jujur bahwa skema/accessor Tafsir tersedia tetapi konten tafsir terkurasi belum dipasok pada rilis ini.
- [x] Seluruh test lama dan baru lulus terhadap korpus nyata Al-Qur'an + Kutubus Sittah, lolos review independen terpisah (`PASS`), dan tercatat dalam commit `IS008` pada `main`.

---

## Validasi & Outcome log

- **Pembangunan korpus penuh Al-Qur'an + Morfologi + Kutubus Sittah (6 kitab):**
  `python3 scripts/build_islamic_corpus.py --fetch-tanzil --fetch-morphology --fetch-hadith --hadith-curation-manifest docs/architecture/hadith-curation-manifest.json --output-dir backend/data/islamic --verified-by "owner-authorized-full-quran-kutubus-sittah"`:
  `surahs=114 verses=6236 words=77429 hadiths=24854 hadiths_total=29233 sqlite_sha256=c66e9e72fa7b3af6096b8d01291a27fecd8354c7955616946968ac7832c0ccd9` (4.379 hadits `dhaif`/`maudhu`/`unknown` otomatis dikeluarkan dari `hadiths_fts` & retrieval; rincian approved: `bukhari=6857`, `muslim=4890`, `abudawud=2190 shahih + 896 hasan`, `tirmidhi=547 shahih + 1908 hasan`, `nasai=3279 shahih + 1431 hasan`, `ibnmajah=2041 shahih + 815 hasan`).
- **Governance & builder tests:** `python3 -m unittest tests/governance/test_build_islamic_corpus.py -v` -> `Ran 7 tests in 2.675s OK`.
- **Backend full unittest suite:** `/root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py' -v` -> `Ran 374 tests in 25.270s OK`.
- **Backend compileall & smoke checks:** `compileall -q app tests`, `ci_smoke_test.py` (9 cases PASS), `policy_http_smoke_test.py` (3 cases PASS).
- **Frontend JS & DOM checks:** `node --test tests/quran-explorer.test.mjs` (`3/3` pass), `node --check assets/js/modules/quran-explorer.js`, `node --check vite.config.js`, `npm run test:admin-knowledge-scroll` (`6/6` pass). (Catatan lingkungan: `vite` / `node_modules` tidak terpasang di host ini sehingga `vite build` belum dijalankan di host ini.)
- **Live HTTP & adversarial checks pada korpus nyata Kutubus Sittah:** `/health` (`islamicCorpus='ready'`), `/islamic/sources` (`9` sumber), `/islamic/hadith/number/1` (`5` kitab sekaligus), `/islamic/hadith/{col}/{num}` terverifikasi untuk seluruh 6 kitab Kutubus Sittah, `/ask` `"Tunjukkan HR. Abu Dawud 2659"` (`verified_match`), serta `validate_llm_response` memblokir `"Al-Mulk ayat 168"` dan meloloskan `"Al-Baqarah ayat 168"` pada bundle `2:168`.
- **Governance & Unicode checks:** `check_agent_governance.py`, `check_suspicious_unicode.py`, untracked Unicode check (`7` file), dan `git diff --check` bersih.
- **Auditor & Reviewer Independen (`dc7644a2`, `research`):** **`PASS`** (zero `HIGH`/`MEDIUM`; 2 catatan `LOW` non-blocking: `vite build` terblokir di host tanpa `node_modules`, serta opsional cross-check nama surah ketika nomor `(S):A` eksplisit ditulis pada `_QURAN_REF_WITH_NUMBERS`). Status `DONE` dan di-commit pada branch lokal `main`.
