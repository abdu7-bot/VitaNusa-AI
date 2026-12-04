# T062 — Claim-to-source mapping

**Priority:** P6
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T061
**Owner:** Antigravity
**Claimed at:** 2026-12-04T06:16:00Z
**Claimed files:** `backend/app/verification/__init__.py`, `backend/app/verification/claim_mapper.py`, `backend/tests/test_verification_claim_mapper.py`, `tasks/active/T062-verification-claim-mapper.md`, `tasks/audit/T062.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P6 — Answer Verification` `T060–T066`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan pemetaan klaim jawaban ke bukti sumber (`backend/app/verification/claim_mapper.py`), mengekspor simbol di `backend/app/verification/__init__.py`, dan menambahkan unit test pada `backend/tests/test_verification_claim_mapper.py`.

---

## Objective

Memetakan setiap kalimat klaim faktual dalam draf jawaban ke daftar `VerifiedEvidenceItem` pada `EvidenceBundle` untuk mendeteksi klaim tak berdasar:

1. `MappedClaim(claim_text, supported, matched_evidence_ids, overlap_score, citation_markers)`.
2. `ClaimMappingReport(mapped_claims, supported_ratio, unsupported_claims, has_ungrounded_factual_claims)`.
3. `map_claims_to_evidence(answer_text, evidence_bundle, *, min_overlap=0.20) -> ClaimMappingReport`:
   - Memecah `answer_text` menjadi kalimat klaim sambil melewati sapaan umum dan catatan disclaimer amanah standar.
   - Mengekstrak penanda sitasi (`[1]`, `[2]`, `[Rujukan: ...]`) dan menghitung *overlap* token bermakna (`len >= 3`, non-stopword Indonesia) antara klaim dengan setiap item `evidence_bundle.items` (`text + citation_label`).
   - Menandai klaim dengan `overlap_score >= min_overlap` sebagai `supported=True`, menghitung `supported_ratio`, serta mendaftar `unsupported_claims` dan flag `has_ungrounded_factual_claims`.

## Acceptance criteria

- [x] Kalimat jawaban yang berdasar bukti memperoleh `supported=True`, `matched_evidence_ids` terisi, dan `citation_markers` tercatat bila ada.
- [x] Klaim faktual mengada-ada yang tidak memiliki irisan bukti ditandai `supported=False` dan masuk `unsupported_claims`.
- [x] Salam/disclaimer singkat tidak salah dihitung sebagai klaim tak berdasar.
- [x] `backend/tests/test_verification_claim_mapper.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_verification_*.py -v`: **6/6 OK** (0.687s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/verification tests/test_verification_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — tokenisasi klaim, overlap scoring, pengecualian greeting/disclaimer, dan ratio akurat.
- [x] Regression — seluruh unit test verification tetap hijau.
- [x] Architecture consistency — memanfaatkan `EvidenceBundle` (`T061`).
- [x] Documentation consistency — `T062` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
