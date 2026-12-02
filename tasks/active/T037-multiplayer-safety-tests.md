# T037 — Unit Tests for Multiplayer Safety Policy

**Priority:** P0
**Class:** `TEST`
**State:** DONE
**Dependency:** T036
**Owner:** Kilo
**Claimed at:** 2026-12-02T14:30:00Z
**Claimed files:** `tasks/active/T037-multiplayer-safety-tests.md`, `tests/governance/test_multiplayer_safety.py`, `tasks/TODO.md`, `tasks/audit/T037.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T14:24:00Z
**Approval basis:** Rekomendasi evaluasi: buat unit test khusus multiplayer_safety (cegah regresi safety).
**Approved files/objective:** Test semua 8 rule + high-risk + emergency + normal.

---

## Objective

Mencegah regresi bug BLOCKING (multiplayer safety mati diam-diam) dengan unit test yang menguji setiap rule `MultiplayerSafetyPolicy.evaluate` secara langsung (tanpa pydantic, agar jalan di CI lokal).

## Acceptance criteria

- [x] Test emergency → critical/blocks.
- [x] Test high-risk → restrict/solo.
- [x] Test ibadah, commercial, privacy, coercion, comparison, streak-anxiety.
- [x] Test normal → None.
- [x] Test lulus; review lulus.

## Validasi & Outcome log

- `python -m unittest tests.governance.test_multiplayer_safety` → OK.

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T037.jsonl` terverifikasi.