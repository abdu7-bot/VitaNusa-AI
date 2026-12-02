# T017 — Escalation Log (Hash-Chained) & Similarity Failure Matching

**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**State:** DONE
**Dependency:** T014
**Owner:** Kilo
**Claimed at:** 2026-12-02T09:40:00Z
**Claimed files:** `tasks/active/T017-escalation-log-and-similarity.md`, `scripts/check_task_enforcement.py`, `tests/governance/test_task_escalation_log.py`, `tasks/TODO.md`, `tasks/audit/T017.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T09:40:00Z
**Approval basis:** Instruksi pemilik repo (2026-12-02T09:25:57Z): eskalasi T014 ke log terpisah yang di-hash (bukan stdout saja), dan deteksi kegagalan memakai similarity threshold (bukan exact match) agar kegagalan yang berubah sedikit tidak lolos.
**Approved files/objective:**
- `scripts/check_task_enforcement.py` — eskalasi ditulis ke `tasks/audit/escalations.jsonl` (rantai hash) + pencocokan note ter-normalisasi (similarity).
- `tests/governance/test_task_escalation_log.py` — test.
Objective: Eskalasi tamper-evident (hash-chained) dan deteksi kegagalan tahan variasi teks.

---

## Objective

1. Setiap eskalasi `check_repeated_failures` ditulis ke log terpisah `tasks/audit/escalations.jsonl` dengan rantai hash (tamper-evident), bukan hanya stdout.
2. Pencocokan kegagalan memakai note ter-normalisasi (lowercase, tanpa digit, tanpa tanda baca) sehingga "boom", "Boom!", "boom 1" dianggap identik (similarity), bukan exact match.

## Scope

1. `tasks/active/T017-escalation-log-and-similarity.md`
2. `scripts/check_task_enforcement.py`
3. `tests/governance/test_task_escalation_log.py`
4. `tasks/TODO.md`
5. `tasks/audit/T017.jsonl`

## Acceptance criteria

- [x] Eskalasi `check_repeated_failures` beralamat ke `tasks/audit/escalations.jsonl` dengan `prev_sha`/`sha` (rantai hash), selain dicetak ke stdout.
- [x] Pencocokan kegagalan memakai note ter-normalisasi (similarity); "boom"/"Boom!"/"boom 1" dihitung identik.
- [x] `--check-failures` tetap opt-in; exit code tidak berubah (tanpa hard-stop).
- [x] Test T017 lulus; T014 (5) tetap lulus.
- [x] Review terpisah lulus (`PASS`) sebelum commit tunggal T017.

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `scripts/check_task_enforcement.py`: `_normalize_note` (lowercase, buang digit/tanda baca) dipakai sebagai kunci similarity; `_append_escalation` menulis ke `tasks/audit/escalations.jsonl` dengan rantai hash `prev_sha`/`sha`; `main()` memanggilnya saat `--check-failures`; `escalations.jsonl` dikecualikan dari sumber deteksi.
- `tests/governance/test_task_escalation_log.py`: 5 test.

**Hasil validasi (jujur):**
- `python -m py_compile` → OK.
- `python -m unittest tests.governance.test_task_escalation_log tests.governance.test_task_repeated_failures` → `10/10 OK`.
- Live gate `--check-head --verify-git --strict --check-failures` → `PASS` (exit 0).

## Review checklist

- [x] Independent review oleh non-implementer.
- [x] Audit log `tasks/audit/T017.jsonl` berantai hash `vitanusa.audit.v1` terverifikasi.
- [x] Gate global tetap hijau.