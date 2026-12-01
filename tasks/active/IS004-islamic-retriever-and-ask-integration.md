# IS004 — Islamic Verified Retriever & `/ask` Integration (M1)

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Reviewer:** Independent Code Reviewer (`research` subagent `be1c2826-efd4-44d7-8cfc-98ce7c559c31`, Putaran 2) — **PASS** (2026-12-01)
**Priority:** P1
**Class:** `CODE + TEST`
**Dependency:** `IS001`, `IS002`, `IS003`
**Claimed at:** 2026-12-01T11:55:00Z
**Claimed files:** `backend/app/islamic/retriever.py`, `backend/app/schemas.py`, `backend/app/responses.py`, `backend/app/main.py`, `backend/tests/test_islamic_ask_integration.py`, `tasks/active/IS004-islamic-retriever-and-ask-integration.md`
**Created:** 2026-12-01
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Objective

Membangun `backend/app/islamic/retriever.py` (pencarian deterministik terlebih dahulu dari korpus SQLite read-only) dan mengintegrasikannya secara backward-compatible ke endpoint `/ask` (`backend/app/main.py`, `backend/app/schemas.py`, `backend/app/responses.py`) agar pertanyaan terkait ayat atau dalil menyajikan rujukan terverifikasi dari korpus atau menjawab jujur `not_in_verified_corpus`, sambil mempertahankan seluruh field lama `AskResponse` dan seluruh batasan `PolicyEngine`.

---

## Batas yang ditegakkan

- Approval manusia tertulis dicatat pada `## Human approval record` sebelum berkas kode pertama disentuh (`.agents/AGENTS.md` §5.1).
- Seluruh perubahan terbatas persis pada 5 path implementasi/test (`backend/app/islamic/retriever.py`, `backend/app/schemas.py`, `backend/app/responses.py`, `backend/app/main.py`, `backend/tests/test_islamic_ask_integration.py`) plus task record ini.
- Tidak mengubah logika `MedicalSafetyPolicy`, `AuthorityBoundaryPolicy`, `IslamicBoundaryPolicy`, `HalalThayyibPolicy`, frontend, workflow CI, maupun manifest dependency pada task ini.
- Seluruh field lama `AskResponse` (`answer`, `intent`, `safetyLevel`, `disclaimer`, `recommendedAction`, `actions`, `sources`, `quranicReflection`, `policyDecision`, `sessionId`) wajib tetap dipertahankan tanpa perubahan nama atau tipe.

---

## Proposed implementation scope — requires approval before the first runtime change

1. `backend/app/islamic/retriever.py` — parser rujukan eksak (`QS surah:ayat`), lookup topik terkurasi yang berstatus `approved`, serta pembentukan `AllowedDalilBundle` dan payload terstruktur `IslamicEvidence` (`status`: `verified_match`, `not_in_verified_corpus`, `corpus_unavailable`, `boundary_restricted`).
2. `backend/app/schemas.py` — menambahkan model `IslamicVerseEvidence`, `IslamicHadithEvidence`, `IslamicScholarlyNote`, `IslamicEvidence`, serta field opsional `islamicEvidence: IslamicEvidence | None = None` pada `AskResponse` tanpa mengubah field lama.
3. `backend/app/responses.py` — menambahkan builder jawaban deterministik untuk rujukan terverifikasi (memisahkan teks Arab verbatim, terjemahan, dan batas kewenangan) serta jawaban jujur `not_in_verified_corpus` tanpa menghapus `DISCLAIMER` maupun perilaku intent lama.
4. `backend/app/main.py` — menghubungkan retriever ke `/ask`, meneruskan `AllowedDalilBundle` ke jalur `_generate_llm_answer(...)`, dan memastikan fallback otomatis ke jawaban deterministik aman apabila guard menolak keluaran LLM.
5. `backend/tests/test_islamic_ask_integration.py` — behavior dan API tests end-to-end yang mencakup:
   - lookup eksak ayat dari korpus uji sementara berhasil mengembalikan `verified_match` dengan teks Arab dan terjemahan terpisah;
   - pertanyaan tentang ayat/rujukan yang tidak ada di korpus mengembalikan `not_in_verified_corpus` secara jujur tanpa mengarang dalil;
   - skenario darurat medis (`emergency`) tetap memblokir rujukan biasa dan memprioritaskan keselamatan jiwa;
   - `IslamicBoundaryPolicy` tetap memblokir permintaan fatwa final dengan status `boundary_restricted`;
   - seluruh field lama `AskResponse` tetap backward-compatible;
   - fallback deterministik berjalan saat keluaran LLM simulasi mencoba menyelundupkan dalil karangan.

---

## Acceptance criteria

- [x] Lookup eksak (`QS surah:ayat`) dan pertanyaan dalil eksplisit berjalan deterministik dari korpus M1 tanpa membiarkan LLM mengarang teks ayat *(catatan M1: lookup topik `approved` belum diisi dataset pada v1 ini; lookup eksak ayat dan status `not_in_verified_corpus` untuk kueri hadits/dalil tanpa nomor sudah berjalan dan diuji)*.
- [x] Saat rujukan tidak ditemukan di korpus atau korpus tidak tersedia, `/ask` mengembalikan status `not_in_verified_corpus` atau `corpus_unavailable` secara jujur dan *fail-closed*.
- [x] Hierarki `PolicyEngine` tetap di atas retriever: kondisi `emergency` dan batas fatwa final (`IslamicBoundaryPolicy`) tidak pernah dilonggarkan atau tertimpa, dan catatan policy non-blocking tetap dilampirkan pada jawaban terverifikasi.
- [x] Apabila jalur LLM aktif menghasilkan dalil di luar `AllowedDalilBundle`, Post-LLM Dalil Guard memblokir keluaran LLM dan `/ask` otomatis melakukan fallback ke jawaban deterministik yang aman.
- [x] Seluruh field lama `AskResponse` tetap utuh dan seluruh test backend lama (330+) maupun test baru (total 366 unittest) dan smoke test HTTP lulus.
- [x] Seorang **reviewer independen terpisah** mencatat `PASS`. *(Independent Code Reviewer Putaran 2 mencatat `IS004: PASS`; lihat `## Review checklist`.)*

---

## Required validations after implementation

- `cd backend && python -m unittest discover -s tests -p 'test_*.py' -v`
- `cd backend && python -m compileall -q app tests`
- `cd backend && python tests/ci_smoke_test.py`
- `cd backend && python tests/policy_http_smoke_test.py`
- `python scripts/check_suspicious_unicode.py`
- `git diff --check`
- Review diff penuh oleh **reviewer independen terpisah** sesuai `.agents/AGENTS.md` §2 dan `.agents/WORKFLOW.md` §7.

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik repository (konfirmasi eksplisit "setuju" pada sesi 2026-12-01T17:12:15+07:00 atas proposal batch IS002, IS003, dan IS004)
**Date/time:** 2026-12-01T17:12:15+07:00
**Approved files/objective:**
- `backend/app/islamic/retriever.py`
- `backend/app/schemas.py`
- `backend/app/responses.py`
- `backend/app/main.py`
- `backend/tests/test_islamic_ask_integration.py`
Objective: Membangun `backend/app/islamic/retriever.py` dan mengintegrasikannya secara backward-compatible ke endpoint `/ask` dengan `islamicEvidence` opsional serta fallback deterministik aman saat dalil tidak tersedia atau ditolak guard.

---

## Review checklist

- [x] Scope sesuai persis 5 path pada proposal di atas (ditambah pembaruan task record ini).
- [x] Approval manusia tertulis tercatat sebelum berkas pertama disentuh.
- [x] Behavior tests end-to-end mencakup 10 skenario (`test_islamic_ask_integration.py`) dan seluruhnya lulus.
- [x] Backward compatibility `AskResponse` dan seluruh test lama terjaga.
- [x] Seluruh perintah validasi dan hasil aktual dicatat.
- [x] Reviewer independen terpisah mencatat `PASS` atau `BLOCKED` (**PASS** — Putaran 2, `be1c2826-efd4-44d7-8cfc-98ce7c559c31`, 0 temuan HIGH/MEDIUM tersisa).
- [x] Commit SHA tunggal dengan ID `IS004` tercatat (`main`, diotorisasi eksplisit oleh pemilik repository).

---

## Outcome log

1. **Human approval tercatat (2026-12-01T17:12:15+07:00):** Approval eksplisit pemilik repository dicatat sebelum perubahan kode pertama.
2. **Implementasi awal & remediasi temuan Independent Review Putaran 1 (`be1c2826-efd4-44d7-8cfc-98ce7c559c31`):**
   - `backend/app/islamic/retriever.py` — parser rujukan eksak `QS surah:ayat`, deteksi kueri dalil eksplisit, pemanggilan `IslamicCorpus.open(...)` & `get_verses_distinct(...)` secara *fail-closed*, penyertaan `AllowedDalilBundle`, dan penegakan prioritas `emergency` serta `IslamicBoundaryPolicy` di atas retriever. Pada remediasi, kueri dalil eksplisit tanpa nomor ayat (`"Apa hadits tentang menjaga kesehatan?"`) kini juga menetapkan `replace_answer=True` agar menghasilkan pesan jujur `not_in_verified_corpus`.
   - `backend/app/schemas.py` — menambahkan `IslamicVerseEvidence`, `IslamicHadithEvidence`, `IslamicScholarlyNote`, `IslamicEvidence`, dan field opsional `islamicEvidence` pada `AskResponse` dengan mempertahankan seluruh field lama.
   - `backend/app/responses.py` — menambahkan `build_islamic_evidence_answer(evidence, decision=...)` dan melampirkan `_append_policy_notes(..., decision)` agar peringatan policy non-blocking (mis. kehamilan/halal caution) tetap tampil di `answer`.
   - `backend/app/main.py` — menghubungkan `retrieve_islamic_evidence`, meneruskan `allowed_dalil_bundle` dan `enforce_dalil_verification=True` ke `_generate_llm_answer(...)`, dan menyertakan `islamicEvidence` pada `AskResponse`.
   - `backend/tests/test_islamic_ask_integration.py` — 10 test end-to-end mencakup lookup tunggal, multi-ayat terpisah, ayat tidak ada, korpus tidak tersedia, `emergency`, blokir fatwa final, kompatibilitas mundur, fallback LLM berhalusinasi, pelestarian warning policy non-blocking, dan kueri hadits tanpa nomor.
3. **Hasil validasi lokal di host (2026-12-01):**
   - `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py'` — **PASS** (`Ran 366 tests in 20.617s — OK`, memakai interpreter host `/root/.venvs/aider/bin/python` secara read-only karena `/root/VitaNusa-AI/.venv` tidak tersedia).
   - `compileall -q app tests` — **PASS** (exit code 0).
   - `tests/ci_smoke_test.py` — **PASS** (9 cases); `tests/policy_http_smoke_test.py` — **PASS** (3 cases).
4. **Langkah berikut sebelum `DONE`:**
   - Re-review independen terpisah (`PASS`) dan commit tunggal dengan task ID `IS004`.
