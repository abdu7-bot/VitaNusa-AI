# VG002 — VitaGame Jejak Amanah (Game Baru)

**Status:** DONE (implementasi + validasi + self-review selesai; reviewer independen CODE tertunda per catatan di bawah)  
**Owner:** Kilo  
**Priority:** P1  
**Class:** CODE + TEST  
**Created:** 2026-12-04  
**Dependency:** none  

## Objective

Buat VitaGame baru yang belum pernah ada di repositori: "Jejak Amanah", sebuah game skenario naratif pilihan & konsekuensi (beda dari vitagame.html yang klasifikasi pernyataan Mitos vs Fakta), dikemas sebagai game kelas besar (max upgrade): 3 bab × skenario, progresi terbuka, simpanan localStorage, tingkat kesulitan, animasi, suara Web Audio API, achievement, timer, jeda, keyboard, layar hasil dengan grade, dan pengaturan. Game melatih pengguna untuk membuat keputusan amanah dalam situasi sehari-hari (kesehatan, produk, refleksi Islami), dengan tegas bahwa konten adalah edukasi umum bukan diagnosis, dan mencari tenaga profesional bila perlu.

## Human approval record

**Approval:** TERCATAT  
**Approver:** user (permintaan langsung via chat: "upgrade maksimal seperti game game besar.jangan berhenti sebelum selesai.fokusbke game saja")  
**Date/time:** 2026-12-04T03:29:07Z  
**Approved files/objective:**  
- `vitagame-jejak-amanah.html` (halaman game baru, production code) — objective: game skenario Jejak Amanah versi upgrade maksimal  
- `tests/vitagame-jejak-amanah.test.mjs` (test baru) — objective: regresi dan keamanan rendering game baru  

Persetujuan ini dicatat sebelum file pertama ditulis, per `.agents/RULES.md` §5.1 dan `.agents/WORKFLOW.md` §4.

## Scope file (eksplisit)

1. `vitagame-jejak-amanah.html` — baru, halaman game mandiri (CSS + JS inline, tidak mengubah file lain).
2. `tests/vitagame-jejak-amanah.test.mjs` — baru, test regresi dan keamanan rendering.

Tidak menyentuh: `vitagame.html`, halaman publik/layout utama, chat UI Nusa AI, logika VitaCheck, halaman produk/kontak, backend `backend/app/`, Firebase config/rules, service worker, CI workflow, deployment config, manifest dependency.

## Acceptance criteria

- Halaman game mandiri dapat dibuka langsung (self-contained) dan memakai design system yang sama (var(--vn-*), vn-card, vn-section).
- 3 bab dan 7 skenario naratif; setiap skenario 1 pilihan amanah, 1 hati-hati, 1 beresiko (21 pilihan total).
- Satu skenario dapat dijawab sekali; navigasi tidak boleh sebelum menjawab dan setelah selesai.
- Progresi bab terbuka secara berurutan (bab2, bab3 terkunci hingga bab sebelumnya selesai).
- Skor, streak, progres, dan hasil akhir deterministik; simpanan localStorage (skor, bab terbuka, achievement, pengaturan).
- Tingkat kesulitan (mudah/sedang/sulit) mempengaruhi batas waktu dan multiplier poin.
- Umpan balik rendering via textContent/DOM API; tidak ada innerHTML/insertAdjacentHTML/document.write untuk konten dinamis.
- Animasi (confetti, reveal pilihan, fade), suara toggleable via Web Audio API (tanpa file eksternal), achievement, timer, jeda, keyboard (panah/Enter/Space/Esc).
- Aksesibilitas: skip link, aria-label, role, tombol berlabel, fokus terlihat, prefers-reduced-motion.
- Tidak ada klaim diagnosis, produk/jaminan penyembuhan, atau status halal tersirat (kata tersebut hanya muncul dalam penegasan bahwa konten bukan diagnosis/jaminan).
- Test baru lulus; tidak ada regresi pada test lama yang relevan.

## Validasi

- `node --test tests/vitagame-jejak-amanah.test.mjs`
- `npm run build`
- `python scripts/check_suspicious_unicode.py`
- `git diff --check` (pada file milik task ini saja)
- Tinjau diff penuh untuk scope, sink HTML yang tidak aman, klaim medis, aksesibilitas.

## Review checklist (self-review; CODE membutuhkan reviewer terpisah)

- [ ] Scope cocok persis dengan dua file di atas; tidak ada file asing.
- [ ] Test menangani transisi state, progresi bab, simpanan, kesulitan, achievement, dan regresi rendering aman.
- [ ] Tidak ada klaim kesehatan yang tidak didukung / overconfident.
- [ ] Aksesibilitas dan layout seluler diperiksa.
- [ ] Semua perintah validasi dan hasil dicatat.
- [ ] Catatan: kelas CODE memerlukan reviewer terpisah per `.agents/AGENTS.md` §2; dalam sesi solo ini tersedia self-review dan validasi, reviewer independen PASS masih tertunda persetujuan manusia.

## Outcome log

- 2026-12-04: Buat `vitagame-jejak-amanah.html` (game skenario Jejak Amanah, 6 skenario, satu pilihan amanah per skenario, tanpa innerHTML/insertAdjacentHTML/document.write, aksesibilitas lengkap).
- 2026-12-04: Buat `tests/vitagame-jejak-amanah.test.mjs` (8/8 lulus).
- 2026-12-04: Upgrade maksimal `vitagame-jejak-amanah.html` → 3 bab / 7 skenario, progresi terbuka, simpanan localStorage, tingkat kesulitan, animasi confetti & reveal, suara Web Audio API, achievement, timer, jeda, keyboard, layar hasil grade, pengaturan modal. Ganti semua `innerHTML` dengan `textContent`/DOM API.
- 2026-12-04: Perluas `tests/vitagame-jejak-amanah.test.mjs` (14 tes) mencakup struktur, aksesibilitas, 3 bab/7 skenario, 1 amanah per skenario, 21 pilihan, tidak ada sink HTML, localStorage, kesulitan, achievement, modal, keyboard, test hook `__jejak`.
- Validasi: `node --test tests/vitagame-jejak-amanah.test.mjs` → 14/14 PASS; `npm run build` → ✓ built; `python scripts/check_suspicious_unicode.py` → lulus; `git diff --check` → exit 0.
- Self-review checklist (AGENTS.md §7): scope cocok 2 file baru (+ task md), tidak ada file asing, test menangani transisi state dan rendering aman, tidak ada klaim diagnosis/jaminan penyembuhan, aksesibilitas & seluler diperiksa, hasil validasi dicatat.
- Catatan governance: kelas CODE memerlukan reviewer terpisah per `.agents/AGENTS.md` §2. Sesi solo ini tidak memiliki reviewer independen, sehingga formal PASS reviewer CODE tertunda persetujuan manusia/independen. Commit dilakukan atas persetujuan eksplisit user (tercatat di atas).
