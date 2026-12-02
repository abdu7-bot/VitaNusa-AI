# T068 — Tadabbur Malam: permanenkan versi sehat (anti dobel-render, reduced-motion, napas 4-7-8)

**Priority:** P2
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T067
**Owner:** Kilo
**Claimed at:** 2026-12-02T18:03:00Z
**Claimed files:** `tasks/active/T068-tadabbur-permanen.md`, `assets/js/modules/tadabbur-malam.js`, `tasks/audit/T068.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T18:02:00Z
**Approval basis:** Permintaan "permanenkan" — dipilih versi sehat (tanpa dark pattern).
**Approved files/objective:** Perkuat modul tadabbur-malam.js.

---

## Objective

Mem permanenkan pengingat Tadabbur Malam sebagai pengalaman yang andal, konsisten, dan menenangkan — tanpa manipulasi (anti dark pattern):

1. **Anti dobel-render**: `renderedKey` (tanggal malam) mencegah kartu dibuat ulang tiap `tick` bila sudah tampil.
2. **Hormati `prefers-reduced-motion`**: transisi & animasi orb dinonaktifkan bila pengguna meminta reduce; tetap tampil teks.
3. **Fokus & non-intrusif**: kartu non-modal, tidak mencuri fokus, dismiss per malam via localStorage.
4. **Napas 4-7-8 terpandu** (etis, opsional, bisa dilewati): 3 ronde (tarik 4s / tahan 7s / hembus 8s) dengan orb yang membesar/mengecil; tombol "Mulai"; di-cancel bila kartu ditutup.

## Not done / dokumentasi

- Tidak memakai Notification API / service worker (menghindari area terlindungi & izin).
- Tidak ada trik kompulsif/hipnotis; hanya ketenangan yang imersif dan sukarela.

## Acceptance criteria

- [x] Tidak dobel-render; deterministik per malam.
- [x] Reduced-motion dihormati.
- [x] Napas 4-7-8 opsional & bisa dibatalkan.
- [x] node/anti OK.

## Validasi & Outcome log

- node --check OK; anti 14/14.
- Emulator/Vite belum dijalankan (tool tak tersedia).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T068.jsonl` terverifikasi + terikat git.