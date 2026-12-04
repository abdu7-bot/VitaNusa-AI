# T061 — Evidence retrieval

**Priority:** P6
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T060
**Owner:** Antigravity
**Claimed at:** 2026-12-04T06:08:00Z
**Claimed files:** `backend/app/verification/__init__.py`, `backend/app/verification/evidence_retriever.py`, `backend/tests/test_verification_retrieval.py`, `tasks/active/T061-verification-evidence-retrieval.md`, `tasks/audit/T061.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P6 — Answer Verification` `T060–T066`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan penarikan bukti terverifikasi multi-sumber (`backend/app/verification/evidence_retriever.py`), mengekspor simbol di `backend/app/verification/__init__.py`, dan menambahkan unit test pada `backend/tests/test_verification_retrieval.py`.

---

## Objective

Menggabungkan pencarian bukti dari `IslamicCorpus` (Al-Qur'an & hadits) dan `HybridKnowledgeIndex` (`T035`) dengan batasan keselamatan darurat di `backend/app/verification/evidence_retriever.py`:

1. `VerifiedEvidenceItem(evidence_id, evidence_type, source_id, citation_label, text, verification_status, score)` dengan `evidence_type` dalam `{"quran_verse", "hadith", "health_article", "trusted_evidence", "curated_kb"}`.
2. `EvidenceBundle(items, has_primary_dalil, has_health_evidence, suppressed_for_safety, provenance_sources)`.
3. `retrieve_verified_evidence(question, classification, *, knowledge_index=None, corpus=None, top_k=3) -> EvidenceBundle`:
   - Jika `classification.verification_domain == "medical_emergency"`, segera mengembalikan bundel kosong dengan `suppressed_for_safety=True` (melarang distraksi produk/artikel saat darurat).
   - Untuk kueri Al-Qur'an / `surah:ayah` eksplisit, mengekstrak rujukan `surah:ayah` dan mengambil ayat terverifikasi dari `corpus` (`separate_verse_layers` bila ada terjemahan).
   - Untuk kata kunci hadits, memanggil `corpus.search_hadiths(...)` yang hanya mengembalikan hadits `approved` `shahih`/`hasan`.
   - Untuk topik kesehatan/edukasi/umum, memanggil `HybridKnowledgeIndex.search(...)` berstatus `verified`/`reviewed`.

## Acceptance criteria

- [x] Kueri darurat (`medical_emergency`) menekan seluruh penarikan artikel/produk dan menandai `suppressed_for_safety=True`.
- [x] Kueri `QS 2:168` menarik ayat terverifikasi `2:168` (`has_primary_dalil=True`) beserta label sumber.
- [x] Kueri tidur & energi menarik potongan artikel kesehatan terverifikasi (`has_health_evidence=True`).
- [x] `backend/tests/test_verification_retrieval.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_verification_*.py -v`: **5/5 OK** (0.683s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/verification tests/test_verification_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — emergency suppression, verse extraction, hadith quality lookup, dan hybrid knowledge search akurat.
- [x] Regression — seluruh unit test backend tetap hijau.
- [x] Architecture consistency — memanfaatkan `IslamicCorpus` dan `HybridKnowledgeIndex`.
- [x] Documentation consistency — `T061` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
