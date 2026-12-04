# T034 — Implementasikan structured chunking

**Priority:** P3
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T033
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:45:00Z
**Claimed files:** `backend/app/knowledge/__init__.py`, `backend/app/knowledge/chunker.py`, `backend/tests/test_knowledge_chunker.py`, `tasks/active/T034-structured-chunking.md`, `tasks/audit/T034.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P3 — Knowledge Foundation` `T031–T035`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan structured HTML & Markdown chunker pada `backend/app/knowledge/chunker.py`, mengekspor simbol publik di `backend/app/knowledge/__init__.py`, serta menambahkan unit test pada `backend/tests/test_knowledge_chunker.py`.

---

## Objective

Mengimplementasikan *structured chunking* berbasis hierarki heading (`<h1>..<h4>` untuk HTML dan `#..####` untuk Markdown) yang mempertahankan `section_path`, batas karakter per chunk (`max_chunk_chars`), provenance per chunk, dan deduplikasi otomatis:

1. `chunk_markdown(source, markdown_text, *, max_chunk_chars=650, overlap_chars=0)` — memecah dokumen Markdown berdasarkan heading dan batas ukuran paragraf/kalimat.
2. `extract_html_title(html_text)` dan `chunk_html_article(source, html_text, *, max_chunk_chars=650)` menggunakan stdlib `html.parser.HTMLParser`, mengekstrak `<article>` (atau isi dokumen jika `<article>` absen), mengabaikan `<script>`, `<style>`, `<nav>`, dan `<footer>`, serta melacak `section_path`.
3. `ingest_vitanusa_articles(articles_dir, *, max_chunk_chars=650)` — mengindeks seluruh file artikel statis di `articles/` (melewati `index.html` dan `detail.html`), membuat `SourceMetadata` berstatus `verified`, memotong per section, dan menjalankan `deduplicate_chunks`.

## Acceptance criteria

- [x] `chunk_markdown`, `chunk_html_article`, `extract_html_title`, dan `ingest_vitanusa_articles` berfungsi deterministik hanya dengan stdlib Python.
- [x] Setiap chunk mempertahankan `section_path`, `chunk_index`, `char_start`, `char_end`, dan metadata provenance yang valid.
- [x] `ingest_vitanusa_articles(REPO_ROOT / "articles")` berhasil mengindeks artikel nyata termasuk `"Tidur dan Energi Harian"` dan melewati `index.html` / `detail.html`.
- [x] `backend/tests/test_knowledge_chunker.py` dan seluruh `test_knowledge_*.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_knowledge_*.py -v`: **11/11 OK** (`test_knowledge_chunker.py` 3/3 + `test_knowledge_dedup.py` 3/3 + `test_knowledge_provenance.py` 2/2 + `test_knowledge_schema.py` 3/3).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/knowledge tests/test_knowledge_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — HTML `<article>` parsing, heading hierarchy `section_path`, batas panjang chunk, dan deduplikasi berjalan akurat.
- [x] Regression — seluruh `test_knowledge_*.py` tetap hijau, nol perubahan runtime endpoint.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §3 dan `T030`–`T033`.
- [x] Documentation consistency — `T034` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
