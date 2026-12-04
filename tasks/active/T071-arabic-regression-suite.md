# T071 — Arabic verification regression suite

**Priority:** P7
**Class:** `TEST`
**State:** DONE
**Dependency:** T070
**Owner:** Antigravity
**Claimed at:** 2026-12-04T07:08:00Z
**Claimed files:** `backend/tests/test_arabic_regression_suite.py`, `tasks/active/T071-arabic-regression-suite.md`, `tasks/audit/T071.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Objective

Menambahkan suite regresi terpadu *end-to-end* untuk seluruh lapisan verifikasi bahasa Arab (`T050`–`T058`) pada `backend/tests/test_arabic_regression_suite.py`, menguji ayat-ayat kanonikal Al-Qur'an (`1:1`, `1:2`, `2:168`, `2:255`, `112:1`), serangan teks adversarial (kontrol tersembunyi `U+200B`, bidi override, injeksi HTML, pergeseran satu harakat), validasi klaim sharf & nahwu, kamus akar kata, serta penolakan makna semantik rekaan.

## Acceptance criteria

- [x] Seluruh ayat uji kanonikal (`1:1`, `1:2`, `2:168`, `2:255`, `112:1`) lolos dengan skor kepercayaan `high` dan sumber provenance lengkap.
- [x] Teks adversarial (`U+200B`, `\u202e`, HTML markup, harakat/huruf dimanipulasi, klaim i'rab/akar palsu, dan arti semantik palsu) terdeteksi gagal/diblokir tanpa crash.
- [x] `backend/tests/test_arabic_regression_suite.py` lulus 100% tanpa menyentuh production code.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_arabic_*.py -v`: **15/15 OK** (5.768s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q tests/test_arabic_regression_suite.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — hanya menyentuh file yang terdaftar di `Claimed files` (nol perubahan production).
- [x] Correctness — seluruh skenario kanonikal & adversarial verifikasi Arab teruji.
- [x] Regression — seluruh `test_arabic_*.py` tetap hijau.
- [x] Documentation consistency — `T071` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Self-review PASS (`TEST`).
