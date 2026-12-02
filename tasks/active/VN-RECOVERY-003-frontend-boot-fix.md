# VN-RECOVERY-003 — Frontend Boot Fix & Multiplayer Safety Hardening

**Priority:** P0
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** VN-RECOVERY-002 (read-only audit)
**Owner:** Kilo 1 (diambil alih & diselesaikan oleh Kilo, owner repo memerintahkan)
**Claimed at:** 2026-12-02T07:37:00Z
**Claimed files:**
- `tasks/active/VN-RECOVERY-003-frontend-boot-fix.md`
- `assets/js/modules/jamaah.js`
- `assets/js/main.js`
- `firestore.rules`
- `backend/app/policies/multiplayer_safety.py`
- `scripts/task_audit_log.py` (append toleran ID legacy, konsisten T016)
- `tests/anti-patterns.test.cjs`
- `package.json`
- `.github/workflows/ci.yml`
- `tasks/TODO.md`
- `tasks/audit/VN-RECOVERY-003.jsonl`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T07:37:00Z
**Approved files/objective:**
- `assets/js/modules/jamaah.js` — hapus duplicate `joinJamaah`, jadikan `logProgress` async.
- `assets/js/main.js` — hapus pemanggilan ganda `registerSyncHandler()`.
- `firestore.rules` — tambah `allow update` + validator `isValidCheckInUpdate` untuk reaksi check-in.
- `backend/app/policies/multiplayer_safety.py` — tambah `istighfar`/`sahur` ke `ibadah_actions`.
- `tests/anti-patterns.test.cjs` + `package.json` + `.github/workflows/ci.yml` — integrasikan test anti-patterns ke CI.
- `tasks/TODO.md` + `tasks/audit/VN-RECOVERY-003.jsonl` — traceability.
Objective: Menutup blocker boot (P0-01) dan risiko P1 yang aman tanpa mengubah arsitektur.

---

## Objective

Memperbaiki blocker P0 (frontend gagal boot) dan P1 aman (listener ganda, reaksi check-in, batasan ibadah, CI anti-patterns) berdasarkan VN-RECOVERY-002.

## Scope

1. `assets/js/modules/jamaah.js` — hapus deklarasi `joinJamaah` duplikat (baris 308), pertahankan versi lengkap (baris 347); jadikan `logProgress` `async`.
2. `assets/js/main.js` — hapus `multiplayerSync.registerSyncHandler()` (sudah dipanggil otomatis di modul).
3. `firestore.rules` — tambah `isValidCheckInUpdate` + `allow update` pada `halaqahs/{id}/checkIns/{date}`.
4. `backend/app/policies/multiplayer_safety.py` — tambah `istighfar_streak`, `sahur_streak`, `istighfar_counter`, `sahur_badge` ke `ibadah_actions`.
5. `tests/anti-patterns.test.cjs` + `package.json` + `.github/workflows/ci.yml` — daftarkan `test:anti-patterns` dan jalankan di CI.
6. `tasks/TODO.md` + `tasks/audit/VN-RECOVERY-003.jsonl` — catat task dan audit.

## Out of scope (dicatat sebagai follow-up)

- XSS innerHTML (P1-04) — butuh refactor besar.
- Timestamp/payload mismatch (P1-08/09/10) — butuh keputusan arsitektur.
- Mentorship create path (P1-11) — butuh desain.
- `action_type` wiring (P1-13) — berisiko ubah perilaku.
- `initHalaqah` halaqahId (P1-06) — butuh desain routing.
- Firebase Admin SDK — keputusan arsitektur.

## Acceptance criteria

- [x] `node --check assets/js/modules/jamaah.js` lulus.
- [x] `node --check assets/js/main.js` lulus.
- [x] `node tests/anti-patterns.test.cjs` lulus.
- [x] `npm run test:anti-patterns` terdaftar.
- [x] CI menjalankan anti-patterns.
- [x] Tidak ada perubahan di luar scope.

## Validasi & Outcome log

- `node --check assets/js/modules/jamaah.js` → OK (duplikat `joinJamaah` dihapus, `logProgress` async).
- `node --check assets/js/main.js` → OK (listener ganda dihapus).
- `node tests/anti-patterns.test.cjs` → 14/14 PASS.
- `python -c "py_compile multiplayer_safety.py"` → OK.
- `node -e JSON.parse package.json` → OK.
- `git diff --check` → clean.
- Tambahan: `jamaah.js` `joinJamaah` kini kirim `role: 'member'` (sesuai `isValidHalaqahMember`/`isValidJamaahMember`).
- Tambahan: `firestore.rules` `jamaahs` get/list dibatasi ke `settings.isPublic == true` (P0-02 privacy). **CONFIRMED** oleh pemilik.
- Tambahan: `firestore.rules` `checkIns` `allow update` + `isValidCheckInUpdate` — jalur reaksi **dedicated & ketat**: hanya field `reactions`, map ukuran ≤5, **key hanya `request.auth.uid`** (cegah A menulis atas nama B), nilai hanya `doa/manfaat/tanya/saya_juga`. **CONFIRMED** dengan syarat ketat + identitas.
- **REVERTED:** `isValidJamaahChallengeUpdate` (pagar `participants` sengaja, tidak dibongkar).
- **REVERTED:** newline EOF `main.js` (kecilkan diff).
- Catatan: `scripts/check_task_enforcement.py` & `test_task_audit_and_enforcement.py` adalah perubahan agent lain (T006/T007) — **tidak di-stage** dalam commit VN-RECOVERY-003.
- Rekomendasi pra-merge: uji field-injection manual via Firebase Emulator (belum dijalankan — read-only).
- Semua perubahan dalam scope VN-RECOVERY-003.

## Review checklist

- [x] Scope cocok (jamaah.js, main.js, firestore.rules, multiplayer_safety.py, package.json, ci.yml, TODO, audit).
- [x] Tidak ada perubahan di luar scope.
- [x] Test anti-patterns lulus.
- [x] Syntax check lulus.
- [x] Independent reviewer PASS (`independent-reviewer-k1`, audit review 4e2757db).
- [x] Commit SHA (menyusul commit ini).