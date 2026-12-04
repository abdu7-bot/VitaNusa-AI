# T031 — Tetapkan schema metadata sumber

**Priority:** P3
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T030
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:30:30Z
**Claimed files:** `backend/app/knowledge/__init__.py`, `backend/app/knowledge/schema.py`, `backend/tests/test_knowledge_schema.py`, `tasks/active/T031-source-metadata-schema.md`, `tasks/audit/T031.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P3 — Knowledge Foundation` `T031–T035`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Menetapkan schema metadata sumber (`SourceMetadata`) di `backend/app/knowledge/schema.py` dengan validasi status verifikasi, reviewer wajib, keamanan URL, dan digest SHA-256.

---

## Objective

Menetapkan schema metadata sumber terpadu berbasis Python stdlib di `backend/app/knowledge/schema.py`:

1. `SourceMetadata` immutable dengan field kanonik (`source_id`, `title`, `author_or_org`, `category`, `language`, `version`, `published_at`, `source_url`, `local_path`, `license`, `verification_status`, `verified_by`, `content_sha256`, `tags`).
2. Validasi ketat:
   - `source_id` kanonik (`^[a-z0-9][a-z0-9._-]{0,95}$`)
   - `category` dalam `VALID_SOURCE_CATEGORIES`
   - `verification_status` dalam `VALID_VERIFICATION_STATUSES` (`verified|reviewed|unverified|deprecated`)
   - Status `"verified"` wajib menyertakan `verified_by` non-kosong
   - Menolak skema URL berbahaya (`javascript:`, `data:`, `vbscript:`)
   - Validasi format `content_sha256` (64 hex chars bila diisi)
3. Helper `compute_content_sha256(text)` dan serialisasi `to_dict`/`from_dict`.

## Acceptance criteria

- [x] `backend/app/knowledge/schema.py` hanya memakai stdlib Python dan memvalidasi seluruh field secara ketat.
- [x] Status `verified` tanpa `verified_by`, skema URL tidak aman, dan hash/ID tidak valid ditolak (`ValueError`).
- [x] `backend/tests/test_knowledge_schema.py` lulus seluruh kasus uji.

## Validasi & Outcome log

- `cd backend && /root/.venvs/aider/bin/python -m unittest tests/test_knowledge_schema.py -v`: **3/3 OK**.
- `cd backend && /root/.venvs/aider/bin/python -m compileall -q app/knowledge tests/test_knowledge_schema.py`: PASS.
- `python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — validasi `SourceMetadata`, reviewer wajib saat `verified`, keamanan URL, dan SHA-256 teruji.
- [x] Regression — nol perubahan behaviour endpoint publik.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §3.1 dan `T030`.
- [x] Documentation consistency — `T031` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
