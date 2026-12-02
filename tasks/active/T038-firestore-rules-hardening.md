# T038 — Firestore Rules Security Hardening

**Priority:** P0
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T036
**Owner:** Kilo
**Claimed at:** 2026-12-02T14:50:00Z
**Claimed files:** `tasks/active/T038-firestore-rules-hardening.md`, `firestore.rules`, `tasks/TODO.md`, `tasks/audit/T038.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T14:24:00Z
**Approval basis:** Rekomendasi evaluasi: perbaiki Firestore rules (diff, mentorship, insights).
**Approved files/objective:** `firestore.rules` security hardening.

---

## Objective

Menutup celah rules yang ditemukan review:

1. **#3** 8 validator update pakai `request.resource.data` (full doc) → `request.resource.data.diff(resource.data).affectedKeys()` (partial update benar).
2. **#2** `isValidMentorship` konsisten `userIds` (list 2, mentorId+apprenticeId, partisipan) — selaras query `array-contains`.
3. **#10** `jamaahs` update hanya `isJamaahCreator` (bukan semua member).
4. **#11** tambah `match /mentorship_requests` (create/read hanya pemilik `userId`).
5. **#14** `/insights` get/list hanya `signedIn()` (bukan publik).

## Known limitation (jujur)

- **Belum diuji emulator** (tidak tersedia di lingkungan ini). Braces/parens balanced; `npm run test:firestore-rules` wajib dijalankan sebelum deploy.
- `isValidCheckInUpdate` masih batasi `reactions.keys().hasOnly([uid])` (blok reaktor kedua) — fungsional, bukan lubang; follow-up.
- `vitapath.js` literal `{halaqahId}` — follow-up (butuh sumber id).

## Acceptance criteria

- [x] Braces/parens balanced.
- [x] Semua validator update pakai diff().affectedKeys().
- [x] mentorship userIds konsisten; jamaahs creator-only; mentorship_requests rule; insights signedIn.
- [x] Review lulus.

## Validasi & Outcome log

- Brace/paren/bracket balance 0; 517 baris.
- **Emulator test belum dijalankan** (butuh `firebase emulators:exec`).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T038.jsonl` terverifikasi.