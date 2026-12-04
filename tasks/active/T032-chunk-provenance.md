# T032 — Implementasikan provenance per chunk

**Priority:** P3
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T031
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:32:15Z
**Claimed files:** `backend/app/knowledge/__init__.py`, `backend/app/knowledge/provenance.py`, `backend/tests/test_knowledge_provenance.py`, `tasks/active/T032-chunk-provenance.md`, `tasks/audit/T032.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P3 — Knowledge Foundation` `T031–T035`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Menambahkan kontrak provenance dan integritas per chunk (`ChunkProvenance`, `KnowledgeChunk`, `build_knowledge_chunk`) di `backend/app/knowledge/provenance.py`.

---

## Objective

Mengimplementasikan provenance dan verifikasi integritas per chunk pengetahuan di `backend/app/knowledge/provenance.py`:

1. `ChunkProvenance` (`source_id`, `source_title`, `author_or_org`, `section_path`, `chunk_index`, `char_start`, `char_end`, `source_sha256`, `chunk_sha256`, `verification_status`, `source_url`, `local_path`, `citation_label`) dengan pembentukan `citation_label` deterministik dan validasi rentang karakter/digest.
2. `KnowledgeChunk` yang memverifikasi `compute_content_sha256(text) == provenance.chunk_sha256` saat konstruksi (`verify_integrity()`) agar teks yang diubah diam-diam selalu ditolak.
3. Builder `build_knowledge_chunk(source, text, ...)` yang menghasilkan `chunk_id` deterministik `{source_id}#{chunk_index}:{chunk_sha256[:12]}`.

## Acceptance criteria

- [x] `ChunkProvenance` dan `KnowledgeChunk` menolak rentang karakter tidak valid maupun teks yang gagal verifikasi SHA-256.
- [x] `build_knowledge_chunk` menghasilkan `chunk_id` dan `citation_label` yang deterministik.
- [x] `backend/tests/test_knowledge_provenance.py` lulus seluruh kasus uji.

## Validasi & Outcome log

- `cd backend && /root/.venvs/aider/bin/python -m unittest tests/test_knowledge_schema.py tests/test_knowledge_provenance.py -v`: **5/5 OK**.
- `cd backend && /root/.venvs/aider/bin/python -m compileall -q app/knowledge tests/test_knowledge_provenance.py`: PASS.
- `python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — `ChunkProvenance`, `KnowledgeChunk`, penolakan tamper SHA-256, dan span check teruji.
- [x] Regression — test `T031` tetap hijau, nol perubahan behaviour endpoint publik.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §3.1 dan `T030`.
- [x] Documentation consistency — `T032` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
