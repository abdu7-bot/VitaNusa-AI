# T048 — Post-Review Fixes: offline pact timestamp, named Firebase app, Timestamp render, reactions merge, vitapath halaqahId, audit binding

**Priority:** P0
**Class:** `CODE + TEST + CONFIG`
**State:** DONE
**Dependency:** T047
**Owner:** Kilo
**Claimed at:** 2026-12-02T16:24:00Z
**Claimed files:** `tasks/active/T048-post-review-fixes.md`, `assets/js/modules/user-auth.js`, `assets/js/modules/multiplayer-sync.js`, `assets/js/modules/pact.js`, `assets/js/modules/jamaah.js`, `assets/js/modules/halaqah.js`, `assets/js/modules/vitapath.js`, `firestore.rules`, `tasks/audit/T047.jsonl`, `tasks/audit/T048.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T16:23:00Z
**Approval basis:** Review pasca-T047: perbaiki temuan High/Medium.
**Approved files/objective:** Fix 5 findings + bind T047 audit to git.

---

## Objective

Memperbaiki temuan review pasca-T047:

1. **High — Pact timestamp offline**: `serverTimestamp()` disimpan ke IndexedDB (pact.js) lalu kehilangan identitas transform saat flush. Fix: timestamp dibuat saat mutation dikirim. `pactData` pakai marker `__serverTimestamps: ['startedAt']`; `multiplayer-sync._executeMutation` membuat `serverTimestamp()` untuk field bertanda saat send (bukan disimpan di queue).
2. **Medium — named Firebase app**: jamaah.js (3 spot), pact.js (2), halaqah.js, multiplayer-sync.js memakai `getApp()` (default app) yang gagal bila hanya app bernama `vitanusa-public` ada. Fix: helper `getPublicFirebaseApp()` di user-auth.js dipakai semua modul.
3. **Medium — Pact history Timestamp**: renderer pact.js memperlakukan `startedAt` sebagai string/Date. Fix: `toDate()`/`formatDate()` menangani `Timestamp.toDate()`, Date, string, number.
4. **Medium — reactions merge**: halaqah.js reaction update hanya kirim reaksi user (timpa peta). Fix: merge `currentHalaqah.checkIns[date][targetUser].reactions` + set/delete key user; sesuai rules `isValidCheckInUpdate` (diff hanya key user).
5. **Medium — vitapath halaqahId**: dibaca tapi tak diisi. Fix: `dataset.halaqahId` diisi dari `container.dataset.halaqahId`; payload share diperbaiki ke bentuk `isValidCheckIn` (halaqahId/userId/insight/insightType/createdAt). `allow list: if false` → halaqah tidak bisa di-query, jadi ID harus dari halaman pembawa.
6. **Medium — audit T047 belum terikat git**: semua `commit_sha` null. Fix: tambah entri `implement` dengan `commit_sha` commit T047 (0d27914) agar `--verify-git` mengikat.
7. **Rules**: `isValidPact` `hasOnly` + `createdAt` (auto serverTimestamp dari generic create) agar create pact lolos.

## Not done / dokumentasi

- Modul lain (mentorship, competence-tree, vitacheck, public-articles, nusa-firestore-articles) masih pakai default-app pattern — follow-up terpisah (di luar scope temuan).
- Emulator Firestore & Vite build belum dijalankan (tool tak tersedia).

## Acceptance criteria

- [x] Pact timestamp dibuat saat send (marker `__serverTimestamps`).
- [x] Semua modul imbas pakai named app `vitanusa-public`.
- [x] Renderer pact menangani Firestore Timestamp.
- [x] Reactions merge mempertahankan reaksi anggota lain.
- [x] vitapath halaqahId diisi dari container; payload share valid.
- [x] isValidPact izinkan createdAt.
- [x] T047 audit terikat commit via implement entry.
- [x] node/rules/anti/multiplayer OK.

## Validasi & Outcome log

- node --check OK (6 file); rules balanced; anti 14/14; multiplayer 10/10.
- Backend suite penuh & emulator belum dijalankan (butuh CI Python 3.12 + firebase).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T048.jsonl` terverifikasi + terikat git.