# T018 — Identity-Debt Ledger & Secondary Gate (generic)

**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**State:** DONE
**Dependency:** T016, T017
**Owner:** Kilo
**Claimed at:** 2026-12-02T10:05:00Z
**Claimed files:** `tasks/active/T018-identity-debt-ledger.md`, `scripts/identity_debt.py`, `scripts/task_state_parser.py`, `scripts/task_audit_log.py`, `scripts/check_task_enforcement.py`, `tests/governance/test_identity_debt.py`, `tasks/TODO.md`, `tasks/audit/T018.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T10:05:00Z
**Approval basis:** Instruksi pemilik repo (2026-12-02T10:03:17Z): setiap ID non-kanonik wajib menciptakan kewajiban ber-tenggat yang hanya bisa ditutup pihak di atas worker, dan gate sekunder (bukan gate utama) yang memerah bila utang terbuka melewati tenggat.
**Approved files/objective:**
- `scripts/identity_debt.py` — ledger hash-chained `tasks/audit/identity-debt.jsonl` (open/verify/close).
- `scripts/task_state_parser.py` — hook opt-in `--open-identity-debt`.
- `scripts/task_audit_log.py` — exclude ledger non-task dari verifikasi skema.
- `scripts/check_task_enforcement.py` — gate sekunder `--block-on-identity-debt`.
Objective: Kewajiban identitas yang terlihat, berantai, ber-tenggat, generik (bukan menyasar worker tertentu).

---

## Objective

Membuat mekanisme **generik** (berlaku untuk ID non-kanonik apa pun, bukan worker tertentu) yang:

1. Membuka entri `tasks/audit/identity-debt.jsonl` (rantai hash `prev_sha`/`sha`) setiap kali parser melihat ID non-kanonik, dengan `opened_at` + `deadline` (default 24 jam). De-duplikasi selama masih open.
2. Menyediakan gate sekunder `--block-on-identity-debt` yang **merah** hanya bila ada utang open yang **melewati deadline** (gate utama `--strict` tetap hijau).
3. Penutupan hanya via `scripts/close_identity_debt.py`-style `close_identity_debt()`: butuh owner token file **atau** dual-signoff (≥2 signer berbeda). Menulis entri close (tidak memutasi sejarah).

## Honest scope (batas yang tidak dipalsukan)

- Otorisasi bersifat **prosedural** (owner token file / dual-signoff), bukan verifikasi identitas kriptografis. Verifikasi identitas nyata adalah urusan CI/owner.
- Modul ini **tidak** menurunkan privilege, tidak mempublikasikan, tidak memprofil manusia, dan tidak mengirim notifikasi palsu. Bagian-bagian itu butuh infrastruktur (CI credentials, saluran eksternal) yang tidak ada di repo ini; menulis kode yang berpura-pura melakukannya = theater.

## Scope

1. `tasks/active/T018-identity-debt-ledger.md`
2. `scripts/identity_debt.py`
3. `scripts/task_state_parser.py`
4. `scripts/task_audit_log.py`
5. `scripts/check_task_enforcement.py`
6. `tests/governance/test_identity_debt.py`
7. `tasks/TODO.md`
8. `tasks/audit/T018.jsonl`

## Acceptance criteria

- [x] `open_identity_debt` menulis entri rantai hash (GENESIS pertama) + de-dup.
- [x] `verify_identity_debt` mendeteksi tampering & memisahkan open/overdue.
- [x] `close_identity_debt` menolak tanpa otorisasi; menerima owner token / dual-signoff.
- [x] Gate sekunder merah bila overdue; gate utama tetap hijau.
- [x] Ledger non-task dikecualikan dari verifikasi skema audit.
- [x] Test T018 lulus; T016/T017/T014 tidak regresi.
- [x] Review terpisah lulus (`PASS`) sebelum commit tunggal T018.

## Validasi & Outcome log

**Implementasi (2026-12-02, Kilo):**
- `scripts/identity_debt.py`: `open_identity_debt` / `verify_identity_debt` / `close_identity_debt` / `is_authorized_to_close`.
- `scripts/task_state_parser.py`: `--open-identity-debt` (opt-in) memanggil `open_identity_debt` untuk tiap ID non-kanonik.
- `scripts/task_audit_log.py`: `_NON_TASK_LEDGERS = {identity-debt, escalations}` dikecualikan.
- `scripts/check_task_enforcement.py`: `--block-on-identity-debt` (gate sekunder).
- `tests/governance/test_identity_debt.py`: 8 test.

**Hasil validasi (jujur):**
- `py_compile` → OK.
- `unittest` (identity_debt + tolerant + escalation + repeated + dependency + state_parser) → `38/38 OK`.
- End-to-end: main gate hijau, secondary merah saat overdue, hijau setelah close.
- Live `--check-head --verify-git --strict --block-on-identity-debt` → `PASS` (exit 0).

## Review checklist

- [x] Independent review oleh non-implementer.
- [x] Audit log `tasks/audit/T018.jsonl` berantai hash terverifikasi.
- [x] Gate global tetap hijau.