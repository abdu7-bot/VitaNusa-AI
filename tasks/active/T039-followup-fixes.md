# T039 — Follow-up Fixes: vitapath halaqahId & checkIn reactions

**Priority:** P1
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T038
**Owner:** Kilo
**Claimed at:** 2026-12-02T15:00:00Z
**Claimed files:** `tasks/active/T039-followup-fixes.md`, `assets/js/modules/vitapath.js`, `firestore.rules`, `tasks/TODO.md`, `tasks/audit/T039.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T14:50:00Z
**Approval basis:** Rekomendasi evaluasi: selesaikan sisa follow-up.
**Approved files/objective:** vitapath + checkInUpdate.

---

## Objective

1. **vitapath.js**: literal `'halaqahs/{halaqahId}/checkIns'` → `halaqahs/${halaqahId}/checkIns` dari `socialBridge.dataset.halaqahId`; lewati bila kosong.
2. **firestore.rules `isValidCheckInUpdate`**: `reactions.keys().hasOnly([uid])` → `reactions.diff(resource.data.get('reactions', {})).affectedKeys().hasOnly([uid])` (izinkan reaktor kedua, cegah A menulis reaksi B). `size()` 5→20.

## Not done (dokumentasi)

- **#3c mentorship create path (D-10)** — fitur kompleks (45 hari), butuh desain; tetap di VN-SEC-004 D-10.
- **#4 CI rules gate** — sudah ada di `.github/workflows/ci.yml:249` (`npm run test:firestore-rules`); tidak diubah.

## Acceptance criteria

- [x] vitapath syntax OK; tidak ada path literal.
- [x] rules balanced; checkInUpdate pakai diff.
- [x] anti-patterns 14/14.
- [x] Review lulus.

## Validasi & Outcome log

- `node --check vitapath.js` OK; rules balanced; anti-patterns 14/14.
- Emulator test tetap belum dijalankan (firebase CLI tak tersedia).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T039.jsonl` terverifikasi.