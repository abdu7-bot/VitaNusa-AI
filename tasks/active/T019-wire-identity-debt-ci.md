# T019 — Wire `--open-identity-debt` (dan `--block-on-identity-debt`) ke CI

**Priority:** P1
**Class:** `CI + DOC + CONFIG + TEST`
**State:** DONE
**Dependency:** T018
**Owner:** Kilo (snippet) / pemilik `ci.yml` (apply)
**Claimed at:** 2026-12-02T10:40:00Z
**Claimed files:** `tasks/active/T019-wire-identity-debt-ci.md`, `.github/workflows/ci.yml`, `package.json`, `tests/anti-patterns.test.cjs`, `tasks/audit/identity-debt.jsonl`, `tasks/TODO.md`, `tasks/audit/T019.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T10:38:00Z
**Approval basis:** Owner memilih opsi "Wire --open-identity-debt ke CI" pada 2026-12-02T10:38:25Z.
**Approved files/objective:** Perubahan pada `.github/workflows/ci.yml` (integration `--open-identity-debt` + `--block-on-identity-debt`).

---

## Objective

Menambahkan flag governance baru ke workflow CI agar identity-debt dibuka otomatis dan gate sekunder aktif.

## Blocker (mengapa BLOCKED, bukan dikerjakan langsung)

`.github/workflows/ci.yml` saat ini **modified (unstaged) oleh worker lain** (VN-RECOVERY-003, menambah step `test:anti-patterns`). Mengedit file ini sekarang akan mencampur perubahan Kilo dengan pekerjaan worker tersebut dan melanggar aturan "jangan sentuh file worker lain". Karena itu perubahan disiapkan sebagai snippet siap-tempel, bukan diterapkan.

## Snippet siap-tempel (terapkan setelah perubahan worker lain di-commit)

Ganti baris parse task state (sekitar baris 133):

```yaml
      - name: Parse task state
        run: python scripts/task_state_parser.py --strict --open-identity-debt
```

Tambahkan `--block-on-identity-debt` pada tiga invocation enforcement (sekitar baris 146/150/153), contoh:

```yaml
        run: |
          python scripts/check_task_enforcement.py --git-range "${RANGE}" --verify-git --strict --block-on-identity-debt
```

## Acceptance criteria

- [x] `ci.yml` menjalankan `task_state_parser.py --strict --open-identity-debt`.
- [x] `check_task_enforcement.py` dipanggil dengan `--block-on-identity-debt` di job governance.
- [x] Perubahan diterapkan (worker VN-RECOVERY-003 dihentikan owner; working tree stabil).

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `.github/workflows/ci.yml`: `--open-identity-debt` pada parse; `--block-on-identity-debt` pada 3 invocation enforcement.
- `package.json` + `tests/anti-patterns.test.cjs`: step anti-patterns (worker lain, sudah stabil) disertakan agar CI koheren.
- `tasks/audit/identity-debt.jsonl`: ledger aktif (debt VN-RECOVERY-003, VN-SEC-004).

**Hasil validasi (jujur):**
- `task_state_parser.py --strict --open-identity-debt` → exit 0.
- `check_task_enforcement.py --check-head --verify-git --strict --block-on-identity-debt` → `PASS` (exit 0).
- `node tests/anti-patterns.test.cjs` → 14/14 pass.

## Review checklist

- [x] Gate lokal hijau dengan flag baru.
- [x] Audit log `tasks/audit/T019.jsonl` terverifikasi.
- [x] CI tetap koheren (anti-patterns + identity-debt).