# T085 — Real-time SSE streaming (`/ask/stream`) and local Voice AI + streaming chat UI

**Priority:** P8
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T084
**Owner:** Antigravity
**Claimed at:** 2026-12-04T13:11:30Z
**Claimed files:** `backend/app/main.py`, `backend/tests/test_ask_stream.py`, `assets/js/modules/nusa-voice.js`, `assets/js/modules/nusa-chat.js`, `assets/css/nusa-agent.css`, `tests/nusa-voice-and-stream.test.mjs`, `tasks/active/T085-sse-streaming-and-voice-ui.md`, `tasks/audit/T085.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T05:58:52Z
**Approval basis:** Persetujuan eksplisit pemilik repository (`"kumpulkan seluruh teknologi yang ada di dunia ini dan integrasi kan ke vitanusa Ai"` -> `"semuanya"`) untuk melaksanakan `T083`–`T086` dengan arsitektur 100% lokal (SSE streaming FastAPI + Web Speech API browser STT/TTS tanpa biaya API eksternal).
**Approved files/objective:** Menambahkan `_compute_ask_response` & endpoint `POST /ask/stream` pada `backend/app/main.py` (`backend/tests/test_ask_stream.py`), membuat `assets/js/modules/nusa-voice.js`, memperbarui `assets/js/modules/nusa-chat.js` & `assets/css/nusa-agent.css` untuk progressive SSE streaming, lencana `verificationSummary` aman berbasis DOM (`textContent`), serta kontrol suara opsional (`tests/nusa-voice-and-stream.test.mjs`).

---

## Objective

Menghadirkan pengalaman respons progresif real-time (`Server-Sent Events`) dan antarmuka suara 100% lokal di browser:

1. `backend/app/main.py`: mengekstrak logika `/ask` ke `async def _compute_ask_response(request: AskRequest) -> AskResponse` dan menambahkan endpoint `POST /ask/stream` (`StreamingResponse` `text/event-stream` dengan event `status`, `delta`, dan `done`).
2. `backend/tests/test_ask_stream.py`: memverifikasi urutan event SSE (`status` -> `delta` -> `done`), kelengkapan `AskResponse`, serta penjagaan HTTP 400 untuk pertanyaan kosong.
3. `assets/js/modules/nusa-voice.js`: controller suara 100% lokal memakai native browser Web Speech API (`SpeechRecognition`/`webkitSpeechRecognition` dan `speechSynthesis` `id-ID`), pembersihan Markdown untuk TTS (`stripMarkdownForSpeech`), dan deteksi fitur aman.
4. `assets/js/modules/nusa-chat.js` & `assets/css/nusa-agent.css`: menaikkan `BACKEND_TIMEOUT_MS` ke `60000`, memprioritaskan endpoint same-origin `/ask` & `/ask/stream`, mengekspor `parseSseChunk`, menampilkan progres SSE + lencana `verificationSummary` aman tanpa `innerHTML`, serta menyambungkan tombol suara bila didukung browser.
5. `tests/nusa-voice-and-stream.test.mjs`: menguji parser SSE, rendering `verificationSummary`, fallback suara browser tanpa error di Node, serta pembersihan Markdown TTS.

## Acceptance criteria

- [x] `POST /ask/stream` mengembalikan header `text/event-stream` dengan event `status`, `delta`, dan `done` yang membawa JSON `AskResponse` utuh.
- [x] `nusa-voice.js` aman dijalankan di environment tanpa Web Speech API dan bebas `innerHTML`.
- [x] `nusa-chat.js` mempertahankan 100% perilaku lama sekaligus mendukung streaming progresif dan fallback aman ke `/ask` -> mesin lokal.
- [x] Seluruh test (`test_ask_stream.py`, `nusa-voice-and-stream.test.mjs`, `nusa-agent.test.mjs`, `npm run check`, `npm run test:anti-patterns`) lulus.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_ask_stream.py tests/test_live_verification_integration.py -v`: **5/5 OK** (2.228s).
- `cd /root/VitaNusa-AI && node --test tests/nusa-voice-and-stream.test.mjs tests/nusa-agent.test.mjs`: **15/15 PASS**.
- `cd /root/VitaNusa-AI && npm run check`: **PASS** (`vite build` + `admin-knowledge-scroll.test.mjs` 6/6) & `npm run test:anti-patterns`: **14/14 PASS**.
- `git diff --check -- backend/app/main.py backend/tests/test_ask_stream.py assets/js/modules/nusa-voice.js assets/js/modules/nusa-chat.js assets/css/nusa-agent.css tests/nusa-voice-and-stream.test.mjs`: bersih (exit 0).

## Review checklist

- [x] Scope — hanya menyentuh file pada `Claimed files` dengan human approval tercatat sebelum edit.
- [x] Correctness — streaming SSE, parser chunk, lencana verifikasi, dan Voice AI aman.
- [x] Regression — suite lama dan baru tetap hijau tanpa `innerHTML` maupun anti-pattern.
- [x] Architecture consistency — selaras dengan aturan keamanan frontend & safety gate backend.
- [x] Documentation consistency — `T085` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
