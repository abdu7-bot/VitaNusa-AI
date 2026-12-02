# T067 — Tadabbur Malam reminder (night → morning)

**Priority:** P2
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T059
**Owner:** Kilo
**Claimed at:** 2026-12-02T17:56:00Z
**Claimed files:** `tasks/active/T067-tadabbur-malam.md`, `assets/js/modules/tadabbur-malam.js`, `assets/js/main.js`, `tasks/audit/T067.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T17:55:00Z
**Approval basis:** Permintaan integrasi tadabbur malam + pengingat malam→pagi.
**Approved files/objective:** Modul baru + wiring main.js (klaim eksplisit main.js).

---

## Objective

Menambahkan pengingat "Tadabbur Malam" yang tampil otomatis pada rentang malam (18:00–06:00) dan hilang saat pagi, dengan konten refleksi ayat yang berganti tiap malam (deterministik per tanggal).

## Implementation

- `assets/js/modules/tadabbur-malam.js`: modul mandiri.
  - Jendela malam 18:00–06:00; `tick()` tiap 60 dtk + `visibilitychange`.
  - Kartu mengapung (inject ke `document.body`, tanpa ubah HTML/layout terlindungi).
  - 4 refleksi (Al-Isra 17:79, Az-Zumar 39:42, Al-Insyirah 94:5-6, Al-Baqarah 2:286); dipilih deterministik per hari.
  - Dismiss per malam via localStorage; style di-inject sekali (prefix kelas `tadabbur-malam-`).
  - Disclaimer edukatif (bukan fatwa).
- `assets/js/main.js`: import + entri modul `['Tadabbur Malam', initTadabburMalam]`.

## Not done / dokumentasi

- Tidak memakai Notification API / service worker (menghindari area terlindungi & izin).
- Konten statis di modul (bukan dari backend).

## Acceptance criteria

- [x] Kartu muncul 18:00–06:00, hilang pagi.
- [x] Konten berganti tiap malam.
- [x] Dismiss per malam.
- [x] node/anti OK.

## Validasi & Outcome log

- node --check modul & main OK; anti 14/14.
- Emulator/Vite belum dijalankan (tool tak tersedia).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T067.jsonl` terverifikasi + terikat git.