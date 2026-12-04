# T033 — Implementasikan deduplication

**Priority:** P3
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T032
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:34:15Z
**Claimed files:** `backend/app/knowledge/__init__.py`, `backend/app/knowledge/dedup.py`, `backend/tests/test_knowledge_dedup.py`, `tasks/active/T033-knowledge-deduplication.md`, `tasks/audit/T033.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P3 — Knowledge Foundation` `T031–T035`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan deduplikasi eksak dan *near-duplicate* untuk `KnowledgeChunk` di `backend/app/knowledge/dedup.py` beserta unit test di `backend/tests/test_knowledge_dedup.py`.

---

## Objective

Menghilangkan duplikasi chunk pengetahuan lintas sumber di `backend/app/knowledge/dedup.py` tanpa menghilangkan jejak provenance:

1. Normalisasi teks (`normalize_for_dedup`, `normalized_fingerprint`), shingling token (`token_shingles`), dan `jaccard_similarity`.
2. `deduplicate_chunks(chunks, near_duplicate_threshold=0.85, shingle_size=3)` yang menghasilkan `DeduplicationResult(kept, duplicates)` dengan daftar `DuplicateRecord(dropped_chunk_id, kept_chunk_id, reason, similarity)`.
3. Preferensi peringkat verifikasi: bila dua chunk identik/hampir identik ditemukan, sistem selalu mempertahankan sumber dengan peringkat verifikasi lebih tinggi (`verified > reviewed > unverified > deprecated`).

## Acceptance criteria

- [x] Duplikat eksak ternormalisasi dan *near-duplicate* terdeteksi dan tercatat pada `DuplicateRecord`.
- [x] Chunk `verified` diprioritaskan tetap disimpan saat bertabrakan dengan duplikat `unverified`.
- [x] `backend/tests/test_knowledge_dedup.py` lulus seluruh kasus uji.

## Validasi & Outcome log

- `cd backend && /root/.venvs/aider/bin/python -m unittest tests/test_knowledge_schema.py tests/test_knowledge_provenance.py tests/test_knowledge_dedup.py -v`: **8/8 OK**.
- `cd backend && /root/.venvs/aider/bin/python -m compileall -q app/knowledge tests/test_knowledge_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — normalisasi sidik jari, preferensi rank verifikasi, near-duplicate shingling, dan `DuplicateRecord` teruji.
- [x] Regression — test `T031` & `T032` tetap hijau, nol perubahan behaviour endpoint publik.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §3.1 dan `T030`.
- [x] Documentation consistency — `T033` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
