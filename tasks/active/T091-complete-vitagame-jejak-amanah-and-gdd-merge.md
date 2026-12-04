# T091 — Finalize VitaGame Jejak Amanah v3, Vite build entries, and Gut Quest GDD

**Priority:** P8
**Class:** `CODE + CONFIG + DOC + TEST`
**State:** DONE
**Dependency:** T090
**Owner:** Antigravity
**Claimed at:** 2026-12-04T18:46:00Z
**Claimed files:** `assets/js/modules/jejak-game-engine.js`, `vitagame-jejak-amanah.html`, `tests/vitagame-jejak-amanah.test.mjs`, `tasks/active/VG002-vitagame-jejak-amanah.md`, `docs/game-design/gut-quest-gdd.md`, `vite.config.js`, `tasks/active/T091-complete-vitagame-jejak-amanah-and-gdd-merge.md`, `tasks/audit/T091.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T18:42:58+07:00
**Approval basis:** Perintah eksplisit pemilik repository (`"silahkan cek pekerjaan di terminal yang di kerjakan oleh agen lain dan belum selesai.langsung selesaikan dan merge ke origin main."`) untuk menuntaskan pekerjaan `kilo` yang tertunda (`VG002` Jejak Amanah v3 8 bab / 24 skenario + GDD `docs/game-design/gut-quest-gdd.md`), meloloskan independent review + build produksi Vite, dan merge/push bersih ke `origin/main`.
**Approved files/objective:** Mengintegrasikan penuh `assets/js/modules/jejak-game-engine.js`, `vitagame-jejak-amanah.html`, `tests/vitagame-jejak-amanah.test.mjs`, dan `tasks/active/VG002-vitagame-jejak-amanah.md` (menetapkan `**Status:** DONE` dan audit reviewer terpisah), menyelaraskan `docs/game-design/gut-quest-gdd.md` dengan kebijakan anti-dark-pattern VitaNusa, serta mendaftarkan entrypoint `games.html`, `vitagame.html`, dan `vitagame-jejak-amanah.html` pada `vite.config.js`.

---

## Objective

Menuntaskan, meninjau independen, mem-build, dan menggabungkan ke `origin/main` seluruh pekerjaan terminal agen lain (`kilo`) yang belum selesai:

1. `assets/js/modules/jejak-game-engine.js`, `vitagame-jejak-amanah.html`, & `tests/vitagame-jejak-amanah.test.mjs`: membawa penuh upgrade Jejak Amanah v3 (8 bab / 24 skenario / 72 opsi, 3 save slots, sound Web Audio API) beserta lolos review independen terpisah (`independent-reviewer-antigravity`).
2. `vite.config.js`: menambahkan entrypoint MPA `games.html`, `vitagame.html`, dan `vitagame-jejak-amanah.html` ke `build.rollupOptions.input` agar ter-bundle dalam `dist/` saat `npm run build` / GitHub Pages deployment.
3. `docs/game-design/gut-quest-gdd.md`: menyelaraskan Bagian `8.2`, `8.3`, dan Ringkasan Eksekutif dengan aturan anti-dark-pattern VitaNusa (`anti-patterns.test.cjs` — tanpa *variable-ratio loot* maupun *loss aversion* berbasis rasa bersalah) serta merapikan salah ketik.
4. `tasks/active/VG002-vitagame-jejak-amanah.md`: memperbarui status ke `DONE` dengan persetujuan dan audit review independen tercatat.

## Acceptance criteria

- [x] `node --test tests/vitagame-jejak-amanah.test.mjs tests/vitagame.test.mjs` lulus 39/39 PASS.
- [x] `vite build` (`node node_modules/vite/bin/vite.js build`) membangun `dist/games.html`, `dist/vitagame.html`, dan `dist/vitagame-jejak-amanah.html` tanpa error + `admin-knowledge-scroll.test.mjs` 6/6 PASS.
- [x] `npm run test:android-pwa` (50/50 PASS) dan `npm run test:anti-patterns` (14/14 PASS) lulus.
- [x] `check_agent_governance.py`, `check_suspicious_unicode.py` (842 file), `task_state_parser.py --strict --open-identity-debt` (0 error), `task_audit_log.py verify --all --verify-git`, dan `check_task_enforcement.py --git-range b95e9d9..HEAD --verify-git --strict` lulus.

## Validasi & Outcome log

- `node --test tests/vitagame-jejak-amanah.test.mjs tests/vitagame.test.mjs`: **39/39 PASS**.
- `node node_modules/vite/bin/vite.js build`: **✓ built in 11.06s** (`dist/games.html` 6.1K, `dist/vitagame.html` 24K, `dist/vitagame-jejak-amanah.html` 83K).
- `node --test tests/admin-knowledge-scroll.test.mjs`: **6/6 PASS**.
- `npm run test:android-pwa`: **50/50 PASS** · `npm run test:anti-patterns`: **14/14 PASS**.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict --open-identity-debt`: **0 error** (`91/91` TODO checked).

## Review checklist

- [x] Scope — hanya menyentuh file yang terdaftar pada `Claimed files`.
- [x] Correctness — Jejak Amanah v3, Vite MPA entries, VG002 status, dan etika GDD akurat.
- [x] Regression — seluruh suite VitaGame, PWA, admin, anti-pattern, dan governance hijau.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
