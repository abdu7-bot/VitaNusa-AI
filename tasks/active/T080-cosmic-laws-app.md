# T080 — Integrasikan hukum alam/pola (sunnatullah) ke aplikasi

**Priority:** P2
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T079
**Owner:** Kilo
**Claimed at:** 2026-12-03T01:41:00Z
**Claimed files:** `tasks/active/T080-cosmic-laws-app.md`, `assets/js/modules/cosmic-laws.js`, `assets/js/main.js`, `tasks/audit/T080.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-03T01:40:00Z
**Approval basis:** Permintaan integrasi hukum/pola Al-Qur'an ke aplikasi.
**Approved files/objective:** Modul cosmic-laws + wiring main.js.

---

## Objective

Mengintegrasikan dataset **hukum alam/pola (sunnatullah)** ke aplikasi sebagai modul browsable:

- `assets/js/modules/cosmic-laws.js`: panel self-contained (tombol "🌌 Hukum Alam") menampilkan 7 pola kosmik (ayat, klaim, status sains, teknologi terkait) + disclaimer.
- Wiring `initCosmicLaws` di `main.js`.
- Non-intrusif, tanpa mengubah HTML/layout/service worker terlindungi.

## Batas jujur (tidak diintegrasikan)

- "Seluruh hukum" Al-Qur'an (fiqih/fatwa) **tidak** diintegrasikan — proyek melarang klaim fatwa; itu ranah ulama.
- Ayat = fakta tekstual; "selaras sains" = interpretasi; narasi penindasan = tidak dimasukkan.

## Acceptance criteria

- [x] Modul + wiring; 7 pola tampil.
- [x] Disclaimer tegas.
- [x] node/anti OK.

## Validasi & Outcome log

- node --check modul & main OK; anti 14/14.
- Emulator/Vite belum dijalankan (tool tak tersedia).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T080.jsonl` terverifikasi + terikat git.