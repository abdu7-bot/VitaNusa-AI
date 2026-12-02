# T011 — Task Dependency Checking

**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**State:** DONE
**Dependency:** T010
**Owner:** Kilo
**Claimed at:** 2026-12-02T08:22:30Z
**Claimed files:** `tasks/active/T011-task-dependency-checking.md`, `scripts/task_state_parser.py`, `tests/governance/test_task_dependency.py`, `tasks/TODO.md`, `tasks/audit/T011.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T08:22:30Z
**Approval basis:** Instruksi pemilik repo pada sesi ini: "cari pekerjaan lain. jangan sampai diam" (2026-12-02T08:22:30Z), menyetujui lanjutan pekerjaan orkestrator P1 (T011).
**Approved files/objective:**
- `scripts/task_state_parser.py` — fungsi `check_task_dependencies` + flag CLI `--check-deps`.
- `tests/governance/test_task_dependency.py` — test dependency.
Objective: Menambahkan pemeriksaan graf dependensi task (missing/self/circular/unsatisfied) tanpa mengubah perilaku parser T010 yang ada.

---

## Objective

Implementasikan task dependency checking di atas parser T010: deteksi dependensi hilang, dependensi ke diri sendiri, siklus, dan dependensi belum terpenuhi.

## Scope

1. `tasks/active/T011-task-dependency-checking.md` — catatan task, approval, validasi.
2. `scripts/task_state_parser.py` — `check_task_dependencies(snapshot)` + `--check-deps`.
3. `tests/governance/test_task_dependency.py` — 8 test.
4. `tasks/TODO.md` — daftarkan T011.
5. `tasks/audit/T011.jsonl` — log audit berantai hash.

## Acceptance criteria

- [x] `check_task_dependencies` melaporkan `missing-dependency`, `self-dependency`, `circular-dependency` (error) dan `unsatisfied-dependency` (warning).
- [x] Flag CLI `--check-deps` menghasilkan output & exit code non-zero saat error dependensi.
- [x] Test T011 (8) lulus; test non-live T010 tetap lulus (tidak ada regresi).
- [x] Tidak ada perubahan pada `ci.yml`, dependency, Firebase, atau Firestore Rules.
- [x] Review terpisah lulus (`PASS`) sebelum commit tunggal T011.

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `scripts/task_state_parser.py`: `check_task_dependencies` (DFS cycle detection + missing/self/unsatisfied) + `--check-deps` CLI.
- `tests/governance/test_task_dependency.py`: 8 test (missing/self/circular/unsatisfied/satisfied/none + 2 CLI).

**Hasil validasi (jujur):**
- `python -m py_compile scripts/task_state_parser.py` → OK.
- `python -m unittest tests.governance.test_task_dependency` → `8/8 OK`.
- `python scripts/task_state_parser.py --check-deps --strict` → 0 dependency issue (hanya error parse pre-existing `VN-RECOVERY-003` milik worker lain).
- Catatan: 2 test live-repo T010 (`test_live_repository_parses_with_zero_errors`, `test_cli_json_and_strict_smoke_passes_on_live_repo`) merah karena file `tasks/active/VN-RECOVERY-003-frontend-boot-fix.md` (worker lain, ID non-kanonik) — bukan regresi T011.

## Review checklist

- [x] Independent review oleh non-implementer (`independent-reviewer-dca1f010`) → `PASS` (0 findings).
- [x] Audit log `tasks/audit/T011.jsonl` berantai hash `vitanusa.audit.v1` terverifikasi (4 entri).
- [x] Catatan: gate global merah karena `tasks/active/VN-RECOVERY-003-frontend-boot-fix.md` (worker lain) — di luar lingkup T011.