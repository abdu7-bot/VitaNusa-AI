# T036 — Review Fixes: Multiplayer Safety & Module Bugs

**Priority:** P0
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T028, T029
**Owner:** Kilo
**Claimed at:** 2026-12-02T13:40:00Z
**Claimed files:** `tasks/active/T036-review-fixes.md`, `backend/app/policies/multiplayer_safety.py`, `assets/js/modules/multiplayer-sync.js`, `assets/js/modules/halaqah.js`, `assets/js/modules/quranic-reflection.js`, `assets/js/modules/pact.js`, `assets/js/modules/mentorship.js`, `assets/js/modules/competence-tree.js`, `firestore.rules`, `tasks/TODO.md`, `tasks/audit/T036.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T13:34:00Z
**Approval basis:** Owner memerintahkan review & evaluasi semua, perbaiki error langsung.
**Approved files/objective:** Perbaikan bug dari code review T028/T029.

---

## Objective

Memperbaiki bug nyata yang ditemukan saat review kode T028/T029:

1. **BLOCKING** `multiplayer_safety.py`: `classify_risk` dipanggil dengan arg salah + `.level` tidak ada → semua proteksi multiplayer safety mati diam-diam. Fix: pakai `evaluate_safety` + `SafetyLevel` (seperti `medical_safety.py`).
2. `multiplayer-sync.js`: `createdAt: new Date()` → `serverTimestamp()` (rules butuh `request.time`).
3. `halaqah.js`: `querySelector` → `querySelectorAll().forEach` (3 tombol next-step).
4. `quranic-reflection.js`: `reflection.ayah` → `reflection.ayat.ayah`.
5. `pact.js`/`mentorship.js`/`competence-tree.js`/`halaqah.js`/`multiplayer-sync.js`: `getApp() || initializeApp` → `getApps().length ? getApp() : initializeApp` (getApp() melempar bila belum init).
6. `firestore.rules`: `challengeData.progress is map` → guard `hasAny(["progress"])` (progress opsional).

## Out of scope (follow-up terdokumentasi, butuh koordinasi JS+rules + emulator)

- Firestore update validators pakai `request.resource.data` (full doc) bukan `diff().affectedKeys()` — semua partial update.
- `mentorship` `userIds` hasAll/hasOnly + `isMentorOrApprentice`.
- `vitapath.js` literal `{halaqahId}` (butuh sumber halaqahId).
- `jamaahs` update hanya creator; `mentorship_requests` rule; `/insights` public read.

## Acceptance criteria

- [x] `py_compile` multiplayer_safety OK; evaluate tidak exception (emergency/normal/ibadah/commercial benar).
- [x] `node --check` semua modul OK.
- [x] anti-patterns 14/14.
- [x] Review terpisah lulus.

## Validasi & Outcome log

- `py_compile` OK; `node --check` OK (7 modul); anti-patterns 14/14.
- Test runtime multiplayer_safety: emergency→critical, normal→None, ibadah→block, commercial→restrict.

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T036.jsonl` terverifikasi.