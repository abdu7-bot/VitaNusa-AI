# IS007 — Qur'an & Dalil Explorer UI (M5)

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Priority:** P1
**Class:** `CODE + TEST + DOC`
**Dependency:** `IS001`, `IS002`, `IS003`, `IS004`, `IS005`, `IS006`
**Claimed at:** 2026-12-01T14:15:00Z
**Claimed files:** `quran.html`, `assets/js/modules/quran-explorer.js`, `vite.config.js`, `tests/quran-explorer.test.mjs`, `tasks/active/IS007-quran-dalil-explorer-ui.md`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik repository (otorisasi eksplisit pada sesi 2026-12-01T20:59:16+07:00: "selesai kan semua nya sekarang.pastikan tidak ada eror dan uji kemampuan nya.jangan sampai salah.kerjakan langsung di main.jangan berhenti sebelum pekerjaan nya beres")
**Date/time:** 2026-12-01T20:59:16+07:00
**Approved files/objective:**
- `quran.html`
- `assets/js/modules/quran-explorer.js`
- `vite.config.js` (hanya menambah entri `quran: resolve(__dirname, 'quran.html')` pada `rollupOptions.input` dan proxy `/islamic` untuk dev server)
- `tests/quran-explorer.test.mjs`
- `tasks/active/IS007-quran-dalil-explorer-ui.md`
Objective: Membangun antarmuka *Qur'an & Dalil Explorer* (`quran.html` + `assets/js/modules/quran-explorer.js`) dengan 3 tab (Al-Qur'an & Analisa Per Kata/Akar Kata, Pencarian Terjemahan FTS5, Hadits Shahih Bukhari/Muslim), rendering DOM aman tanpa `innerHTML`/`insertAdjacentHTML`/`document.write`, dan atribusi sumber resmi lengkap.

---

## Acceptance criteria

- [x] `quran.html` terdaftar di `vite.config.js` (`rollupOptions.input`) dan dev proxy meneruskan `/islamic` ke backend tanpa mengubah halaman utama `index.html`, `nusa-chat.js`, atau modul lain.
- [x] UI mendukung 3 tab terpisah: (1) Al-Qur'an & Analisa Per Kata (klik kata menampilkan Akar Kata/*Judhur*, Lemma, POS, Morfologi/*Sharf*, Sintaksis/*I'rab*, serta pencarian lintas ayat per akar kata), (2) Pencarian Ayat FTS5, dan (3) Hadits Shahih Bukhari & Muslim dengan badge derajat.
- [x] Seluruh rendering DOM memakai `createElement` / `textContent` (nol penggunaan sink injeksi HTML / `document.write`) dan menampilkan catatan amanah + atribusi Tanzil, Kemenag RI, Quranic Arabic Corpus (`http://corpus.quran.com`), dan Hadits Shahih.
- [x] `node --test tests/quran-explorer.test.mjs`, `node --check assets/js/modules/quran-explorer.js`, `npm run test:admin-knowledge-scroll`, serta reviewer independen terpisah (`PASS`); catatan: `vite build` di `npm run check` tidak dapat dijalankan karena `vite` / `node_modules` tidak terpasang di host.
- [x] Commit tunggal dengan task ID `IS007` tercatat pada `main`.

---

## Validasi & Outcome log

- `node --test tests/quran-explorer.test.mjs`: 3/3 tests passed (`URL builders enforce bounds and encode query parameters safely`, `formatters and error extraction produce clear safe Indonesian messages`, `quran.html and quran-explorer.js never use unsafe HTML injection sinks`).
- `node --check assets/js/modules/quran-explorer.js` & `node --check vite.config.js`: exited 0.
- `npm run test:admin-knowledge-scroll`: 6/6 tests passed (regresi UI admin tetap hijau).
- `npm run check` (`vite build && npm run test:admin-knowledge-scroll`): gagal pada `vite build` dengan `sh: 1: vite: not found` karena direktori `node_modules` tidak terpasang pada host ini (tidak ada paket npm yang dimodifikasi dan `node_modules` tidak di-gitignore).
- Pemeriksaan Unicode & whitespace: `check_agent_governance.py`, `check_suspicious_unicode.py`, `find_suspicious_characters` pada seluruh file untracked (`quran.html`, `assets/js/modules/quran-explorer.js`, `tests/quran-explorer.test.mjs`), dan `git diff --check` lulus tanpa temuan.
- Reviewer independen (`531d228d`, `research`): **`PASS`** (zero `HIGH`/`MEDIUM` findings; zero unsafe DOM sinks terverifikasi). Status `DONE` untuk commit di `main`.
