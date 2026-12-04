# T081 — Fix local blockers: products runtime/XSS/build, package-lock, and T059 governance alignment

**Priority:** P0
**Class:** `CODE + CONFIG + DOC + TEST`
**State:** DONE
**Dependency:** T080
**Owner:** Antigravity
**Claimed at:** 2026-12-04T00:50:00Z
**Claimed files:** `tasks/active/T081-local-blockers-products-and-governance.md`, `tasks/active/T059-review-t049-fixes.md`, `tasks/TODO.md`, `tasks/audit/T081.jsonl`, `products/index.html`, `products/products.json`, `assets/js/modules/product-model.js`, `vite.config.js`, `package-lock.json`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T00:48:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository di chat untuk langsung mengerjakan perbaikan blocker lokal (`products/index.html`, `products/products.json`, `vite.config.js`, `package-lock.json`, `tasks/active/T059-review-t049-fixes.md`) dan upgrade backend tanpa menunggu instruksi tambahan.
**Approved files/objective:** Perbaikan crash/XSS/build pada halaman produk, akurasi referensi ayat `products.json`, penyalinan `products/products.json` di Vite build, regenerasi `package-lock.json`, rekonsiliasi header `T059` vs `T050`, serta pembersihan artefak `.tmp/`.

---

## Objective

Menyelesaikan seluruh blocker lokal dan hygiene repositori agar build frontend, `npm ci`, dan governance check berjalan bersih:

1. **Perbaikan runtime & keamanan `products/index.html`:** ubah script utama produk menjadi `type="module"` dan impor `Product, Catalog, Wishlist, Recent` langsung dari `../assets/js/modules/product-model.js` (memperbaiki `ReferenceError: Wishlist is not defined`); sanitasi seluruh interpolasi `innerHTML` dan `document.write` dengan `escapeHtml`/`safeRelativePath`; batasi pintasan keyboard `f`/`c` agar tidak aktif saat mengetik di input/textarea/select; hilangkan listener duplikat pada pencarian dan filter.
2. **Akurasi referensi ayat `products/products.json`:** perbaiki `perniagaan-terbaik` `ayatNumber` dari `"61:10-11"` menjadi `"61:10"` agar cocok dengan teks yang ditampilkan, serta tandai refleksi cuplikan ayat sebagai cuplikan refleksi etika perdagangan (bukan tafsir atau fatwa).
3. **Vite build asset `vite.config.js`:** salin `products/products.json` ke `dist/products/products.json` saat `vite build`.
4. **Regenerasi `package-lock.json` & pembersihan `.tmp/`:** perbaiki lockfile terpotong agar `npm ci` berjalan valid (`lockfileVersion` 3) dan hapus `.tmp/` sisa eksperimen lokal.
5. **Rekonsiliasi `tasks/active/T059-review-t049-fixes.md`:** selaraskan header `# T050` → `# T059` dan path `T050` → `T059` agar `task_state_parser.py --strict` dan `tests/governance/` lulus tanpa error.

## Acceptance criteria

- [x] `products/index.html` memuat `product-model.js` sebagai ES module tanpa `ReferenceError`, seluruh render HTML dinamis di-escape, pintasan `f`/`c` mengabaikan elemen input, dan tidak ada listener duplikat.
- [x] `products/products.json` menggunakan `61:10` untuk `perniagaan-terbaik` dan catatan cuplikan ayat yang jujur.
- [x] `npm run check` (`vite build` + `test:admin-knowledge-scroll`) menghasilkan `dist/products/products.json` dan lulus penuh.
- [x] `npm run test:anti-patterns` lulus 14/14.
- [x] `npm ci --dry-run` lulus dengan `package-lock.json` valid.
- [x] `scripts/task_state_parser.py --strict` dan `tests/governance/test_task_state_parser.py` lulus 0 error.

## Validasi & Outcome log

- `npm run check` (`vite build` 202 modul dalam 7.77s, menghasilkan `dist/products/products.json` 11.159 byte, + `test:admin-knowledge-scroll` 6/6 PASS).
- `npm run test:anti-patterns`: 14/14 PASS.
- `node --check assets/js/modules/product-model.js`: PASS.
- `npm install --package-lock-only` + `npm ci --dry-run`: PASS (`lockfileVersion: 3`).
- `python3 scripts/check_agent_governance.py`, `python3 scripts/check_suspicious_unicode.py`, `python3 scripts/task_state_parser.py --strict`, dan `python3 -m unittest tests/governance/test_task_state_parser.py`: PASS (0 error).
- Smoke check live Vite `http://127.0.0.1:5000/products/index.html`, proxy module `?html-proxy&index=0.js`, dan `/products/products.json`: HTTP 200.

## Review checklist

- [x] Scope — seluruh file berubah sesuai `Claimed files`.
- [x] Correctness — crash `Wishlist`, XSS `innerHTML`/`document.write`, pintasan `f`/`c`, duplikat listener, `dist/products/products.json`, `61:10`, `package-lock.json`, dan header `T059` selesai.
- [x] Regression — `npm run check`, `test:anti-patterns` 14/14, `test_task_state_parser.py` lulus.
- [x] Architecture consistency — prinsip amanah katalog tetap terjaga (tidak menebak halal/BPOM/harga/stok).
- [x] Documentation consistency — `T059`, `T081`, dan `TODO.md` konsisten.
- [x] Git diff — `git diff --check` bersih, tanpa secret atau artefak sementara (`.tmp/` dibersihkan).
- [x] Independent review PASS (`independent-reviewer-antigravity`).
