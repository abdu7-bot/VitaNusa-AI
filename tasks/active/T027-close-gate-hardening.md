# T027 — Close Gate Hardening: No Self-Close

**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**State:** DONE
**Dependency:** T018
**Owner:** Kilo
**Claimed at:** 2026-12-02T10:44:00Z
**Claimed files:** `tasks/active/T027-close-gate-hardening.md`, `scripts/identity_debt.py`, `scripts/task_state_parser.py`, `tests/governance/test_identity_debt.py`, `tasks/TODO.md`, `tasks/audit/T027.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T10:44:00Z
**Approval basis:** Instruksi pemilik repo: perkuat gate close sehingga pihak yang membuka utang tidak bisa menutupnya sendiri.
**Approved files/objective:** `scripts/identity_debt.py` (self-close guard + `opened_by`), `scripts/task_state_parser.py` (pass actor), tests.

---

## Objective

Mencegah worker yang membuka identity-debt menutupnya sendiri:

1. Setiap entri debt menyimpan `opened_by` (diambil dari `triggered_by.actor` atau parameter, default `"unknown"`).
2. `close_identity_debt` menolak (`PermissionError`) bila `closed_by` sama dengan `opened_by` (case-insensitive) — berlaku meski owner token ada.
3. `verify_identity_debt` melaporkan `self_closed` (close yang melanggar) sebagai anomali.
4. Parser hook meneruskan aktor (env `TASK_ACTOR` atau `"kilo"`).

## Scope

1. `tasks/active/T027-close-gate-hardening.md`
2. `scripts/identity_debt.py`
3. `scripts/task_state_parser.py`
4. `tests/governance/test_identity_debt.py`
5. `tasks/TODO.md`
6. `tasks/audit/T027.jsonl`

## Acceptance criteria

- [x] Debt menyimpan `opened_by`.
- [x] `close_identity_debt` menolak self-close (closed_by == opened_by) walau owner token ada.
- [x] `verify_identity_debt` melaporkan `self_closed`.
- [x] Test T027 lulus; T018 (8) tidak regresi.
- [x] Review terpisah lulus (`PASS`) sebelum commit tunggal T027.

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `scripts/identity_debt.py`: `opened_by` pada entri; self-close guard di `close_identity_debt`; `self_closed` di `verify_identity_debt`.
- `scripts/task_state_parser.py`: hook meneruskan `TASK_ACTOR` (default `kilo`).
- `tests/governance/test_identity_debt.py`: +4 test (total 12).

**Hasil validasi (jujur):**
- `py_compile` → OK.
- `unittest` (identity_debt + tolerant + escalation + repeated + dependency + state_parser) → `42/42 OK`.
- Live `--check-head --verify-git --strict --block-on-identity-debt` → `PASS` (exit 0).

## Review checklist

- [x] Independent review oleh non-implementer.
- [x] Audit log `tasks/audit/T027.jsonl` berantai hash terverifikasi.
- [x] Gate global tetap hijau.