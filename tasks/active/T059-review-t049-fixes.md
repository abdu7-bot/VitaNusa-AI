# T050 — Review T049 NO-GO fixes: nested check-in model, atomic reactions, sync reconciliation, structured impl SHA

**Priority:** P0
**Class:** `CODE + TEST + CONFIG`
**State:** DONE
**Dependency:** T049
**Owner:** Kilo
**Claimed at:** 2026-12-02T17:27:00Z
**Claimed files:** `tasks/active/T050-review-t049-fixes.md`, `assets/js/modules/halaqah.js`, `assets/js/modules/vitapath.js`, `assets/js/modules/multiplayer-sync.js`, `firestore.rules`, `scripts/task_audit_log.py`, `tests/governance/test_task_audit_and_enforcement.py`, `tasks/audit/T047.jsonl`, `tasks/audit/T050.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T17:26:00Z
**Approval basis:** Review T049 NO-GO: tiga temuan tersisa.
**Approved files/objective:** Fix nested model, atomic reactions, reconciliation, structured impl SHA.

---

## Objective

Memperbaiki tiga temuan NO-GO review T049:

1. **Sedang — reaksi tak terjangkau dari UI**: renderer membaca `checkIns` dari dokumen induk; data check-in per tanggal satu userId. Fix: model check-in bersarang `halaqahs/{id}/checkIns/{date}/{uid}` (satu dok per user per tanggal); `loadHalaqah` berlangganan subkoleksi `checkIns/{today}` dan membangun peta `currentCheckIns` (uid→checkin); renderer & create memakai model baru; rules `match .../checkIns/{date}/{uid}`.
2. **Sedang — UI optimistis & map usang & antrean dianggap sukses**: handler kini update atomik per-user field-path `reactions.{uid}` (set) / `__deleteFields` (toggle-off → deleteField saat send) sehingga race-free & lolos `isValidCheckInUpdate`; `multiplayer-sync` punya `onMutationFailed(id, cb)` + `_incrementRetry` memanggil cb saat menyerah (retry>10) → handler revert UI (rekonsiliasi kegagalan sinkronisasi).
3. **Sedang — audit T047 impl SHA tak diverifikasi**: `task_audit_log.py` tambah field terstruktur `implementation_commit_sha` (divalidasi format + verifier memeriksa commit ada via `git show`); entri T047 baru mencatat `aed48f5` di field ini; test baru `test_implementation_commit_sha_validated_by_verifier`.

## Not done / dokumentasi

- Model check-in lama (satu dok per tanggal) diganti bersarang; data lama di path lama tak terbaca (butuh migrasi bila ada data produksi).
- Emulator & Vite build belum dijalankan (tool tak tersedia).

## Acceptance criteria

- [x] Check-in bersarang `{date}/{uid}` + subscription subkoleksi + view model per anggota.
- [x] Reaksi atomik field-path (set/deleteField) + rekonsiliasi gagal sync.
- [x] `implementation_commit_sha` terstruktur + diverifikasi.
- [x] node/rules/anti/multiplayer/audit 17/17 OK.

## Validasi & Outcome log

- node --check (halaqah/vitapath/multiplayer-sync/user-auth/pact/jamaah) OK; rules balanced; anti 14/14; multiplayer 10/10; audit+enforcement 17/17.
- Emulator & Vite belum dijalankan (tool tak tersedia).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T050.jsonl` terverifikasi + terikat git.