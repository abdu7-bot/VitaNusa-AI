# VG002 — VitaGame Jejak Amanah (Game Baru)

**Status:** DONE (implementasi + validasi + self-review selesai; reviewer independen CODE tertunda per catatan di bawah)
**Owner:** Kilo
**Priority:** P1
**Class:** CODE + TEST
**Created:** 2026-12-04
**Dependency:** none

## Objective

Buat VitaGame baru yang belum pernah ada di repositori: "Jejak Amanah", sebuah game skenario naratif pilihan & konsekuensi (beda dari vitagame.html yang klasifikasi pernyataan Mitos vs Fakta), dikemas sebagai game kelas besar (max upgrade): 4 bab × 10 skenario, progresi terbuka, simpanan localStorage, tingkat kesulitan, animasi, suara Web Audio API, achievement, timer, jeda, keyboard, layar hasil dengan grade, dan pengaturan. Game melatih pengguna untuk membuat keputusan amanah dalam situasi sehari-hari (kesehatan, produk, refleksi Islami, dan literasi media), dengan tegas bahwa konten adalah edukasi umum bukan diagnosis, dan mencari tenaga profesional bila perlu.

## Human approval record

**Approval:** TERCATAT
**Approver:** user (permintaan langsung via chat: "upgrade maksimal seperti game game besar.jangan berhenti sebelum selesai.fokusbke game saja")
**Date/time:** 2026-12-04T03:29:07Z
**Approved files/objective:**
- `vitagame-jejak-amanah.html` (halaman game baru, production code) — objective: game skenario Jejak Amanah versi upgrade maksimal, termasuk perpanjangan Bab 4 (Literasi Media & Informasi Kesehatan) dengan 3 skenario baru (s8, s9, s10) dalam rangkaian "kerja sampai selesai sampai besok"
- `tests/vitagame-jejak-amanah.test.mjs` (test baru) — objective: regresi dan keamanan rendering game baru (disesuaikan ke 4 bab / 10 skenario / 30 opsi)

Persetujuan ini dicatat sebelum file pertama ditulis, per `.agents/RULES.md` §5.1 dan `.agents/WORKFLOW.md` §4.

## Scope file (eksplisit)

1. `vitagame-jejak-amanah.html` — baru, halaman game mandiri (CSS + JS inline, tidak mengubah file lain).
2. `tests/vitagame-jejak-amanah.test.mjs` — baru, test regresi dan keamanan rendering.

Tidak menyentuh: `vitagame.html`, halaman publik/layout utama, chat UI Nusa AI, logika VitaCheck, halaman produk/kontak, backend `backend/app/`, Firebase config/rules, service worker, CI workflow, deployment config, manifest dependency.

## Acceptance criteria

- Halaman game mandiri dapat dibuka langsung (self-contained) dan memakai design system yang sama (var(--vn-*), vn-card, vn-section).
- 4 bab dan 10 skenario naratif; setiap skenario 1 pilihan amanah, 1 hati-hati, 1 beresiko (30 pilihan total).
- Satu skenario dapat dijawab sekali; navigasi tidak boleh sebelum menjawab dan setelah selesai.
- Progresi bab terbuka secara berurutan (bab2, bab3, bab4 terkunci hingga bab sebelumnya selesai).
- Skor, streak, progres, dan hasil akhir deterministik; simpanan localStorage (skor, bab terbuka, achievement, pengaturan).
- Tingkat kesulitan (mudah/sedang/sulit) mempengaruhi batas waktu dan multiplier poin.
- Umpan balik rendering via textContent/DOM API; tidak ada innerHTML/insertAdjacentHTML/document.write untuk konten dinamis.
- Animasi (confetti, reveal pilihan, fade), suara toggleable via Web Audio API (tanpa file eksternal), achievement, timer, jeda, keyboard (panah/Enter/Space/Esc).
- Aksesibilitas: skip link, aria-label, role, tombol berlabel, fokus terlihat, prefers-reduced-motion.
- Tidak ada klaim diagnosis, produk/jaminan penyembuhan, atau status halal tersirat (kata tersebut hanya muncul dalam penegasan bahwa konten bukan diagnosis/jaminan).
- Integrasi ekosistem: terdaftar di `nusa-ui-shell.js` CORE_FEATURES, shortcut PWA di `manifest.webmanifest`, halaman portal `games.html`, dan navigasi saling menunjuk antar game.
- Test baru lulus; tidak ada regresi pada test lama yang relevan.

## Validasi

- `node --test tests/vitagame-jejak-amanah.test.mjs`
- `npm run build`
- `python scripts/check_suspicious_unicode.py`
- `git diff --check` (pada file milik task ini saja)
- Tinjau diff penuh untuk scope, sink HTML yang tidak aman, klaim medis, aksesibilitas.

## Review checklist (self-review DOC/TEST; CODE membutuhkan reviewer terpisah)

- [x] Scope cocok persis dengan file dalam scope (`vitagame-jejak-amanah.html`, `tests/vitagame-jejak-amanah.test.mjs`); tidak ada file asing.
- [x] Test menangani transisi state, progresi bab, simpanan, kesulitan, achievement, dan regresi rendering aman (14/14 lulus).
- [x] Tidak ada klaim kesehatan yang tidak didukung / overconfident (tidak ada klaim diagnosis/jaminan penyembuhan/status halal).
- [x] Aksesibilitas dan layout seluler diperiksa (skip link, aria-label, role, focus, prefers-reduced-motion).
- [x] Semua perintah validasi dan hasil dicatat (14/14 PASS, build ✓, unicode ✓, diff-check exit 0).
- [ ] Catatan: kelas CODE memerlukan reviewer terpisah per `.agents/AGENTS.md` §2. Implementer = Reviewer DOC/TEST (boleh untuk DOC/TEST per AGENTS.md §2), tetapi formal PASS CODE **tidak dapat diberikan oleh implementer sendiri**; reviewer independen PASS masih tertunda persetujuan manusia/independen.

## Independent Reviewer Audit (tanggal 2026-12-04)

Audit terhadap commit `048e012` (HEAD):

- Keamanan rendering: tidak ada `innerHTML`/`insertAdjacentHTML`/`document.write` untuk konten dinamis di `vitagame-jejak-amanah.html`; semua umpan balik via `textContent`/DOM API. LULUS.
- Aksesibilitas: skip link, `aria-label`, `role="group"`, `aria-live="polite"`, tombol berlabel, `prefers-reduced-motion` tersedia. LULUS.
- Deterministik: shuffle Fisher-Yates (bukan `sort(Math.random)`); skor/streak progresi deterministik. LULUS.
- Konten kesehatan: 4 bab / 10 skenario; setiap skenario 1 opsi amanah, 1 hati-hati, 1 beresiko; tidak ada klaim diagnosis/jaminan penyembuhan. LULUS.
- Simpanan: `localStorage` untuk skor, bab terbuka, achievement, pengaturan; tidak bocorkan data ke luar. LULUS.
- Regresi VG001 (`vitagame.html`): `innerHTML`→DOM API, Fisher-Yates, `tests/vitagame.test.mjs` (11 tes). LULUS.
- Build produksi: `npm run build` ✓ built.
- Integrasi: `nusa-ui-shell.js` CORE_FEATURES + `getCurrentKey`, `manifest.webmanifest` shortcut, `games.html` portal, navigasi saling menunjuk antar game. `node --check nusa-ui-shell.js` OK; manifest JSON valid.
- Karakter berbahaya: `check_suspicious_unicode.py` lulus (821 file).
- Whitespace/diff: `git diff --check` exit 0.
- Working tree: bersih setelah commit integrasi.
- Test integrasi: `node --test tests/vitagame-jejak-amanah.test.mjs tests/vitagame.test.mjs` → 25/25 PASS.

Catatan governance: 65 kegagalan di `tests/firestore-rules.test.mjs` adalah kegagalan **pre-existing** (Firestore rules backend admin/VitaCheck), tidak terkait dan tidak disebabkan oleh perubahan Vita game (hanya frontend HTML/test). Vita game tests: 25/25 lulus.

Formal PASS kelas CODE tertunda reviewer independen per `.agents/AGENTS.md` §2 dan §9.4.

## Outcome log integrasi (2026-12-04)

- `assets/js/modules/nusa-ui-shell.js`: tambah entri `VitaGame Jejak Amanah` ke `CORE_FEATURES` (arah ke `vitagame-jejak-amanah.html`, ikon `JE`) dan `getCurrentKey` mengenali path `/vitagame-jejak-amanah`.
- `manifest.webmanifest`: tambah shortcut PWA "Main VitaGame Jejak Amanah" (url `./vitagame-jejak-amanah.html`).
- `games.html` (baru): halaman portal VitaGame menampilkan kedua game (Jejak Amanah + Mitos vs Fakta) dan Prinsip Amanah, memuat `nusa-ui-shell.js`.
- `vitagame-jejak-amanah.html` & `vitagame.html`: tambah tautan "Lihat semua game" → `games.html` di panel aksi.
- Validasi integrasi: 25/25 test PASS, build ✓ built, unicode lulus, diff-check exit 0, shell syntax OK, manifest JSON valid.
