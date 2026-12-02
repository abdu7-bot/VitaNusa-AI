# T010 — Task-State Parser untuk `TODO.md`, `active/`, dan `BACKLOG.md`

**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**State:** DONE
**Dependency:** T001, T002, T003, T004, T005
**Owner:** Antigravity CLI (AGY)
**Reviewer:** independent-reviewer-ffe5685a (`ffe5685a-ddd3-4f28-890d-cd9b173d93a0`) — `PASS`
**Claimed at:** 2026-12-02T02:02:00Z
**Claimed files:** `tasks/active/T010-task-state-parser.md`, `scripts/task_state_parser.py`, `tests/governance/test_task_state_parser.py`, `tasks/TODO.md`, `tasks/audit/T010.jsonl`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`
**Approval:** not required by `.agents/AGENTS.md` §5.1 for `TOOL + TEST + DOC`; tidak menyentuh `CODE`, `CONFIG`, `CI`, `DEPLOY`, atau area terlindungi.
**Audit reference:** task `T010`; log `tasks/audit/T010.jsonl`; reviewer terpisah `independent-reviewer-ffe5685a` (`PASS`); `tests/governance/` `143` tests `OK`.

---

## Objective

Menyediakan parser deterministik berbasis Python stdlib (`scripts/task_state_parser.py`) untuk membaca dan menormalisasi status antrean task di `tasks/TODO.md`, `tasks/BACKLOG.md`, dan berkas task di `tasks/active/` menjadi struktur mesin yang tervalidasi, siap dipakai oleh komponen Task Orchestrator berikutnya (`T011`–`T014`).

## Scope

Hanya berkas berikut yang berada dalam scope `T010`:

1. `tasks/active/T010-task-state-parser.md` — catatan task, claim, validasi, dan hasil review.
2. `scripts/task_state_parser.py` — parser & CLI read-only non-runtime untuk `tasks/TODO.md`, `tasks/BACKLOG.md`, dan `tasks/active/*.md`.
3. `tests/governance/test_task_state_parser.py` — unit test, kasus negatif, dan smoke check CLI parser.
4. `tasks/TODO.md` — hanya baris `T010` setelah seluruh gate lulus.
5. `tasks/audit/T010.jsonl` — jejak audit berantai hash `vitanusa.audit.v1`.

Tidak mengubah `backend/app/`, frontend runtime, workflow CI, konfigurasi deployment, atau berkas task lain.

## Acceptance criteria

- [x] `scripts/task_state_parser.py` mem-parsing `tasks/TODO.md` (section, checkbox, Task ID, title, hint status, referensi berkas task) dengan mengabaikan blok kode berpagar.
- [x] `scripts/task_state_parser.py` mem-parsing `tasks/BACKLOG.md` (phase/section, checkbox, title/ID opsional) dengan mengabaikan blok kode berpagar (misalnya Phase C).
- [x] `scripts/task_state_parser.py` mem-parsing seluruh berkas `tasks/active/*.md` (Task ID, title, `State`/`Status` ternormalisasi ke state kanonik `.agents/WORKFLOW.md` §1, `Priority`, `Class`, `Dependency`, `Owner`, `Reviewer`, `Claimed at`, `Claimed files`, `Approval`, `Commit`, dan jumlah checkbox `Acceptance criteria`).
- [x] Mendeteksi dan melaporkan ketidakkonsistenan/error terstruktur (`ParseIssue`): state tidak dikenal, checkbox rusak, ID duplikat di `tasks/active/`, serta konflik status antara `TODO.md` dan `tasks/active/`, dengan mode `--strict` yang gagal-closed (exit code non-zero).
- [x] Menyediakan antarmuka CLI read-only (`--repo-root`, `--json`, `--task`, `--strict`) tanpa mengubah berkas apa pun dan tanpa dependency eksternal di luar Python stdlib.
- [x] `tests/governance/test_task_state_parser.py` mencakup parsing repository nyata, kasus tepi, kasus negatif, dan smoke check CLI serta seluruh suite `tests/governance/` lulus.
- [x] Validasi (`py_compile`, smoke check positif & negatif, `check_agent_governance.py`, `check_suspicious_unicode.py`, `git diff --check`) lulus dan direview oleh Reviewer terpisah (`PASS`) sebelum commit tunggal `T010`.

## Validasi & Outcome log

- `python3 -m py_compile scripts/task_state_parser.py tests/governance/test_task_state_parser.py`: `rc=0`.
- `python3 scripts/task_state_parser.py --strict`: `rc=0` (`TODO items: 53 (5 checked) | BACKLOG items: 69 (0 checked) | Active records: 20 | Issues: 0 error(s), 0 warning(s)`).
- `python3 scripts/task_state_parser.py --task T010 --json`: `rc=0` (JSON output valid).
- `python3 -m unittest tests/governance/test_task_state_parser.py -v`: `Ran 8 tests in 2.438s` — `OK`.
- `python3 -m unittest discover -s tests/governance -p test_*.py -v`: `Ran 143 tests in 98.444s` — `OK`.
- `python3 scripts/check_agent_governance.py`: `rc=0` (`7 governance path(s) present, 57 contract item(s) declared`).
- `python3 scripts/check_suspicious_unicode.py`: `rc=0` (`615 tracked text file(s) inspected`).
- `git diff --check`: `rc=0`.

## Review checklist

- **Decision:** `PASS` (`0` blocking findings) oleh `independent-reviewer-ffe5685a` (`ffe5685a-ddd3-4f28-890d-cd9b173d93a0`).
- **Scope:** PASS — hanya 5 berkas dalam `Claimed files` `T010`; nol perubahan production code atau area terlindungi.
- **Correctness:** PASS — parsing deterministik atas `TODO.md`, `BACKLOG.md` (melewati blok berpagar), dan `tasks/active/*.md` beserta deteksi konflik status & mode `--strict` fail-closed.
- **Regression:** PASS — `8/8` test baru dan `143/143` test di `tests/governance/` lulus tanpa menghilangkan fitur apa pun.
- **Architecture consistency:** PASS — perkakas non-runtime selaras dengan `.agents/WORKFLOW.md` §1 dan batas governance.
- **Documentation consistency:** PASS — `tasks/active/T010-task-state-parser.md`, `tasks/TODO.md`, dan `tasks/audit/T010.jsonl` sinkron.
- **Git diff:** PASS — `git diff --check` dan `check_suspicious_unicode.py` lulus tanpa merge marker atau artefak asing.
