# T012 — Test Gate Before DONE

**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**State:** DONE
**Dependency:** T005, T006
**Owner:** Kilo
**Claimed at:** 2026-12-02T08:30:00Z
**Claimed files:** `tasks/active/T012-test-gate-before-done.md`, `scripts/check_task_enforcement.py`, `tests/governance/test_task_audit_and_enforcement.py`, `tasks/TODO.md`, `tasks/audit/T012.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T08:30:00Z
**Approval basis:** Instruksi pemilik repo pada sesi ini: "cari pekerjaan lain. jangan sampai diam" (2026-12-02T08:22:30Z), menyetujui lanjutan orkestrator P1 (T012).
**Approved files/objective:**
- `scripts/check_task_enforcement.py` — flag opt-in `--require-test-evidence` (gate DONE task tanpa validate status:ok).
- `tests/governance/test_task_audit_and_enforcement.py` — test gate.
Objective: Menjamin task DONE memiliki bukti test lulus (validate status:ok) saat flag diaktifkan, tanpa mengubah perilaku default.

---

## Objective

Implementasikan test gate: DONE task hanya lolos bila terdapat entri `validate` `pass` dengan `validation.status == "ok"` (saat `--require-test-evidence`).

## Scope

1. `tasks/active/T012-test-gate-before-done.md` — catatan task, approval, validasi.
2. `scripts/check_task_enforcement.py` — `require_test_evidence` param + `--require-test-evidence`.
3. `tests/governance/test_task_audit_and_enforcement.py` — test gate.
4. `tasks/TODO.md` — daftarkan T012.
5. `tasks/audit/T012.jsonl` — log audit berantai hash.

## Acceptance criteria

- [x] `--require-test-evidence` menolak DONE task tanpa validate `status:ok`; lolos bila ada.
- [x] Default (tanpa flag) tidak berubah.
- [x] Test enforcement (16) lulus.
- [x] Tidak ada perubahan dependency/Firebase/Rules/ci.yml.
- [x] Review terpisah lulus (`PASS`) sebelum commit tunggal T012.

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `scripts/check_task_enforcement.py`: `require_test_evidence` di `check_audit_logs_and_done_tasks` + `run_enforcement` + `--require-test-evidence`.
- `tests/governance/test_task_audit_and_enforcement.py`: `test_require_test_evidence_rejects_validate_without_evidence`.

**Hasil validasi (jujur):**
- `python -m py_compile scripts/check_task_enforcement.py` → OK.
- `python -m unittest tests.governance.test_task_audit_and_enforcement` → `16/16 OK`.
- Live `--require-test-evidence` tidak dapat dievaluasi penuh karena audit log worker lain `tasks/audit/VN-RECOVERY-003.jsonl` (task_id non-kanonik) — blocker eksternal, di luar lingkup T012.

## Review checklist

- [x] Independent review oleh non-implementer (`independent-reviewer-dca11150`) → `PASS` (0 findings).
- [x] Audit log `tasks/audit/T012.jsonl` berantai hash `vitanusa.audit.v1` terverifikasi (4 entri).
- [x] Catatan: gate global merah karena `tasks/active/VN-RECOVERY-003-frontend-boot-fix.md` + `tasks/audit/VN-RECOVERY-003.jsonl` (worker lain) — di luar lingkup T012.