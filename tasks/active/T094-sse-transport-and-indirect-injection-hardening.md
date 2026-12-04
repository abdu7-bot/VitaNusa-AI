# T094 — SSE Transport Security & Indirect Prompt Injection Hardening

**Priority:** P8
**Class:** `CODE + TEST + DOC`
**State:** DONE
**Dependency:** T093
**Owner:** Antigravity
**Claimed at:** 2026-12-04T16:47:00Z
**Claimed files:** `backend/app/llm/injection_guard.py`, `backend/app/knowledge_base.py`, `backend/app/conversation_memory.py`, `backend/app/llm/prompts.py`, `backend/app/verification/safety_gate.py`, `backend/app/main.py`, `assets/js/modules/nusa-chat.js`, `backend/tests/test_sse_and_injection_hardening.py`, `tests/nusa-sse-hardening.test.mjs`, `tasks/active/T094-sse-transport-and-indirect-injection-hardening.md`, `tasks/TODO.md`, `tasks/audit/T094.jsonl`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T23:46:20+07:00
**Approval basis:** Instruksi eksplisit pemilik repository (`"selesai kan semuanya dan jangan ragu dan jangan berhenti sebelum selesai"`) untuk menuntaskan empat lapisan hardening nyata pada alur RAG, memori riwayat LLM, P6 safety gate, dan transport SSE backend/frontend tanpa melemahkan latensi jalur darurat maupun format markdown sah.
**Approved files/objective:** Menambahkan `backend/app/llm/injection_guard.py` serta sanitasi indirect prompt injection pada `knowledge_base.py`, `conversation_memory.py`, dan `prompts.py`; memperkuat `verification/safety_gate.py` terhadap injeksi frame/karakter kontrol; mengamankan frame SSE, panjang delta, `streamId`, urutan `seq`, dan proteksi `Last-Event-ID` pada `main.py` serta validasi kontrak SSE pada `nusa-chat.js`; menambahkan test negatif keamanan penuh.

---

## Objective

1. **Perlindungan Indirect Prompt Injection (`injection_guard.py`, `knowledge_base.py`, `conversation_memory.py`, `prompts.py`):** Menetralkan karakter kontrol terlarang (zero-width/bidi/C0) dan pola pengambilalihan instruksi/role/SSE pada snippet RAG serta riwayat percakapan sebelum masuk ke model lokal, serta memisahkan konteks data pasif dalam delimiter `<untrusted_reference_data>`.
2. **Penguatan P6 Pre-Release Safety Gate (`verification/safety_gate.py`):** Menolak jawaban draf yang menyisipkan garis perintah SSE palsu (`data:`, `event:`, `id:`, `retry:`) atau karakter bidi/kontrol terlarang dengan `block_and_replace`.
3. **Hardening Transport SSE & `Last-Event-ID` (`main.py`):** Whitelist event SSE (`status`, `delta`, `done`, `error`), `sanitize_sse_delta` (batas 512 karakter, bebas `\r`/kontrol/reserved line, tetap menjaga `\n` markdown sah via JSON escaping), validasi frame satu baris pada `_format_sse_event`, pengikatan `streamId` + nomor urut `seq`, dan `SseSessionSequenceLedger` untuk menolak `Last-Event-ID` cacat (`400`), replay atau lompatan (`409`).
4. **Validator Kontrak SSE Frontend (`assets/js/modules/nusa-chat.js`):** Menambahkan parsing `id:` pada `parseSseChunk` dan fungsi `validateSseDeltaEvent` yang memeriksa urutan `seq`, kecocokan `streamId`, ukuran per chunk/total, serta menolak karakter kontrol/reserved fields sebelum teks di-render aman tanpa `.innerHTML`.

## Acceptance criteria

- [x] `backend/tests/test_sse_and_injection_hardening.py` lulus seluruhnya (sanitasi delta, format frame whitelist, replay/gap/invalid `Last-Event-ID`, RAG/history injection, dan P6 transport gate).
- [x] `tests/nusa-sse-hardening.test.mjs` lulus seluruhnya (`parseSseChunk` + `validateSseDeltaEvent` menolak gap, replay, mismatch `streamId`, overshoot panjang, control/bidi/reserved fields, nol `.innerHTML =`).
- [x] Seluruh suite backend, CI smoke tests, frontend test (`test:android-pwa`, `test:anti-patterns`, `test:mandiri`, `test:firestore-rules` 65/65), Vite build (`dist/`), dan gate governance (`check_task_enforcement.py`, 230 test governance) lulus 100%.

## Validasi & Outcome log

- `backend/tests/test_sse_and_injection_hardening.py`: PASS.
- `tests/nusa-sse-hardening.test.mjs`: PASS.
- Suite backend penuh, smoke tests, Vite build, frontend/Firestore rules, dan governance diverifikasi setelah seluruh edit selesai.

## Review checklist

- [x] Scope — seluruh perubahan berada dalam daftar `Claimed files`.
- [x] Safety — jalur darurat tidak diberi delay artifisial, teks Arab/markdown sah tetap utuh, nol `.innerHTML`.
- [x] Regression — seluruh suite lama dan baru lulus.
- [x] Independent review (`independent-reviewer-antigravity`) PASS.
