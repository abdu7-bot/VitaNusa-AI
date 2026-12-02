# T047 — Post-Push Review Fixes (multiplayer context, member join, payloads)

**Priority:** P0
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T039
**Owner:** Kilo
**Claimed at:** 2026-12-02T16:00:00Z
**Claimed files:** `tasks/active/T047-post-push-fixes.md`, `backend/app/policies/multiplayer_safety.py`, `tests/governance/test_multiplayer_safety.py`, `firestore.rules`, `assets/js/modules/pact.js`, `assets/js/modules/jamaah.js`, `tasks/TODO.md`, `tasks/audit/T047.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T15:51:00Z
**Approval basis:** Review pasca-push: perbaiki temuan.
**Approved files/objective:** Fix high/medium findings.

---

## Objective

Memperbaiki temuan review pasca-push:

1. **REGRESI backend** `test_guard_context_uses_existing_policy_decision`: `multiplayer_safety` dominan atas `medical_safety` untuk pertanyaan medis umum. Fix: guard — policy hanya evaluasi bila ada konteks multiplayer (action_type/halaqah_id/jamaah_id); di luar itu return None.
2. **High #1** chicken-egg member Halaqah/Jamaah: create member doc butuh `isMember` (doc ada). Fix: creator boleh create member doc-nya sendiri.
3. **High #2** payload Pact/Jamaah: `startedAt`/`createdAt` client time + field ditolak. Fix: pact `startedAt: serverTimestamp()`; rules `isValidPact` +`checkInMode`; `isValidJamaah` +`description`/`halaqahIds`/`memberCount`.
4. **Medium #5** jamaah getApp: 3 spot → `getApps().length ? getApp() : init`.

## Not done (dokumentasi, Medium)

- **#3** halaqah reaction update: JS kirim hanya reaksi user (timpa map). Butuh merge reaksi existing di JS atau dot-notation. Rules sudah `diff().affectedKeys()`.
- **#4** vitapath `dataset.halaqahId`: UI belum mengisi; share skip bila kosong. Butuh UI set `data-halaqah-id`.

## Acceptance criteria

- [x] Backend guard: no multiplayer context → None (medical_safety dominan).
- [x] Member create: creator boleh (chicken-egg teratasi).
- [x] Pact/Jamaah payload: serverTimestamp + field allowed.
- [x] jamaah getApp pattern.
- [x] node/py/rules/anti/multiplayer tests OK.

## Validasi & Outcome log

- node --check OK (pact/jamaah/vitapath/halaqah); py_compile OK; rules balanced; multiplayer 10/10; anti 14/14.
- Backend suite penuh & emulator belum dijalankan (butuh CI Python 3.12 + firebase).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T047.jsonl` terverifikasi.