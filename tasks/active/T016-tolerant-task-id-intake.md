# T016 — Tolerant Task-ID Intake (Loose Intake, Canonical Normalization)

**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**State:** DONE
**Dependency:** T010, T005
**Owner:** Kilo
**Claimed at:** 2026-12-02T09:25:57Z
**Claimed files:** `tasks/active/T016-tolerant-task-id-intake.md`, `scripts/task_state_parser.py`, `scripts/task_audit_log.py`, `tests/governance/test_task_tolerant_id.py`, `tasks/TODO.md`, `tasks/audit/T016.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T09:25:57Z
**Approval basis:** Instruksi pemilik repo pada sesi ini (2026-12-02T09:25:57Z): parser harus toleran terhadap varian ID (regex longgar di intake, normalisasi ke kanonik di dalam) agar satu string non-kanonik tidak menghentikan seluruh rantai gate.
**Approved files/objective:**
- `scripts/task_state_parser.py` — terima ID non-kanonik (mis. `VN-RECOVERY-003`) sebagai **warning** `non-canonical-task-id`, bukan error.
- `scripts/task_audit_log.py` — `verify_all_audit_files` melewati file audit non-kanonik dengan peringatan ke stderr, bukan raise.
Objective: Menghilangkan single point of failure di level identitas tanpa menghilangkan visibilitas (tetap warning).

---

## Objective

Buat intake ID toleran: regex longgar menerima varian (mis. `VN-RECOVERY-003`), dinormalisasi/ditandai kanonik di dalam, dan pelanggaran kanonik menjadi **warning** (terlihat) bukan **error** (memblokir). Tujuan: sistem tidak mati karena satu string.

## Scope

1. `tasks/active/T016-tolerant-task-id-intake.md`
2. `scripts/task_state_parser.py` — legacy heading/filename fallback + warning.
3. `scripts/task_audit_log.py` — `verify_all_audit_files` skip non-kanonik + warning stderr.
4. `tests/governance/test_task_tolerant_id.py` — test.
5. `tasks/TODO.md`
6. `tasks/audit/T016.jsonl`

## Acceptance criteria

- [x] `task_state_parser` menerima file dengan ID non-kanonik (mis. `VN-RECOVERY-003`) sebagai warning `non-canonical-task-id`, bukan error `missing-task-id`.
- [x] `task_audit_log.verify_all_audit_files` tidak raise untuk file non-kanonik; memberi peringatan ke stderr dan melewatinya.
- [x] `--strict` `task_state_parser` dan `check_task_enforcement` tidak lagi merah karena ID non-kanonik (warning tidak menggagalkan strict).
- [x] ID kanonik tetap tervalidasi ketat; hanya intake yang longgar.
- [x] Test T016 lulus; T010/T011/T013/T014 tidak regresi.
- [x] Review terpisah lulus (`PASS`) sebelum commit tunggal T016.

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `scripts/task_state_parser.py`: `LEGACY_TASK_ID_RE`/`LEGACY_HEADING_RE` + fallback heading/filename → warning `non-canonical-task-id` (bukan error `missing-task-id`).
- `scripts/task_audit_log.py`: `verify_all_audit_files` skip file non-kanonik + peringatan stderr (bukan raise).
- `tests/governance/test_task_tolerant_id.py`: 4 test.

**Hasil validasi (jujur):**
- `python -m py_compile scripts/task_state_parser.py scripts/task_audit_log.py` → OK.
- `python -m unittest tests.governance.test_task_tolerant_id` → `4/4 OK`.
- Live gate (sebelumnya merah) kini **hijau**:
  - `task_state_parser --strict` → `0 error(s), 1 warning(s)` (VN-RECOVERY-003 = warning).
  - `task_audit_log verify --all --verify-git` → `Audit verification passed: 12 log(s), 48 entries`.
  - `check_task_enforcement --check-head --verify-git --strict` → `PASS`.

## Review checklist

- [x] Independent review oleh non-implementer (`independent-reviewer-dc9e38b4`) → `PASS` (0 blocking; 1 LOW DRY remediated).
- [x] Audit log `tasks/audit/T016.jsonl` berantai hash `vitanusa.audit.v1` terverifikasi (4 entri).
- [x] Gate global kini hijau (VN-RECOVERY-003 = warning, bukan error).