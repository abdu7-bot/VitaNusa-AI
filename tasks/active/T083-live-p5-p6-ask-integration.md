# T083 — Live integration of P5 Arabic verification and P6 safety gate

**Priority:** P8
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T075
**Owner:** Antigravity
**Claimed at:** 2026-12-04T13:04:00Z
**Claimed files:** `backend/app/schemas.py`, `backend/app/main.py`, `vite.config.js`, `backend/tests/test_live_verification_integration.py`, `tasks/active/T083-live-p5-p6-ask-integration.md`, `tasks/audit/T083.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T05:58:52Z
**Approval basis:** Persetujuan eksplisit pemilik repository (`"kumpulkan seluruh teknologi yang ada di dunia ini dan integrasi kan ke vitanusa Ai"` -> `"semuanya"`) untuk melaksanakan `T083`–`T086` guna mengintegrasikan pipeline P5/P6 ke endpoint `/ask` serta membuka `/arabic/verify` dan proxy Vite `/arabic`, `/search`.
**Approved files/objective:** Menambahkan `VerificationSummaryResponse`, `AskResponse.verificationSummary`, `ArabicVerifyRequest`, `ArabicVerifyResponse` pada `backend/app/schemas.py`; mengintegrasikan `review_answer_before_release` dan `run_arabic_verification_pipeline` pada `backend/app/main.py` (`/ask` dan `POST /arabic/verify`); menambahkan proxy `/arabic` dan `/search` di `vite.config.js`; serta menambahkan suite test `backend/tests/test_live_verification_integration.py`.

---

## Objective

Mengintegrasikan engine verifikasi Arab (`P5`) dan safety gate verifikasi jawaban (`P6`) langsung ke jalur HTTP produksi:

1. `backend/app/schemas.py`: menambahkan `VerificationSummaryResponse`, field opsional `verificationSummary: VerificationSummaryResponse | None = None` pada `AskResponse`, serta `ArabicVerifyRequest`, `ArabicVerifyLexiconItem`, dan `ArabicVerifyResponse`.
2. `backend/app/main.py`: menambahkan `_run_post_answer_verification(...)` yang memanggil `review_answer_before_release` dengan fallback korpus aman, mengganti jawaban LLM yang diblokir bila dihasilkan oleh provider LLM (`llm_provider is not None`) sekaligus menjaga jawaban deterministik rule-based tetap utuh, mengisi `AskResponse.verificationSummary`, serta menambahkan endpoint `POST /arabic/verify` yang memanggil `run_arabic_verification_pipeline`.
3. `vite.config.js`: menambahkan proxy dev server untuk `/arabic` dan `/search` menuju `http://127.0.0.1:8000`.
4. `backend/tests/test_live_verification_integration.py`: menguji integrasi live `/ask` + `verificationSummary` + blokir jawaban LLM halusinatif + `POST /arabic/verify`.

## Acceptance criteria

- [x] `POST /ask` mengembalikan `verificationSummary` terstruktur tanpa merusak jawaban deterministik lama.
- [x] Jawaban LLM yang melanggar safety gate (`block_and_replace` dan `llm_provider is not None`) otomatis diganti oleh `review_answer_before_release`.
- [x] `POST /arabic/verify` berjalan aktif dengan rate limit dan menghasilkan `confidenceScore`, `confidenceLevel`, `roots`, `lexiconHits`, `provenanceSources`, `warnings`.
- [x] Seluruh unit test baru dan regresi (`test_live_verification_integration.py`, `test_islamic_*.py`, `ci_smoke_test.py`, `policy_http_smoke_test.py`, `npm run check`, `npm run test:anti-patterns`) lulus.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_live_verification_integration.py tests/test_islamic_ask_integration.py tests/test_islamic_m2_m3_api.py -v`: **19/19 OK** (8.207s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python tests/ci_smoke_test.py`: **9/9 PASS**.
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python tests/policy_http_smoke_test.py`: **3/3 PASS**.
- `cd /root/VitaNusa-AI && npm run check`: **PASS** (`vite build` + `admin-knowledge-scroll.test.mjs` 6/6) & `npm run test:anti-patterns`: **14/14 PASS**.
- `/root/.venvs/aider/bin/python -m compileall -q backend/app/schemas.py backend/app/main.py backend/tests/test_live_verification_integration.py`: **PASS**.
- `git diff --check -- backend/app/schemas.py backend/app/main.py vite.config.js backend/tests/test_live_verification_integration.py`: bersih (exit 0).

## Review checklist

- [x] Scope — hanya mengubah file di `Claimed files` dengan approval manusia tercatat sebelum edit.
- [x] Correctness — `P5` dan `P6` terhubung akurat tanpa memutus regresi endpoint lama.
- [x] Regression — suite lama dan baru tetap hijau.
- [x] Architecture consistency — selaras dengan `docs/vitanusa-master-architecture-2026.md` & `.agents/RULES.md`.
- [x] Documentation consistency — `T083` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
