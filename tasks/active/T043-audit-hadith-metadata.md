# T043 — Audit metadata hadits

**Priority:** P4
**Class:** `DOC + TEST`
**State:** DONE
**Dependency:** T042
**Owner:** Antigravity
**Claimed at:** 2026-12-04T04:18:00Z
**Claimed files:** `docs/architecture/hadith-metadata-audit.md`, `backend/tests/test_hadith_metadata_audit.py`, `tasks/active/T043-audit-hadith-metadata.md`, `tasks/audit/T043.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Objective

Mengaudit metadata 29.233 entri hadits pada `backend/data/islamic/islamic_core.sqlite` (koleksi, `book_name`, `hadith_number`, `matan_arabic`, `sanad_summary`, `translation_id`, `grade`, `grader_source`, `takhrij_notes`, `review_status`) serta menambahkan regression test pada `backend/tests/test_hadith_metadata_audit.py` yang memastikan integritas metadata dan penolakan kualitas rendah (`dhaif`/`maudhu`/`unknown`) tetap konsisten.

## Acceptance criteria

- [x] `docs/architecture/hadith-metadata-audit.md` memuat statistik lengkap terverifikasi atas 29.233 hadits di `islamic_core.sqlite` beserta batasan kualitas dan gap `sanad_summary`/`book_name`.
- [x] `backend/tests/test_hadith_metadata_audit.py` menguji korpus SQLite nyata (field wajib, konsistensi `review_status` vs `grade`, dan API pencarian tidak membocorkan `dhaif`/`maudhu`).
- [x] Governance, unicode, `task_state_parser.py --strict`, dan unittest lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_hadith_metadata_audit.py -v`: **3/3 OK** (0.622s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q tests/test_hadith_metadata_audit.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — hanya menyentuh file yang terdaftar di `Claimed files`.
- [x] Accuracy — seluruh angka sesuai hasil kueri SQLite nyata.
- [x] Regression — test audit hadits & suite Islamic lulus.
- [x] Documentation consistency — `T043` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Self-review / reviewer PASS (`independent-reviewer-antigravity`).
