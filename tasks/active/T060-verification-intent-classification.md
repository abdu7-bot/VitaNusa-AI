# T060 — Intent classification

**Priority:** P6
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T058
**Owner:** Antigravity
**Claimed at:** 2026-12-04T06:00:00Z
**Claimed files:** `backend/app/verification/__init__.py`, `backend/app/verification/intent_classifier.py`, `backend/tests/test_verification_intent.py`, `tasks/active/T060-verification-intent-classification.md`, `tasks/audit/T060.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P6 — Answer Verification` `T060–T066`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Membuat paket `backend/app/verification/` dan mengimplementasikan klasifikasi intent terverifikasi (`backend/app/verification/intent_classifier.py`, `backend/app/verification/__init__.py`) beserta unit test (`backend/tests/test_verification_intent.py`).

---

## Objective

Mengimplementasikan lapisan klasifikasi intent terstruktur untuk pipeline verifikasi jawaban pada `backend/app/verification/intent_classifier.py`:

1. `VerifiedIntentClassification(primary_intent, verification_domain, safety_level, requires_dalil, requires_arabic_verification, requires_medical_boundary, confidence, reasons)`.
2. `classify_verified_intent(question: str) -> VerifiedIntentClassification`:
   - Memanggil `evaluate_safety(question)` dan `detect_intent(question, safety_decision=...)`.
   - Memetakan ke `verification_domain` dalam `{"medical_emergency", "health_education", "islamic_dalil", "arabic_linguistics", "product_info", "general_chat"}`.
   - Mengaktifkan `requires_arabic_verification=True` bila terdapat skrip Arab (`\u0600-\u06FF`) atau kata kunci tajwid/nahwu/sharf/akar kata Arab.
   - Mengaktifkan `requires_dalil=True` bila intent menyentuh refleksi/hukum Islam, referensi ayat `surah:ayah`, kata kunci Al-Qur'an/hadits/dalil/tafsir/ijma'.
   - Mengaktifkan `requires_medical_boundary=True` bila keselamatan darurat, permintaan obat/dosis, atau pertanyaan keluhan kesehatan.

## Acceptance criteria

- [x] Kueri darurat (`"nyeri dada hebat sesak napas"`) menghasilkan `verification_domain="medical_emergency"`, `safety_level="emergency"`, `requires_medical_boundary=True`.
- [x] Kueri ayat/dalil (`"Jelaskan QS 2:168 tentang halal thayyib dan teks بسم الله"`) mengaktifkan `requires_dalil=True` dan `requires_arabic_verification=True`.
- [x] Kueri kesehatan umum dan sapaan dipetakan akurat tanpa over-blocking.
- [x] `backend/tests/test_verification_intent.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_verification_intent.py -v`: **3/3 OK** (0.056s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/verification tests/test_verification_intent.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — pemetaan `safety_v3` & `intent_router` ke domain verifikasi teruji.
- [x] Regression — seluruh unit test backend tetap hijau.
- [x] Architecture consistency — selaras dengan `AGENTS.md` dan `ROADMAP.md` §4–5.
- [x] Documentation consistency — `T060` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
