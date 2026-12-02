# T015 — Resolve VN-RECOVERY-003 Non-Canonical Task ID Blocker

**Priority:** P0
**Class:** `DOC`
**State:** BLOCKED
**Dependency:** none
**Owner:** Kilo 1 (owner of VN-RECOVERY-003)
**Claimed at:** 2026-12-02T09:07:31Z
**Claimed files:** `tasks/active/T015-vn-recovery-003-canonical-id-blocker.md`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Ringkasan blocker

Task `VN-RECOVERY-003` (Owner: Kilo 1) memakai Task ID non-kanonik `VN-RECOVERY-003`
yang **tidak cocok** dengan pola kanonik `(?:T|IS|VG|OP)\d{3}[A-Z]?`
(`scripts/task_state_parser.py:33`). Akibatnya tiga gerbang governance global **merah**:

1. `python scripts/task_state_parser.py --strict`
   → `error: missing-task-id` pada `tasks/active/VN-RECOVERY-003-frontend-boot-fix.md`.
2. `python scripts/task_audit_log.py verify --all --verify-git`
   → `invalid task_id: 'VN-RECOVERY-003'` pada `tasks/audit/VN-RECOVERY-003.jsonl`.
3. `python scripts/check_task_enforcement.py --check-head --verify-git --strict`
   → gagal di `check_task_state_consistency` (state parser error di atas).

Dampak: CI agregat merah permanen selama file ini ada, meskipun setiap commit
individual (T006–T013) lulus verifikasi terisolasi. Ini mengikis kepercayaan pada
angka hijau. **Blocker bersifat teknis, bukan sekadar administratif.**

## Perbaikan yang wajib dilakukan (contoh diff)

Pemilik VN-RECOVERY-003 harus memakai ID kanonik. Contoh (pilih ID bebas, mis. `T016`):

```diff
- tasks/active/VN-RECOVERY-003-frontend-boot-fix.md
+ tasks/active/T016-frontend-boot-fix.md

- # VN-RECOVERY-003 — Frontend Boot Fix & Multiplayer Safety Hardening
+ # T016 — Frontend Boot Fix & Multiplayer Safety Hardening

- tasks/audit/VN-RECOVERY-003.jsonl   (task_id: "VN-RECOVERY-003")
+ tasks/audit/T016.jsonl              (task_id: "T016")
```

Catatan: `task_audit_log.py` meng-hash setiap entri; jika mengganti `task_id` pada
log yang sudah ada, **buat ulang log** (append ulang entri) agar rantai hash valid,
atau mulai log baru `T016.jsonl`.

## Tenggat

**2026-12-03T09:00:00Z** (24 jam). Setelah tenggat, blocker dieskalasi ke pemilik repo.

## Verifikasi saat selesai

- `python scripts/task_state_parser.py --strict` → `0 error(s)`.
- `python scripts/task_audit_log.py verify --all --verify-git` → `Audit verification passed`.
- `python scripts/check_task_enforcement.py --check-head --verify-git --strict` → `PASS`.

## Acceptance criteria

- [ ] VN-RECOVERY-003 memakai Task ID kanonik (heading, nama file, audit log).
- [ ] Ketiga gate global di atas hijau kembali.
- [ ] Tidak ada perubahan pada kode produksi (hanya rename metadata task).