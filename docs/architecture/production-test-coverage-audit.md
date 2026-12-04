# Audit Cakupan Test Produksi VitaNusa AI (`T070`)

> **Task:** `T070` (`DOC + TEST`)
> **Basis Audit:** Inventaris langsung seluruh berkas uji pada `backend/tests/`, `tests/governance/`, dan `tests/*.mjs` per `2026-12-04`.

---

## 1. Ringkasan Cakupan Lintas Layer

| Layer / Domain | Jumlah Berkas Uji | Cakupan Utama | Status Terbaru |
|---|---:|---|---|
| **Backend Core, Security, Policy & LLM/Search** | 21 modul (`test_*.py`) + 2 *smoke scripts* (`ci_smoke_test.py`, `policy_http_smoke_test.py`) | Keamanan HTTP/SSRF/middleware, `safety_v3` (`v2`, `v3`, `v31`), `PolicyEngine`, `intent_router`, `health_navigator`, LLM/search guard & Ollama live adapter | Hijau (`439/439` total backend unit test + `9/9` & `3/3` HTTP smoke) |
| **Knowledge Engine (`P3`)** | 5 modul (`test_knowledge_*.py`) | Metadata schema (`T031`), provenance (`T032`), deduplication (`T033`), structured HTML/Markdown chunking (`T034`), hybrid BM25 + TF-IDF retrieval (`T035`) | Hijau |
| **Islamic Knowledge Layer (`P4`)** | 12 modul (`test_islamic_*`, `test_quran_*`, `test_hadith_*`, `test_tafsir_*`, `test_scholarly_*`) | Korpus read-only 6.236 ayat & 24.809 hadits `approved`, validasi skrip Arab (`T041`), pemisahan Arab/terjemahan (`T042`), audit hadits (`T043`), tafsir (`T044`), ijma'/ikhtilaf (`T045`), conflict detection (`T046`) | Hijau |
| **Arabic Verification (`P5`)** | 9 modul (`test_arabic_*.py`) | Normalisasi Unicode (`T050`), pencocokan persis (`T051`), tokenisasi (`T052`), lemma/root (`T053`), sharf (`T054`), nahwu (`T055`), kamus (`T056`), semantik (`T057`), confidence pipeline (`T058`) | Hijau |
| **Answer Verification (`P6`)** | 7 modul (`test_verification_*.py`) | Intent domain (`T060`), evidence retrieval (`T061`), claim mapping (`T062`), citation-first (`T063`), epistemic separation (`T064`), uncertainty (`T065`), safety gate (`T066`) | Hijau |
| **Governance & Provider Router (`P2` & Contracts)** | 19 modul (`tests/governance/test_*.py`) | Registry, health, quota, retry, circuit breaker, Kilo & adapters (`25/25`), corpus builder (`T014`/`IS004B`), audit enforcement, task parser | Hijau (`229/229`) |
| **Frontend UI, PWA, Rules & Anti-Patterns** | 15 modul (`tests/*.mjs`) | Admin auth & scroll, Nusa Agent UI, Quran Explorer, VitaCheck history, VitaGame, PWA manifest/SW, Firestore rules, anti-pattern sanitization | Tersedia (`npm run check` & `test:anti-patterns` hijau) |

Total sebelum penambahan modul `P7` (`T070`–`T075`): **54** berkas `backend/tests/test_*.py`, **2** *smoke scripts*, **19** `tests/governance/test_*.py`, dan **15** `tests/*.mjs` (**90 berkas uji** di seluruh repository).

---

## 2. Daftar Modul Wajib per Kategori Risiko

1. **Keamanan & Batas Otoritas:** `test_backend_security.py`, `test_security_hardening.py`, `test_security_middleware.py`, `test_search_ssrf.py`, `test_search_runtime_security.py`, `test_emergency_gate_v2.py`, `test_emergency_gate_v3.py`, `test_emergency_gate_v31.py`, `test_policy_engine.py`.
2. **Integrasi API & Smoke Gate:** `ci_smoke_test.py`, `policy_http_smoke_test.py`, `test_islamic_ask_integration.py`, `test_islamic_m2_m3_api.py`.
3. **Verifikasi Keilmuan & Sumber Primer:** `test_knowledge_retrieval.py`, `test_quran_validator.py`, `test_islamic_text_separation.py`, `test_islamic_conflict_detector.py`, `test_arabic_pipeline.py`, `test_verification_safety_gate.py`.

---

## 3. Celah Produksi yang Ditutup oleh `T071`–`T075`

1. `T071` — Suite regresi terpadu *end-to-end* khusus skenario adversarial & kanonikal bahasa Arab (`P5`).
2. `T072` — Suite regresi rantai penuh sitasi, SHA-256 provenance, pemisahan dalil/analisis, dan gerbang pra-rilis (`P3 + P4 + P6`).
3. `T073` — Endpoint & metrik observabilitas kesehatan produksi (`GET /health/dashboard`).
4. `T074` — Verifikasi otomatis *backup & recovery* SQLite `islamic_core.sqlite` beserta deteksi korupsi checksum.
5. `T075` — *End-to-end autonomous smoke runner* mencakup seluruh stack siap rilis.
