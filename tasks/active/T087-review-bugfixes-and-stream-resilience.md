# T087 — Deep review bugfixes and SSE/embedding/PWA test resilience

**Priority:** P8
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T086
**Owner:** Antigravity
**Claimed at:** 2026-12-04T13:47:30Z
**Claimed files:** `assets/js/modules/nusa-voice.js`, `assets/js/modules/nusa-chat.js`, `backend/app/main.py`, `backend/app/knowledge/retrieval.py`, `tests/pwa-manifest.test.mjs`, `backend/tests/test_ask_stream.py`, `backend/tests/test_knowledge_embeddings.py`, `tests/nusa-voice-and-stream.test.mjs`, `tasks/active/T087-review-bugfixes-and-stream-resilience.md`, `tasks/audit/T087.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T13:34:38+07:00
**Approval basis:** Perintah eksplisit pemilik repository (`"silahkan riview ulang.lalu temukan bugnya.setelahbitu langsung merge ke origin main.lalu review ulang seluruh kode yang ada di origin main.lalu maksimalkan."`) untuk meninjau, memperbaiki bug yang ditemukan, menggabungkan ke `origin/main`, meninjau ulang `origin/main`, dan memaksimalkan kualitas kode.
**Approved files/objective:** Memperbaiki callback/reset TTS pada `assets/js/modules/nusa-voice.js`; menambahkan pembatalan in-flight `AbortController` dan flush `delta` akhir serta sinkronisasi tombol TTS pada `assets/js/modules/nusa-chat.js`; menambahkan SSE keepalive & pembersihan task terputus pada `POST /ask/stream` di `backend/app/main.py`; menambahkan circuit breaker pada dense embedding per-chunk di `backend/app/knowledge/retrieval.py`; menyelaraskan `tests/pwa-manifest.test.mjs` dengan 5 shortcut di `manifest.webmanifest`; serta menambah regresi test di `backend/tests/test_ask_stream.py`, `backend/tests/test_knowledge_embeddings.py`, dan `tests/nusa-voice-and-stream.test.mjs`.

---

## Objective

Memperbaiki 5 bug nyata yang ditemukan saat peninjauan ulang menyeluruh sebelum merge/push ke `origin/main`:

1. `assets/js/modules/nusa-voice.js` & `assets/js/modules/nusa-chat.js`: sinkronisasi callback `onEnd` antara `speak()` dan `stopAllSpeech()` agar tombol `"⏹️ Hentikan"` kembali menjadi `"🔊 Dengarkan"` saat pemutaran selesai, error, atau dihentikan paksa.
2. `assets/js/modules/nusa-chat.js`: menambahkan `activeAbortController` saat pertanyaan baru diajukan atau chat di-reset (`resetChat()`), mempropagasi `signal` ke `fetchJsonWithTimeout`, serta memproses `delta` tersisa saat stream selesai (`buffer.trim()`).
3. `backend/app/main.py`: menambahkan loop tunggu asinkron ber-heartbeat `: keepalive\n\n` di `POST /ask/stream` serta pembatalan task saat klien terputus (`is_disconnected()`).
4. `backend/app/knowledge/retrieval.py`: memeriksa cache terlebih dahulu sebelum memanggil Ollama per-chunk dan mengaktifkan *circuit breaker* setelah 2 kegagalan berturut-turut agar kueri tetap cepat bila layanan embedding terputus di tengah eksekusi.
5. `tests/pwa-manifest.test.mjs`: menyelaraskan ekspektasi test shortcut PWA dengan `manifest.webmanifest` saat ini (`5` shortcut termasuk `'Main VitaGame Jejak Amanah'`).

## Acceptance criteria

- [x] `voiceController.speak(text, { onEnd })` memanggil `onEnd` tepat satu kali saat selesai/error/stop.
- [x] `nusa-chat.js` membatalkan permintaan jaringan in-flight lewat `AbortController` dan memproses event `delta` maupun `done` di tail buffer.
- [x] `POST /ask/stream` mengirim heartbeat `: keepalive` bila backend lambat dan membatalkan task saat klien terputus.
- [x] `HybridKnowledgeIndex.search()` memutus circuit Ollama setelah 2 kegagalan berturut-turut pada chunk yang belum ter-cache.
- [x] `npm run test:android-pwa`, `node --test tests/nusa-voice-and-stream.test.mjs`, `npm run check`, `npm run test:anti-patterns`, dan suite backend relevan lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_ask_stream.py tests/test_knowledge_embeddings.py tests/test_knowledge_retrieval.py tests/test_live_verification_integration.py -v`: **15/15 OK** (8.217s).
- `cd /root/VitaNusa-AI && npm run test:android-pwa`: **50/50 PASS** (`pwa-manifest.test.mjs`, `pwa-install.test.mjs`, `nusa-agent.test.mjs`, `share-target.test.mjs`, `service-worker.test.mjs`).
- `cd /root/VitaNusa-AI && node --test tests/nusa-voice-and-stream.test.mjs`: **4/4 PASS**.
- `cd /root/VitaNusa-AI && npm run check`: **PASS** (`vite build` + `admin-knowledge-scroll.test.mjs` 6/6) & `npm run test:anti-patterns`: **14/14 PASS**.
- `git diff --check -- assets/js/modules/nusa-voice.js assets/js/modules/nusa-chat.js backend/app/main.py backend/app/knowledge/retrieval.py tests/pwa-manifest.test.mjs backend/tests/test_ask_stream.py backend/tests/test_knowledge_embeddings.py tests/nusa-voice-and-stream.test.mjs`: bersih (exit 0).

## Review checklist

- [x] Scope — hanya menyentuh file di `Claimed files` (tidak menyentuh file concurrent VitaGame).
- [x] Correctness — seluruh 5 perbaikan bug & unit test terverifikasi.
- [x] Regression — suite frontend, backend, dan anti-pattern tetap hijau.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
