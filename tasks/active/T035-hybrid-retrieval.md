# T035 — Implementasikan hybrid retrieval

**Priority:** P3
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T034
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:52:00Z
**Claimed files:** `backend/app/knowledge/__init__.py`, `backend/app/knowledge/retrieval.py`, `backend/app/knowledge_base.py`, `backend/tests/test_knowledge_retrieval.py`, `tasks/active/T035-hybrid-retrieval.md`, `tasks/audit/T035.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P3 — Knowledge Foundation` `T031–T035`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan *hybrid retrieval* (BM25 leksikal + TF-IDF n-gram karakter + metadata filter + peringkat verifikasi) di `backend/app/knowledge/retrieval.py`, mengekspor simbol publik di `backend/app/knowledge/__init__.py`, mengintegrasikan sitasi `[Rujukan: ...]` ke `build_knowledge_context` pada `backend/app/knowledge_base.py` untuk intent edukasi yang aman, serta menambahkan test di `backend/tests/test_knowledge_retrieval.py`.

---

## Objective

Membangun mesin pencarian hybrid deterministik berbasis pure Python stdlib untuk `KnowledgeChunk` dan menghubungkannya ke pipeline grounded prompt `/ask`:

1. `RetrievalHit(chunk, score, lexical_score, vector_score)` dan `HybridKnowledgeIndex` di `backend/app/knowledge/retrieval.py` yang menggabungkan BM25 leksikal (`0.60`), L2-normalized character 3-gram TF-IDF cosine similarity (`0.40`), serta tie-breaker peringkat verifikasi (`verified > reviewed > unverified`).
2. Mendukung filter metadata (`verification_statuses`, `tags`, `source_ids`), dan mengecualikan chunk berstatus `deprecated` secara default.
3. `build_vitanusa_knowledge_index()` yang mengindeks artikel statis `articles/` (`ingest_vitanusa_articles`), referensi bukti dari `trusted_sources.py` (`EVIDENCE_REFERENCES`), serta `KNOWLEDGE_BASE` entries menjadi satu indeks terpadu, dengan `@lru_cache(maxsize=1) get_default_vitanusa_index()`.
4. Integrasi aman ke `build_knowledge_context(intent, normalized_question)` pada `backend/app/knowledge_base.py`: menambahkan hingga 2 kutipan `[Rujukan: <citation_label>]` (maks 260 karakter per potongan) hanya untuk intent edukasi yang relevan (`health_general`, `health_navigator`, `article_search`, `vitacheck`, `identity`, `product_claim`, `quranic_reflection`), sambil tetap mempertahankan `retrieve_knowledge("greeting", "halo") == ()` dan melewati retrieval untuk `greeting`, `danger_sign`, `conversation_correction`, serta `general_chat`.

## Acceptance criteria

- [x] `HybridKnowledgeIndex.search(...)` mendukung kecocokan leksikal tepat dan kecocokan subkata (*typo/affix*), filter metadata, dan pengecualian `deprecated`.
- [x] Kueri kosong/non-token mengembalikan tuple kosong `()`.
- [x] `build_knowledge_context("health_general", "bagaimana menjaga tidur dan energi harian?")` menyertakan sitasi `[Rujukan: ...]` dari artikel terverifikasi.
- [x] `retrieve_knowledge("greeting", "halo") == ()` dan `build_knowledge_context("greeting", "halo")` tetap mempertahankan `LOW_CONFIDENCE_NOTE`.
- [x] `backend/tests/test_knowledge_retrieval.py` dan seluruh regression suite backend lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py'`: **398/398 OK** (16.435s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app tests`: PASS.
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python tests/ci_smoke_test.py && /root/.venvs/aider/bin/python tests/policy_http_smoke_test.py`: PASS (`9/9` + `3/3`).
- `python3 -m unittest discover -s tests/governance -p 'test_*.py'`: **229/229 OK**.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/check_python_dependency_sync.py`: PASS.

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — skor hybrid BM25 + char 3-gram cosine + `_VERIFICATION_BOOST` + filter + fallback aman teruji.
- [x] Regression — seluruh unit test backend dan smoke test lulus tanpa regresi `safety_v3`/`greeting`.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §3–4 dan `AGENTS.md`.
- [x] Documentation consistency — `T035` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
