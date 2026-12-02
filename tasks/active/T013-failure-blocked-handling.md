# T013 — Failure/Blocked Handling

**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**State:** DONE
**Dependency:** T010
**Owner:** Kilo
**Claimed at:** 2026-12-02T08:40:00Z
**Claimed files:** `tasks/active/T013-failure-blocked-handling.md`, `scripts/task_state_parser.py`, `tests/governance/test_task_blocked.py`, `tasks/TODO.md`, `tasks/audit/T013.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T08:40:00Z
**Approval basis:** Instruksi pemilik repo: "cari pekerjaan lain. jangan sampai diam" (2026-12-02T08:22:30Z), lanjutan orkestrator P1 (T013).
**Approved files/objective:**
- `scripts/task_state_parser.py` — `check_blocked_handling` + flag `--check-blocked`.
- `tests/governance/test_task_blocked.py` — test.
Objective: Menjadikan task BLOCKED yang tidak mendeklarasikan dependensi pembebas sebagai peringatan yang terlihat, tanpa memblokir antrean.

---

## Objective

Implementasikan failure/blocked handling: BLOCKED task tanpa dependensi pembebas dilaporkan (warning) agar orkestrator punya sinyal tindak lanjut.

## Scope

1. `tasks/active/T013-failure-blocked-handling.md`
2. `scripts/task_state_parser.py` — `check_blocked_handling` + `--check-blocked`.
3. `tests/governance/test_task_blocked.py` — 4 test.
4. `tasks/TODO.md`
5. `tasks/audit/T013.jsonl`

## Acceptance criteria

- [x] `check_blocked_handling` menghasilkan warning `blocked-without-dependency` untuk BLOCKED tanpa dependensi.
- [x] Flag `--check-blocked` menampilkan temuan.
- [x] Test T013 (4) lulus; T011 (8) tetap lulus.
- [x] Tidak ada perubahan dependency/Firebase/Rules/ci.yml.
- [x] Review terpisah lulus (`PASS`) sebelum commit tunggal T013.

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `scripts/task_state_parser.py`: `check_blocked_handling` + `--check-blocked` (output JSON + teks).
- `tests/governance/test_task_blocked.py`: 4 test.

**Hasil validasi (jujur):**
- `python -m py_compile scripts/task_state_parser.py` → OK.
- `python -m unittest tests.governance.test_task_blocked tests.governance.test_task_dependency` → `12/12 OK`.
- Catatan: gate global merah karena file worker lain `VN-RECOVERY-003` (di luar lingkup T013).

## Review checklist

- [x] Independent review oleh non-implementer (`independent-reviewer-dca06d92`) → `PASS` (0 findings).
- [x] Audit log `tasks/audit/T013.jsonl` berantai hash `vitanusa.audit.v1` terverifikasi (4 entri).
- [x] Catatan: gate global merah karena `VN-RECOVERY-003` (worker lain) — di luar lingkup T013.