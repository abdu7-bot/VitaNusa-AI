# T019 — Wire `--open-identity-debt` (dan `--block-on-identity-debt`) ke CI

**Priority:** P1
**Class:** `CI + DOC`
**State:** BLOCKED
**Dependency:** T018
**Owner:** Kilo (snippet) / pemilik `ci.yml` (apply)
**Claimed at:** 2026-12-02T10:40:00Z
**Claimed files:** `tasks/active/T019-wire-identity-debt-ci.md`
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

- [ ] `ci.yml` menjalankan `task_state_parser.py --strict --open-identity-debt`.
- [ ] `check_task_enforcement.py` dipanggil dengan `--block-on-identity-debt` di job governance.
- [ ] Perubahan diterapkan oleh pemilik `ci.yml` (bukan menimpa perubahan worker lain).

## Validasi & Outcome log

_Menunggu penerapan oleh pemilik `ci.yml`._

## Review checklist

_Menunggu._