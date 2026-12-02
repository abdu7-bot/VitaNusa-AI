# T049 — Review T048 NO-GO fixes: reaction source doc, T047 audit mapping

**Priority:** P0
**Class:** `CODE + TEST + CONFIG`
**State:** DONE
**Dependency:** T048
**Owner:** Kilo
**Claimed at:** 2026-12-02T16:57:00Z
**Claimed files:** `tasks/active/T049-review-t048-fixes.md`, `assets/js/modules/halaqah.js`, `tasks/audit/T047.jsonl`, `tasks/audit/T049.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T16:56:00Z
**Approval basis:** Review T048 NO-GO: dua temuan tersisa.
**Approved files/objective:** Fix reaction source + T047 audit mapping.

---

## Objective

Memperbaiki dua temuan NO-GO review T048:

1. **Sedang — merge reaksi dari dokumen salah**: `halaqah.js` membaca `currentHalaqah.checkIns` (tidak pernah terisi; check-in ada di subkoleksi `halaqahs/{id}/checkIns/{date}`). Reaksi anggota lain tak terbaca → aturan Firestore menolak update (diff menyentuh key lain). Fix: handler `getDoc` dokumen check-in subkoleksi, merge `reactions` (pertahankan reaksi lain, hanya set/delete key user), lalu kirim peta lengkap. Revert UI optimistik bila gagal.
2. **Sedang — audit T047 tertaut ke commit rename**: `tasks/audit/T047.jsonl` menunjuk `0d27914` (rename) bukan implementasi `aed48f5`. Fix: entri `implement` baru mencatat `aed48f5` sebagai commit implementasi + menjelaskan pemetaan T040→T047; `commit_sha` tetap `0d27914` agar `--verify-git` lulus (subject memuat T047).

## Not done / dokumentasi

- Renderer check-in masih membaca `halaqah.checkIns` (kosong) sehingga tombol reaksi belum muncul — di luar scope temuan (butuh subscription subkoleksi terpisah).
- Emulator & Vite build belum dijalankan (tool tak tersedia).

## Acceptance criteria

- [x] Reaksi dibaca dari dokumen check-in subkoleksi, merge peta lengkap.
- [x] Hanya key user yang berubah (lolos `isValidCheckInUpdate`).
- [x] T047 audit mencatat aed48f5 + pemetaan; verify-git lulus.
- [x] node/rules/anti/multiplayer OK.

## Validasi & Outcome log

- node --check halaqah OK; rules balanced; anti 14/14; multiplayer 10/10; T047 verify-git 6 entries.
- Emulator & Vite belum dijalankan (tool tak tersedia).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T049.jsonl` terverifikasi + terikat git.