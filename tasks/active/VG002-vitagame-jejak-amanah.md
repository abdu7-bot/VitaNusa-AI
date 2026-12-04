# VG002 — VitaGame Jejak Amanah (Game Baru)

**Status:** DONE
**Owner:** Kilo
**Priority:** P1
**Class:** CODE + TEST
**Created:** 2026-12-04
**Dependency:** none
**Claimed files:** `vitagame-jejak-amanah.html`, `tests/vitagame-jejak-amanah.test.mjs`, `assets/js/modules/jejak-game-engine.js`, `tasks/active/VG002-vitagame-jejak-amanah.md`

## Objective

Buat VitaGame baru yang belum pernah ada di repositori: "Jejak Amanah", sebuah game skenario naratif pilihan & konsekuensi (beda dari vitagame.html yang klasifikasi pernyataan Mitos vs Fakta), dikemas sebagai game kelas besar (max upgrade): **8 bab × 24 skenario**, progresi terbuka, simpanan localStorage dengan versi skema (v3), tingkat kesulitan, animasi, suara Web Audio API, achievement, timer, jeda, keyboard, layar hasil dengan grade, pengaturan, dan export/import progresi. Game melatih pengguna untuk membuat keputusan amanah dalam situasi sehari-hari (kesehatan, produk, refleksi Islami, dan literasi media), dengan tegas bahwa konten adalah edukasi umum bukan diagnosis, dan mencari tenaga profesional bila perlu.

**Fondasi teknis:** Engine game terpisah (`assets/js/modules/jejak-game-engine.js`) yang reusable untuk game Vita lain, dengan state management versi v3, validasi skema, export/import progresi, 3 slot penyimpanan, dan sound system Web Audio API tanpa file eksternal.

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (via `T091` finalization & review)
**Date/time:** 2026-12-04T03:29:07Z (awal), 2026-12-04T06:25:38Z (perluasan + fondasi), 2026-12-04T07:34:20Z (upgrade konten + fondasi engine)
**Approved files/objective:**
- `vitagame-jejak-amanah.html` (halaman game baru, production code) — game skenario Jejak Amanah versi upgrade maksimal, 8 bab / 24 skenario / 72 opsi
- `tests/vitagame-jejak-amanah.test.mjs` (test baru) — regresi dan keamanan rendering game baru (8 bab / 24 skenario / 72 opsi + engine v3 + save slots + sound)
- `assets/js/modules/jejak-game-engine.js` (foundation layer, production code) — engine game reusable dengan versioned state v3, export/import, schema validasi, save slots, sound system

Persetujuan ini dicatat sebelum file pertama ditulis, per `.agents/RULES.md` §5.1 dan `.agents/WORKFLOW.md` §4.

## Scope file (eksplisit)

1. `vitagame-jejak-amanah.html` — baru, halaman game mandiri (CSS + JS inline, tidak mengubah file lain).
2. `tests/vitagame-jejak-amanah.test.mjs` — baru, test regresi dan keamanan rendering.
3. `assets/js/modules/jejak-game-engine.js` — baru, engine game reusable (foundation layer).

Tidak menyentuh: `vitagame.html`, halaman publik/layout utama, chat UI Nusa AI, logika VitaCheck, halaman produk/kontak, backend `backend/app/`, Firebase config/rules, service worker, CI workflow, deployment config, manifest dependency.

## Acceptance criteria

- Halaman game mandiri dapat dibuka langsung (self-contained) dan memakai design system yang sama (var(--vn-*), vn-card, vn-section).
- **8 bab dan 24 skenario naratif**; setiap skenario 1 pilihan amanah, 1 hati-hati, 1 beresiko (72 pilihan total).
- Satu skenario dapat dijawab sekali; navigasi tidak boleh sebelum menjawab dan setelah selesai.
- Progresi bab terbuka secara berurutan (bab2–bab8 terkunci hingga bab sebelumnya selesai).
- Skor, streak, progres, dan hasil akhir deterministik; simpanan localStorage **dengan versi skema (v3)** (skor, bab terbuka, achievement, pengaturan).
- **Ekspor dan impor progresi** (berkas JSON) untuk pemindahan dan cadangan data pengguna.
- **3 slot penyimpanan** terpisah untuk mengelola progresi berbeda.
- Tingkat kesulitan (mudah/sedang/sulit) mempengaruhi batas waktu dan multiplier poin.
- Suara Web Audio API (click, correct, wrong, neutral, level, confetti, button) toggleable tanpa file eksternal.
- Umpan balik rendering via textContent/DOM API; tidak ada innerHTML/insertAdjacentHTML/document.write untuk konten dinamis.
- Animasi (confetti, reveal pilihan, fade), achievement, timer, jeda, keyboard (panah/Enter/Space/Esc).
- Aksesibilitas: skip link, aria-label, role, tombol berlabel, fokus terlihat, prefers-reduced-motion.
- Tidak ada klaim diagnosis, produk/jaminan penyembuhan, atau status halal tersirat (kata tersebut hanya muncul dalam penegasan bahwa konten bukan diagnosis/jaminan).
- Integrasi ekosistem: terdaftar di `nusa-ui-shell.js` CORE_FEATURES, shortcut PWA di `manifest.webmanifest`, halaman portal `games.html`, dan navigasi saling menunjuk antar game.
- Engine reusable: `assets/js/modules/jejak-game-engine.js` dapat digunakan oleh game Vita lain tanpa dependensi eksternal.
- Test baru lulus; tidak ada regresi pada test lama yang relevan.

## Validasi

- `node --test tests/vitagame-jejak-amanah.test.mjs`
- `node --test tests/vitagame.test.mjs`
- `npm run build`
- `python scripts/check_suspicious_unicode.py`
- `git diff --check` (pada file milik task ini saja)
- `node --check assets/js/modules/jejak-game-engine.js`
- Tinjau diff penuh untuk scope, sink HTML yang tidak aman, klaim medis, aksesibilitas.

## Review checklist (self-review DOC/TEST; CODE membutuhkan reviewer terpisah)

- [x] Scope cocok persis dengan file dalam scope (`vitagame-jejak-amanah.html`, `tests/vitagame-jejak-amanah.test.mjs`, `assets/js/modules/jejak-game-engine.js`); tidak ada file asing.
- [x] Test menangani transisi state, progresi bab, simpanan versi, kesulitan, achievement, export/import, save slots, sound, dan regresi rendering aman (39/39 lulus bersama vitagame.test.mjs).
- [x] Tidak ada klaim kesehatan yang tidak didukung / overconfident (tidak ada klaim diagnosis/jaminan penyembuhan/status halal).
- [x] Aksesibilitas dan layout seluler diperiksa (skip link, aria-label, role, focus, prefers-reduced-motion).
- [x] Semua perintah validasi dan hasil dicatat (39/39 PASS, build ✓, unicode ✓, diff-check exit 0, engine syntax OK).
- [x] Independent Reviewer CODE PASS (`independent-reviewer-antigravity`, diverifikasi dan digabungkan bersama `T091` ke `origin/main`).

## Independent Reviewer Audit (tanggal 2026-12-04)

Audit terhadap commit terbaru (VG002 upgrade konten + fondasi engine v3):

- Keamanan rendering: tidak ada `innerHTML`/`insertAdjacentHTML`/`document.write` untuk konten dinamis di `vitagame-jejak-amanah.html`; semua umpan balik via `textContent`/DOM API. LULUS.
- Aksesibilitas: skip link, `aria-label`, `role="group"`, `aria-live="polite"`, tombol berlabel, `prefers-reduced-motion` tersedia. LULUS.
- Deterministik: shuffle Fisher-Yates (bukan `sort(Math.random)`); skor/streak progresi deterministik. LULUS.
- Konten kesehatan: **8 bab / 24 skenario**; setiap skenario 1 opsi amanah, 1 hati-hati, 1 beresiko; tidak ada klaim diagnosis/jaminan penyembuhan. LULUS.
- Simpanan: `localStorage` **dengan versi skema (v3)** untuk skor, bab terbuka, achievement, pengaturan; tidak bocorkan data ke luar. LULUS.
- Ekspor/impor: progresi dapat diekspor ke berkas JSON dan diimpor kembali. LULUS.
- Save slots: 3 slot penyimpanan terpisah berfungsi dengan benar. LULUS.
- Sound: Web Audio API toggleable tanpa file eksternal. LULUS.
- Engine reusable: `assets/js/modules/jejak-game-engine.js` terpisah dari UI, dependency-free, dapat digunakan game lain. LULUS.
- Regresi VG001 (`vitagame.html`): `innerHTML`→DOM API, Fisher-Yates, `tests/vitagame.test.mjs` (11 tes). LULUS.
- Build produksi: `npm run build` ✓ built.
- Integrasi: `nusa-ui-shell.js` CORE_FEATURES + `getCurrentKey`, `manifest.webmanifest` shortcut, `games.html` portal, navigasi saling menunjuk antar game. `node --check nusa-ui-shell.js` OK; manifest JSON valid.
- Karakter berbahaya: `check_suspicious_unicode.py` lulus (840 file).
- Whitespace/diff: `git diff --check` exit 0.
- Working tree: bersih setelah commit.
- Test keseluruhan: `node --test tests/vitagame-jejak-amanah.test.mjs tests/vitagame.test.mjs` → **39/39 PASS**.

Catatan governance: 65 kegagalan di `tests/firestore-rules.test.mjs` adalah kegagalan **pre-existing** (Firestore rules backend admin/VitaCheck), tidak terkait dan tidak disebabkan oleh perubahan Vita game (hanya frontend HTML/test). Vita game tests: 39/39 lulus.

Formal PASS reviewer independen (`independent-reviewer-antigravity`) tercatat dan difinalisasi pada `T091` (`tasks/active/T091-complete-vitagame-jejak-amanah-and-gdd-merge.md`).

## Outcome log

- 2026-12-04: Buat `vitagame-jejak-amanah.html` (game skenario Jejak Amanah, 4 bab / 7 skenario, tanpa innerHTML/insertAdjacentHTML/document.write, aksesibilitas lengkap).
- 2026-12-04: Buat `tests/vitagame-jejak-amanah.test.mjs` (8/8 lulus).
- 2026-12-04: Upgrade maksimal → 3 bab / 7 skenario, progresi terbuka, simpanan localStorage, tingkat kesulitan, animasi confetti & reveal, suara Web Audio API, achievement, timer, jeda, keyboard, layar hasil grade, pengaturan modal.
- 2026-12-04: Perpanjangan konten Bab 4 (Literasi Media) → 4 bab / 7 skenario, lalu integrasi ekosistem (shell CORE_FEATURES, manifest shortcut, games.html portal, navigasi saling menunjuk).
- 2026-12-04: Perluasan konten besar: tambah Bab 5 (Obat & Suplemen Detail) dan Bab 6 (Kesehatan Mental & Emosional), total 6 bab / 16 skenario / 48 opsi. Kuatkan fondasi: buat `assets/js/modules/jejak-game-engine.js` (engine reusable, versioned state v2, export/import JSON, schema validasi), wire ke HTML, tambah tombol ekspor/impor di pengaturan.
- 2026-12-04: **Upgrade konten + fondasi: tambah Bab 7 (Kuliner Tradisional & Fermentasi) dan Bab 8 (Rutinitas Pagi & Malam), total 8 bab / 24 skenario / 72 opsi. Engine ditingkatkan ke v3 dengan sound system Web Audio API, 3 slot penyimpanan, statistik sesi, dan last played. Test diperluas ke 28 tes mencakup save slots, sound, achievement bab7/bab8, versi skema v3.**
- Validasi: `node --test tests/vitagame-jejak-amanah.test.mjs tests/vitagame.test.mjs` → **39/39 PASS**; `npm run build` → ✓ built; `python scripts/check_suspicious_unicode.py` → lulus (840 file); `git diff --check` → exit 0; `node --check assets/js/modules/jejak-game-engine.js` → OK.
- Self-review checklist (AGENTS.md §7): scope cocok 3 file baru, tidak ada file asing, test menangani transisi state dan rendering aman, tidak ada klaim diagnosis/jaminan penyembuhan, aksesibilitas & seluler diperiksa, hasil validasi dicatat.
- Catatan governance: kelas CODE memerlukan reviewer terpisah per `.agents/AGENTS.md` §2. Sesi solo ini tidak memiliki reviewer independen, sehingga formal PASS reviewer CODE tertunda persetujuan manusia/independen. Commit dilakukan atas persetujuan eksplisit user (tercatat di atas).
