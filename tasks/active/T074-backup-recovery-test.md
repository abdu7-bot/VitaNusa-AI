# T074 — Backup and recovery test

**Priority:** P7
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T073
**Owner:** Antigravity
**Claimed at:** 2026-12-04T07:35:00Z
**Claimed files:** `scripts/test_backup_recovery.py`, `tests/governance/test_backup_recovery.py`, `tasks/active/T074-backup-recovery-test.md`, `tasks/audit/T074.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Objective

Menambahkan perkakas verifikasi *backup & recovery* non-destruktif untuk database korpus utama `backend/data/islamic/islamic_core.sqlite` beserta kasus negatif deteksi kerusakan berkas:

1. `scripts/test_backup_recovery.py` — bekerja sepenuhnya di dalam direktori temporer terisolasi tanpa pernah memodifikasi `backend/data/islamic/`:
   - **Exact snapshot recovery:** menyalin `islamic_core.sqlite` dan `manifest.json`, memverifikasi kesesuaian SHA-256 terhadap `manifest.json`, membuka `IslamicCorpus.open(snapshot_dir)` dalam mode *read-only*, serta memvalidasi pembacaan ayat `1:1` dan hadits `bukhari:1`.
   - **Logical SQLite online backup:** menggunakan API SQLite `src.backup(dst)`, menjalankan `PRAGMA quick_check` (`ok`), dan memverifikasi jumlah baris (`surahs == 114`, `quran_verses == 6236`, `quran_word_morphology == 77429`, `hadiths >= 29000`).
   - **Negative tamper test:** memodifikasi 1 byte salinan backup dan memastikan `IslamicCorpus.open` gagal secara tertutup (`CorpusIntegrityError`).
2. `tests/governance/test_backup_recovery.py` — regression unit test yang menguji fungsi inti dan mode *failure detection*.

## Acceptance criteria

- [x] `python3 scripts/test_backup_recovery.py --json` dan `/root/.venvs/aider/bin/python scripts/test_backup_recovery.py --json` lulus 100% tanpa menyentuh berkas produksi.
- [x] Uji negatif membuktikan kerusakan 1 byte ditolak (`CorpusIntegrityError`).
- [x] `tests/governance/test_backup_recovery.py` lulus 100%.

## Validasi & Outcome log

- `/root/.venvs/aider/bin/python scripts/test_backup_recovery.py --json`: PASS (`surahs: 114, quran_verses: 6236, quran_word_morphology: 77429, hadiths: 29233, tamperRejected: true`).
- `python3 scripts/test_backup_recovery.py --json`: PASS (`onlineBackupQuickCheck: ok`, `tamperRejected: true`).
- `python3 -m unittest tests/governance/test_backup_recovery.py -v`: **1/1 OK** (4.090s).
- `python3 -m py_compile scripts/test_backup_recovery.py tests/governance/test_backup_recovery.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — hanya menyentuh file yang terdaftar di `Claimed files` (`TOOL + TEST`, nol perubahan production behavior).
- [x] Correctness — snapshot SHA-256, SQLite online `.backup()`, row-count parity, dan tamper rejection bekerja presisi.
- [x] Regression — seluruh `tests/governance/` tetap hijau.
- [x] Documentation consistency — `T074` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
