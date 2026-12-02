# T014 — Stop Condition for Repeated Failures

**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**State:** DONE
**Dependency:** T005
**Owner:** Kilo
**Claimed at:** 2026-12-02T09:07:31Z
**Claimed files:** `tasks/active/T014-stop-condition-repeated-failures.md`, `scripts/check_task_enforcement.py`, `tests/governance/test_task_repeated_failures.py`, `tasks/TODO.md`, `tasks/audit/T014.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T09:07:31Z
**Approval basis:** Instruksi + desain pemilik repo pada sesi ini (2026-12-02T09:07:31Z): "mulai dari tiga kegagalan identik dalam jendela waktu, eskalasi ke log bukan hard-stop; hard-stop adalah keputusan manusia."
**Approved files/objective:**
- `scripts/check_task_enforcement.py` — `check_repeated_failures` + `--check-failures`/`--failure-threshold`/`--failure-window-seconds`.
- `tests/governance/test_task_repeated_failures.py` — test.
Objective: Mendeteksi kegagalan identik berulang dan **mengeskalasi ke log (warning)**, bukan menghentikan pipeline secara otomatis.

---

## Objective

Implementasikan stop condition untuk kegagalan berulang dengan prinsip: **eskalasi ke log, bukan hard-stop**. Hard-stop adalah keputusan manusia.

## Acceptance criteria (disepakati dengan pemilik repo)

- [x] Deteksi `threshold` (default 3) entri `result == "fail"` **identik** (action + note sama) dalam `window_seconds` (default 3600).
- [x] Hasil adalah **eskalasi log (warning)** — `check_repeated_failures` **tidak pernah** raise dan **tidak pernah** mengubah exit code (tidak ada hard-stop).
- [x] Threshold & jendela waktu dapat dikonfigurasi (`--failure-threshold`, `--failure-window-seconds`).
- [x] Opt-in via `--check-failures`; default enforcement tidak berubah.
- [x] Test T014 (5) lulus; tidak ada perubahan dependency/Firebase/Rules/ci.yml.
- [x] Review terpisah lulus (`PASS`) sebelum commit tunggal T014.

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `scripts/check_task_enforcement.py`: `check_repeated_failures` (escalation-only) + flag CLI.
- `tests/governance/test_task_repeated_failures.py`: 5 test (3-in-window escalate, 2 no, out-of-window no, different-notes no, CLI exit-0).

**Hasil validasi (jujur):**
- `python -m py_compile scripts/check_task_enforcement.py` → OK.
- `python -m unittest tests.governance.test_task_repeated_failures` → `5/5 OK`.
- Catatan: gate global merah karena `VN-RECOVERY-003` (worker lain, lihat T015) — di luar lingkup T014.

## Review checklist

- [x] Independent review oleh non-implementer (`independent-reviewer-dc9f67cf`) → `PASS` (0 blocking/medium; 6 INFO).
- [x] Audit log `tasks/audit/T014.jsonl` berantai hash `vitanusa.audit.v1` terverifikasi (4 entri).
- [x] Catatan: gate global merah karena `VN-RECOVERY-003` (worker lain, dilacak via T015) — di luar lingkup T014.