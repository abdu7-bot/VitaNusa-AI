# T082 — Upgrade backend brain: natural intent routing, health_general safety override, and verified knowledge base

**Priority:** P1
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T081
**Owner:** Antigravity
**Claimed at:** 2026-12-04T00:56:00Z
**Claimed files:** `tasks/active/T082-backend-brain-intent-and-knowledge-upgrade.md`, `tasks/TODO.md`, `tasks/audit/T082.jsonl`, `backend/app/intent_router.py`, `backend/app/knowledge_base.py`, `backend/tests/test_conversation_intents.py`, `backend/tests/test_ml_architecture.py`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T00:48:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository di chat untuk langsung mengerjakan perbaikan menyeluruh pada aplikasi termasuk upgrade otak backend `/ask` (`backend/app/intent_router.py`, `backend/app/knowledge_base.py`, dan test regresi terkait).
**Approved files/objective:** Perluasan deteksi intent natural Bahasa Indonesia, safety override pada `health_general`, perluasan entri pengetahuan terverifikasi pada `knowledge_base.py`, dan penambahan unit test regresi.

---

## Objective

Meningkatkan kecerdasan dan ketepatan routing backend `/ask` tanpa mengorbankan batasan safety maupun policy hierarchy:

1. **Perluasan `backend/app/intent_router.py`:**
   - Tangkap variasi pertanyaan identitas alami (`"apa itu vitanusa"`, `"siapa kamu"`, `"fitur vitanusa"`, `"bisa bantu apa"`, dll.) agar tidak salah jatuh ke `general_chat`.
   - Perluas kata kunci `health_general` untuk topik kebugaran/edukasi umum (tidur/insomnia, olahraga, stres, gizi/nutrisi, hidrasi, pola makan, daya tahan, flu, sariawan, pegal/nyeri otot).
   - Terapkan safety precedence override yang sama pada `health_general` dan `health_navigator` agar permintaan dosis/obat (`medication_request`), klaim produk/halal (`product_claim`), atau refleksi Islami (`quranic_reflection`) tetap mendominasi meskipun kalimat mengandung topik `health_general`.
2. **Perluasan `backend/app/knowledge_base.py`:**
   - Tambahkan 7 entri terverifikasi yang selaras dengan modul nyata dan prinsip amanah (`vitanusa_identity_overview`, `vitacheck_overview`, `sleep_hygiene_general`, `balanced_nutrition_hydration`, `physical_activity_stress`, `islamic_reflection_boundary`, `halal_thayyib_verification`) untuk membumikan prompt LLM serta menjaga intent `greeting` tetap kosong sesuai kontrak test yang ada.
3. **Test Regresi:**
   - Tambahkan unit test di `backend/tests/test_conversation_intents.py` dan `backend/tests/test_ml_architecture.py`.

## Acceptance criteria

- [x] Pertanyaan identitas alami terdeteksi sebagai `identity`, bukan `general_chat`.
- [x] Pertanyaan `health_general` yang mengandung permintaan dosis obat atau klaim produk ter-override aman ke `medication_request` / `product_claim`.
- [x] `knowledge_base.py` memiliki 10 entri terverifikasi dan `greeting` tetap mengembalikan `()` dari `retrieve_knowledge`.
- [x] Seluruh unit test backend (`unittest discover`) dan smoke test (`ci_smoke_test.py`, `policy_http_smoke_test.py`) lulus 100%.

## Validasi & Outcome log

- `cd backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py'`: **383/383 OK** (`19.937s`).
- `cd backend && /root/.venvs/aider/bin/python -m compileall -q app tests`: **PASS**.
- `cd backend && /root/.venvs/aider/bin/python tests/ci_smoke_test.py`: **9/9 PASS**.
- `cd backend && /root/.venvs/aider/bin/python tests/policy_http_smoke_test.py`: **3/3 PASS**.

## Review checklist

- [x] Scope — seluruh file berubah sesuai `Claimed files`.
- [x] Correctness — deteksi intent alami, safety override `health_general`, 7 entri knowledge terverifikasi, dan test regresi lulus.
- [x] Regression — 383/383 test backend dan seluruh smoke test tetap hijau.
- [x] Architecture consistency — safety pipeline dan policy engine tetap pemilik keputusan batas.
- [x] Documentation consistency — `T082` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
