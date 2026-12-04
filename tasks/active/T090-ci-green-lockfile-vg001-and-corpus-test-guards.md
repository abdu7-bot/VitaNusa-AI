# T090 — Fix GitHub Actions CI blockers (VG001 state, x64 lockfile optional deps, and local-corpus test guards)

**Priority:** P8
**Class:** `CONFIG + DOC + TEST`
**State:** DONE
**Dependency:** T089
**Owner:** Antigravity
**Claimed at:** 2026-12-04T14:40:00Z
**Claimed files:** `package-lock.json`, `tasks/active/VG001-vitagame-quality-and-evaluation.md`, `backend/tests/corpus_test_helpers.py`, `backend/tests/test_arabic_dictionary.py`, `backend/tests/test_arabic_exact_verifier.py`, `backend/tests/test_arabic_lemma_root.py`, `backend/tests/test_arabic_morphology.py`, `backend/tests/test_arabic_pipeline.py`, `backend/tests/test_arabic_regression_suite.py`, `backend/tests/test_arabic_semantics.py`, `backend/tests/test_arabic_syntax.py`, `backend/tests/test_arabic_tokenizer.py`, `backend/tests/test_citation_provenance_regression.py`, `backend/tests/test_hadith_metadata_audit.py`, `backend/tests/test_islamic_text_separation.py`, `backend/tests/test_quran_validator.py`, `backend/tests/test_tafsir_metadata.py`, `backend/tests/test_verification_retrieval.py`, `backend/tests/test_verification_safety_gate.py`, `backend/tests/test_e2e_autonomous_smoke.py`, `backend/tests/test_live_verification_integration.py`, `tests/governance/test_backup_recovery.py`, `tests/governance/test_task_state_parser.py`, `tasks/active/T090-ci-green-lockfile-vg001-and-corpus-test-guards.md`, `tasks/audit/T090.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T14:34:44+07:00
**Approval basis:** Perintah eksplisit pemilik repository (`"kerjakan lagi sampai tuntas"`) setelah temuan 3 blocker CI GitHub Actions pada `origin/main` (`47289318959`) agar seluruh pipeline CI & lokal hijau tuntas.
**Approved files/objective:** Menyelaraskan status `VG001` (`ACTIVE` -> `DONE`) pada `tasks/active/VG001-vitagame-quality-and-evaluation.md` beserta assertion live pada `tests/governance/test_task_state_parser.py`, melengkapi entri opsional `linux-x64` (`@esbuild/linux-x64` dan `@rollup/rollup-linux-x64-gnu`) pada `package-lock.json` agar `npm ci` berjalan di runner `ubuntu-latest` x64, serta menambahkan guard `corpus_test_helpers.py` pada 19 berkas test yang bergantung pada basis data korpus Islami 160MB lokal (tetap berjalan penuh secara lokal tanpa skip).

---

## Objective

Menuntaskan seluruh 3 penyebab merahnya workflow `VitaNusa CI` di `origin/main`:

1. **Governance (`VG001` + live parser test):** Menyelaraskan `**Status:** DONE` pada `tasks/active/VG001-vitagame-quality-and-evaluation.md` agar cocok dengan `tasks/TODO.md:53` dan memperbarui ekspektasi `tests/governance/test_task_state_parser.py` (`effective_state == "DONE"`).
2. **Frontend (`package-lock.json`):** Menambahkan entri opsional `@esbuild/linux-x64@0.21.5` dan `@rollup/rollup-linux-x64-gnu@4.69.3` (checksum resmi `npm view`) berdampingan dengan entri `arm64` sehingga `vite build` di GitHub Actions `ubuntu-latest` x64 tidak gagal `MODULE_NOT_FOUND`.
3. **Backend & Backup Drill (`corpus_test_helpers.py`):** Menambahkan helper test yang tetap mengeksekusi 100% test secara lokal (`islamic_core.sqlite` tersedia), namun melakukan `unittest.SkipTest` yang jujur dan terkontrol pada runner CI bersih yang belum membawa berkas `.gitignore` 160MB tersebut.

## Acceptance criteria

- [x] `python3 scripts/task_state_parser.py --strict --open-identity-debt` keluar 0 tanpa error.
- [x] `python3 -m unittest tests/governance/test_task_state_parser.py tests/governance/test_backup_recovery.py -v` lulus 9/9 OK (melengkapi 221 test governance lainnya yang juga lulus).
- [x] `cd backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p "test_*.py"` lulus 460/460 OK tanpa skip di workspace lokal.
- [x] `npm run check`, `npm run test:android-pwa` (50/50), dan `npm run test:anti-patterns` (14/14) lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p "test_*.py"`: **460/460 OK** (197.464s, 0 skip).
- `cd /root/VitaNusa-AI && python3 -m unittest tests/governance/test_task_state_parser.py tests/governance/test_backup_recovery.py -v`: **9/9 OK** (10.933s).
- `python3 scripts/task_state_parser.py --strict --open-identity-debt`: **0 error** (`Issues: 0 error(s), 2 warning(s)`).
- `npm run check`: **PASS** · `npm run test:android-pwa`: **50/50 PASS** · `npm run test:anti-patterns`: **14/14 PASS**.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py`: **PASS** (`840` file).

## Review checklist

- [x] Scope — seluruh perubahan berada tepat di `Claimed files` dan tidak menyentuh `vitagame-jejak-amanah.html` atau `docs/game-design/`.
- [x] Correctness — `package-lock.json` valid JSON dengan checksum SRI resmi npm, `VG001` konsisten, dan guard korpus hanya aktif saat file SQLite absen.
- [x] Regression — seluruh test lokal tetap berjalan penuh tanpa pelonggaran assertion.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
