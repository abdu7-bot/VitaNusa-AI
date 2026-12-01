# IS010 — Human Reviewer Validation & Strict Integer `min_graders >= 2` Enforcement

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Priority:** P0
**Class:** `TOOL + TEST + DOC`
**Dependency:** `IS009`
**Claimed at:** 2026-12-01T17:22:00Z
**Claimed files:** `scripts/build_islamic_corpus.py`, `docs/architecture/islamic-source-pins.json`, `docs/architecture/hadith-curation-manifest.json`, `tests/governance/test_build_islamic_corpus.py`, `tasks/active/IS010-reviewer-identity-and-min-graders-enforcement.md`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T00:21:36+07:00
**Approved files/objective:**
- `scripts/build_islamic_corpus.py`
- `docs/architecture/islamic-source-pins.json`
- `docs/architecture/hadith-curation-manifest.json`
- `tests/governance/test_build_islamic_corpus.py`
- `tasks/active/IS010-reviewer-identity-and-min-graders-enforcement.md`
Objective: Memperbarui `reviewed_by` di kedua manifest dengan identitas pemilik manusia non-bot (`"Pemilik Repository VitaNusa (Human Owner)"`), memperketat validator agar menolak token bot/otomatis (`bot`, `ci`, `auto`, `ai`, `pipeline`, dll.), serta mewajibkan `min_graders` berupa bilangan bulat `>= 2` pada `per_entry_grades_conservative` tanpa koersi/fallback ke `1` disertai test regresi dan review independen ulang.

---

## Acceptance criteria

- [x] Kedua manifest (`docs/architecture/islamic-source-pins.json` dan `docs/architecture/hadith-curation-manifest.json`) mencatat `reviewed_by: "Pemilik Repository VitaNusa (Human Owner)"` yang bebas dari token bot/otomatis.
- [x] `_validate_human_reviewer` di `scripts/build_islamic_corpus.py` menolak identitas otomatis/bot (`abdu7-bot`, `github-actions[bot]`, `render-build-pipeline`, `ci-bot`, `ai-reviewer`, `automated`, dll.).
- [x] `_validate_min_graders` menegakkan `min_graders` sebagai bilangan bulat `>= 2` (menolak `1`, `0`, `-1`, `bool`, string, dan konfigurasi yang hilang tanpa mengubah nilai kecil menjadi `1` secara diam-diam), baik saat memuat manifest maupun di `_classify_hadith_entry`.
- [x] Test regresi di `tests/governance/test_build_islamic_corpus.py` membuktikan identitas bot ditolak dan `min_graders: 1` / invalid / hilang gagal (*fail-closed*) dengan nol entri `approved`, sementara `min_graders: 2` tetap berfungsi.
- [x] Seluruh test dan rebuild korpus nyata lulus, lolos review independen ulang (`PASS`), dan tercatat pada commit `IS010` di `main`.

---

## Validasi & Outcome log

- **Pembangunan ulang korpus nyata dengan identitas peninjau manusia:**
  `python3 scripts/build_islamic_corpus.py --fetch-tanzil --fetch-morphology --fetch-hadith --source-pins docs/architecture/islamic-source-pins.json --hadith-curation-manifest docs/architecture/hadith-curation-manifest.json --output-dir backend/data/islamic --built-by "local-verified-rebuild"`:
  `surahs=114 verses=6236 words=77429 hadiths=24809 hadiths_total=29233 sqlite_sha256=1c7ed790e40e0016c41dd9c3e26d75f480e68e2a9535e7a8f674449f139a3aed`.
- **Verifikasi provenance SQLite & `manifest.json`:** `verified_by='Pemilik Repository VitaNusa (Human Owner)'`, `built_by='local-verified-rebuild'`, `SELECT DISTINCT verified_by FROM hadiths WHERE review_status='approved'` -> `['Pemilik Repository VitaNusa (Human Owner)']`, `held single-grader count: 45`, `hadiths_fts count: 24809`.
- **Tests:** `tests/governance/test_build_islamic_corpus.py` (`9` tests in `2.905s OK` — termasuk uji penolakan bot & penolakan `min_graders` = `1`/`0`/`-1`/`True`/`"2"`/hilang), full backend unittest (`374` tests in `18.344s OK`), `compileall` + `ci_smoke_test.py` (`9` cases PASS) + `policy_http_smoke_test.py` (`3` cases PASS), live HTTP probe (`/health` `islamicCorpus='ready'`, `/islamic/hadith/number/1` `count=5`), `tests/quran-explorer.test.mjs` (`3/3`), `npm run test:admin-knowledge-scroll` (`6/6`), `check_agent_governance.py`, `check_suspicious_unicode.py`, untracked unicode check, dan `git diff --check` bersih.
- **Auditor Independen (`aac01f75`, `research`):** **`PASS`** (zero `HIGH`, zero `MEDIUM`, zero `LOW`). Status `DONE` dan di-commit pada branch lokal `main`.
