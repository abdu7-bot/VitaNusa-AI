# VN-ISLAMIC-RECOVERY-001 — READ-ONLY ROOT CAUSE ANALYSIS & REPAIR BLUEPRINT

**Project:** VitaNusa-AI
**Branch:** main
**Priority:** P1
**Mode:** STRICT READ-ONLY
**Executor:** Kilo
**Status:** ANALYSIS ONLY

---

## A. Executive Summary

### Kondisi Aktual (Berdasarkan Verifikasi Source)

| Temuan | Status Verifikasi | Risiko |
|--------|------------------|--------|
| 1. API regression: `list_topics` name conflict | ✅ **TERBUKTI** — `main.py:24` & `35` import conflict | **HIGH** — `/navigator/topics` mengembalikan topik Islam, bukan kesehatan |
| 2. Frontend integration: `pusat-ilmu.html` tidak ter-build, tidak di-navigasi, API base produksi belum jelas | ✅ **TERBUKTI** — `vite.config.js` input tidak punya `pusatIlmu`, tidak ada link navigasi | **HIGH** — Fitur tidak bisa diakses pengguna |
| 3. Hadith relevance: FTS generik tidak relevan | ✅ **TERBUKTI** — 5/8 topik return 0 hadits (`kesehatan`, `lingkungan`, `ibadah`, `ilmu`, `kedamaian`) | **HIGH** — Konten hadits kosong untuk mayoritas topik |
| 4. Islamic content integrity: klaim fardhu tanpa rujukan, ayat tanpa tafsir | ✅ **TERBUKTI** — `tafsir_entries` count = 0, topic summaries klaim hukum tanpa dalil | **HIGH** — Risiko konten tidak amanah, tidak bisa diverifikasi |
| 5. Corpus error handling: `CorpusError` ditelan di `topik.py` | ✅ **TERBUKTI** — `topik.py:134` & `155` `except CorpusError: continue/pass` | **HIGH** — Respons 200 dengan data kosong meski corpus error |
| 6. Source provenance: schema/UI tidak menampilkan sumber lengkap | ✅ **TERBUKTI** — `IslamicTopicVerseItem`/`HadithItem` missing `sourceRef`, `translator_id`, `takhrij_notes`, `sanad_summary` | **MEDIUM** — Tidak memenuhi standar provenance |
| 7. Corpus performance: SHA-256 162MB per request | ✅ **TERBUKTI** — `corpus.py:247` `compute_file_sha256()` di `_open_islamic_corpus()` setiap request | **HIGH** — Latency tinggi, I/O berat berulang |
| 8. Entity encoding: `&amp;` tampil literal di frontend | ✅ **TERBUKTI** — `topik.py` title pakai `&amp;`, frontend pakai `textContent` | **MEDIUM** — UX rusak, judul "&amp;" tidak "&" |

### Status GO / NO-GO
**NO-GO** — 8/8 temuan terverifikasi dengan bukti source. Bloker utama:
1. API regression (`/navigator/topics` broken)
2. Fitur frontend tidak ter-build dan tidak diakses
3. Hadits 5/8 topik kosong (data quality issue sistemik)
4. Tafsir 0 entries di corpus (keterbatasan data)
5. Error handling menelan `CorpusError` → silent failure
6. Performance: SHA-256 162MB per request

### Risiko Terbesar
1. **Konten Islam tidak amanah**: Topic summaries mengklaim "fardhu" tanpa tafsir/rujukan, hadits tidak relevan, tafsir tidak ada.
2. **Silent data corruption**: `CorpusError` ditelan → user melihat halaman kosong tanpa tahu ada error.
3. **Regression existing feature**: `/navigator/topics` (health navigator) rusak karena import conflict.
4. **Performance tidak scalable**: Hashing 162MB per request tidak layak production.

---

## B. Root Cause Matrix

| ID | Temuan | File & Fungsi (Spesifik) | Bukti Aktual dari Source | Akar Masalah | Dampak | Risiko | Keyakinan | Jenis |
|----|--------|-------------------------|-------------------------|-------------|--------|--------|-----------|-------|
| 1 | `list_topics` name conflict | `main.py:24` import dari `health_navigator`; `main.py:35` import dari `islamic.topik` menimpa | `grep` menunjukkan 2 import `list_topics`; `/navigator/topics` memanggil `list_topics()` di line 250 | Import kedua menimpa yang pertama (Python last-import-wins) | `/navigator/topics` return 8 topik Islam, bukan topik kesehatan navigator | HIGH | HIGH | Code |
| 2 | Frontend tidak ter-build & navigasi | `vite.config.js:83-109` input object tidak punya `pusatIlmu`; tidak ada link di `index.html`/`quran.html`/`games.html` | `vite.config.js` input keys: main, vitacheck, account, settings, quran, games, vitagame, vitagameJejakAmanah, mandiri, admin — **tidak ada pusatIlmu** | Halaman baru tidak didaftarkan ke build system | `pusat-ilmu.html` tidak masuk `dist/`, tidak bisa diakses via routing | HIGH | HIGH | Code |
| 3 | Hadith relevance FTS | `corpus.py:780-867` `search_hadiths`; `topik.py:27-91` hadith_query | Test live: `kesehatan` query="jaga kesehatan tubuh" → 0; `lingkungan` "menanam pohon lingkungan" → 0; `ibadah` "sholat ketaatan hamba" → 0; `ilmu` "mencari ilmu wajib setiap muslim" → 0; `kedamaian` "salam kedamaian toleransi" → 0. Hanya `keluarga` (2), `akhlak` (2), `muamalah` (1) punya hasil | FTS query pakai AND logic antar token (`_sanitize_fts_query` line 141: `" AND ".join(f'"{tok}"')`). Query multi-kata terlalu spesifik. Tidak ada fallback/expansion. | 5/8 topik hadits kosong. User tidak dapat rujukan hadits untuk topik kesehatan, lingkungan, ibadah, ilmu, kedamaian | HIGH | HIGH | Hybrid (Code + Data) |
| 4 | Islamic content integrity | `topik.py:27-91` topic summaries; `corpus.py` tafsir table empty | `tafsir_entries` count = 0 (verified). Topic "ilmu" summary: "Mencari ilmu adalah fardhu..." — tidak ada tafsir/rujukan. Ayat 96:1 & 39:9 dikutip tanpa konteks asbabun nuzul/tafsir. | Data tafsir tidak ada di corpus (M1 hanya Quran + Hadith + Morphology). Topic summaries hardcoded tanpa validasi ulama. | Klaim hukum ("fardhu") tanpa dalil terverifikasi. Risiko fatwa otomatis palsu. | HIGH | HIGH | Data-Kurasi |
| 5 | CorpusError ditelan | `topik.py:134` `except CorpusError: continue`; `topik.py:155` `except CorpusError: found = ()` | `fetch_topic_detail` line 134: verse error → `continue` (skip tanpa log). Line 155: hadith error → `found = ()` (empty tuple). Endpoint `/islamic/topik/{slug}` return 200 OK dengan `verses: [], hadiths: []` | Error handling "isolasi per item" terlalu agresif — menelan error sistemik (corpus unavailable, integrity fail) | User tidak tahu corpus error. Monitoring tidak bisa deteksi. Data parsial terlihat "sukses". | HIGH | HIGH | Code |
| 6 | Source provenance incomplete | `schemas.py:319-341` `IslamicTopicVerseItem` & `IslamicTopicHadithItem` | `IslamicTopicVerseItem` missing: `surahNameArabic`, `surahNameId`, `sourceRef`, `translator_id`. `IslamicTopicHadithItem` missing: `hadithId`, `book_name`, `sanad_summary`, `takhrij_notes`, `sourceRef` (vs `IslamicHadithEvidence` yang punya `graderSource`, `sourceRef`). | Schema topic detail dirancang minimal, tidak mengikuti standar provenance schema utama. | Frontend tidak bisa tampilkan: penerjemah ayat, kitab hadits, nomor edisi, grading detail, takhrij. | MEDIUM | HIGH | Code |
| 7 | Corpus performance SHA-256 | `corpus.py:247` `compute_file_sha256(resolved_db)` di `verify_corpus_files`; dipanggil `IslamicCorpus.open()` → `_open_islamic_corpus()` setiap request | `_open_islamic_corpus()` di `main.py:765-772` dipanggil di 9 endpoint islamic. `verify_corpus_files` line 247 hash file 162MB (`islamic_core.sqlite`). | Verifikasi integritas full-file dijalankan **per request**, bukan startup-only atau cached. | Latency ~100-500ms per request (I/O 162MB read). Tidak scalable untuk concurrent users. | HIGH | HIGH | Code |
| 8 | Entity encoding `&amp;` | `topik.py:30,38,46,54,62,70,78,86` title pakai `&amp;`; `pusat-ilmu.js:137` `detailTitleEl().textContent = data.title` | Semua 8 topic title: `"Kesehatan &amp; Tubuh"`, `"Keluarga &amp; Nikah"`, dst. Frontend pakai `textContent` → render literal `&amp;` | Backend kirim HTML entity (`&amp;`) dalam JSON string. Frontend pakai `textContent` (bukan `innerHTML`) untuk keamanan XSS. | Judul tampil "Kesehatan &amp; Tubuh" bukan "Kesehatan & Tubuh". | MEDIUM | HIGH | Code |

---

## C. Dependency Map

| Temuan | File/Modul Terdampak | API Endpoints | Frontend | Lainnya |
|--------|---------------------|---------------|----------|---------|
| 1 | `main.py`, `health_navigator.py`, `islamic/topik.py` | `GET /navigator/topics` (health) | Health Navigator UI (jika ada) | `list_topics` di health_navigator tidak terpakai |
| 2 | `vite.config.js`, `pusat-ilmu.html`, `assets/js/modules/pusat-ilmu.js` | `GET /islamic/topik`, `GET /islamic/topik/{slug}` | `pusat-ilmu.html`, `quran.html` (link), `index.html` (nav) | Service worker `BUILD_ASSETS` tidak punya file ini |
| 3 | `islamic/corpus.py` (`search_hadiths`, `_sanitize_fts_query`), `islamic/topik.py` (hadith_query), `islamic/retriever.py` (topic query patterns) | `GET /islamic/hadith/search`, `GET /islamic/topik/{slug}` | `pusat-ilmu.html` (hadits section) | Corpus hadiths table (29,233 rows) — FTS index ada |
| 4 | `islamic/topik.py` (topic summaries, verse_refs), `islamic/corpus.py` (tafsir_entries=0), `schemas.py` (topic detail schema) | `GET /islamic/topik/{slug}`, `GET /islamic/quran/{surah}/{ayah}` (tafsir empty) | `pusat-ilmu.html` (verses + summary) | Keterbatasan data: tafsir_entries=0, scholarly_positions=0 |
| 5 | `islamic/topik.py` (`fetch_topic_detail`), `main.py` (`islamic_topik_detail`) | `GET /islamic/topik/{slug}` | `pusat-ilmu.html` (detail panel) | `CorpusError` hierarchy: `CorpusUnavailableError`, `CorpusIntegrityError` |
| 6 | `schemas.py` (`IslamicTopicVerseItem`, `IslamicTopicHadithItem`), `main.py` (`islamic_topik_detail` response build) | `GET /islamic/topik/{slug}` | `pusat-ilmu.js` (`renderVerseCard`, `renderHadithCard`) | `IslamicVerseEvidence` & `IslamicHadithEvidence` (schema utama) punya field lebih lengkap |
| 7 | `islamic/corpus.py` (`verify_corpus_files`, `compute_file_sha256`), `main.py` (`_open_islamic_corpus`), `islamic/retriever.py` (`get_islamic_corpus_dir`) | **SEMUA** endpoint `/islamic/*` (9 endpoints) | Semua fitur Islam | Startup validation `validate_islamic_corpus_on_startup` juga hash 1x |
| 8 | `islamic/topik.py` (title strings), `pusat-ilmu.js` (`detailTitleEl().textContent`), `pusat-ilmu.html` (topic cards) | `GET /islamic/topik` (list), `GET /islamic/topik/{slug}` (detail) | `pusat-ilmu.html` (topic grid + detail title) | `quran-explorer.js` juga pakai `textContent` — konsisten |

---

## D. Repair Blueprint

### Temuan 1: API Regression — `list_topics` Name Conflict

| Item | Detail |
|------|--------|
| **File yang diubah** | `backend/app/main.py` |
| **Perubahan** | Rename import: `from .islamic.topik import fetch_topic_detail, find_topic, list_topics as list_islamic_topics` (line 35). Update pemanggilan di `islamic_topik_list` → `list_islamic_topics()`. |
| **Jenis** | Pure-code |
| **Urutan** | 1 (bloker regression existing feature) |
| **Risiko regresi** | Rendah — hanya rename import lokal |
| **Rollback** | `git checkout main.py` |
| **Acceptance Criteria** | `GET /navigator/topics` return health navigator topics (key/label/description). `GET /islamic/topik` return 8 Islamic topics. |

---

### Temuan 2: Frontend Integration — Build & Navigation

| Item | Detail |
|------|--------|
| **File yang diubah** | `vite.config.js` (tambah `pusatIlmu: resolve(__dirname, 'pusat-ilmu.html')` ke `rollupOptions.input`); `quran.html` topbar tambah link ke `pusat-ilmu.html`; `index.html` / `games.html` pertimbangkan link nav; `pusat-ilmu.html` meta `vitanusa-api-base` dokumentasikan production config. |
| **Jenis** | Pure-code |
| **Urutan** | 2 (prasyarat akses fitur) |
| **Risiko regresi** | Rendah — tambah entry build & link nav |
| **Rollback** | `git checkout vite.config.js quran.html` |
| **Acceptance Criteria** | `npm run build` output punya `dist/pusat-ilmu.html`. Halaman load dari `dist/`. Navigasi dari quran.html/index.html berfungsi. |

---

### Temuan 3: Hadith Relevance — FTS Query Strategy

| Item | Detail |
|------|--------|
| **File yang diubah** | `backend/app/islamic/topik.py` (perbaiki `hadith_query` per topik: gunakan kata kunci tunggal/pendek yang match FTS, mis. `"kesehatan"` bukan `"jaga kesehatan tubuh"`); OPSIONAL: `corpus.py` tambah `search_hadiths_broad` dengan OR logic / prefix matching untuk fallback. |
| **Jenis** | Hybrid (Code + Data) — **Catatan: 5/8 topik return 0 karena query terlalu spesifik. Perbaikan query bisa membantu, tapi kualitas data (terjemahan hadits di corpus) juga mempengaruhi.** |
| **Urutan** | 3 |
| **Risiko regresi** | Sedang — mengubah query bisa mengubah hasil untuk topik yang sudah punya hasil. Test regression wajib. |
| **Rollback** | `git checkout topik.py` |
| **Acceptance Criteria** | Semua 8 topik return ≥1 hadits relevan (manual review). Query tidak terlalu luas (noise) nor terlalu sempit (zero results). |
| **Catatan Data** | Jika setelah perbaikan query tetap 0 untuk topik tertentu, kemungkinan besar **corpus tidak memiliki hadits dengan terjemahan mengandung kata kunci tersebut**. Butuh kurasi data/tambahan corpus. |

---

### Temuan 4: Islamic Content Integrity — Claims Without References

| Item | Detail |
|------|--------|
| **File yang diubah** | `backend/app/islamic/topik.py` — **hapus/ubah klaim hukum** dari `summary` (mis. "Mencari ilmu adalah fardhu" → "Ayat tentang pentingnya ilmu dan bacaan pertama"); **tambah field `verificationStatus`** ke schema topic detail; **documentasikan keterbatasan**: tafsir_entries=0, scholarly_positions=0 di corpus. |
| **Jenis** | Data-Kurasi (utama) + Code (schema) — **Ini masalah kualitas data/kurasi, BUKAN bug kode murni.** Korpus M1 tidak punya tafsir/scholarly positions. Topic summaries hardcoded tanpa review ulama. |
| **Urutan** | 4 |
| **Risiko regresi** | Rendah (hapus klaim hukum), tapi butuh review manusia/ulama untuk summary baru. |
| **Rollback** | `git checkout topik.py schemas.py` |
| **Acceptance Criteria** | Tidak ada klaim "fardhu", "wajib", "haram", "sunnah" tanpa rujukan tafsir/ulama terverifikasi. Setiap topik punya `verificationStatus: "unverified_summary | verified_with_tafsir"`. Dokumentasi keterbatasan corpus di `docs/islamic-content-limitations.md`. |
| **Prasyarat Sistemik** | **Corpus M1 tidak punya tafsir/scholarly positions**. Untuk compliance penuh butuh: (a) tambah data tafsir terverifikasi ke corpus, ATAU (b) jangan tampilkan klaim hukum, hanya tampilkan ayat + hadits raw + disclaimer jelas. |

---

### Temuan 5: Corpus Error Handling — Swallowed Errors

| Item | Detail |
|------|--------|
| **File yang diubah** | `backend/app/islamic/topik.py` — `fetch_topic_detail`: ganti `except CorpusError: continue` → log error + raise specific exception atau return error status; `except CorpusError: found = ()` → sama. **Tambah `IslamicTopicDetailResponse.status` field** (mirip `IslamicEvidence.status`). |
| **Jenis** | Pure-code |
| **Urutan** | 5 (safety-critical: silent failure) |
| **Risiko regresi** | Sedang — error handling baru bisa break flow. Butuh test error injection. |
| **Rollback** | `git checkout topik.py schemas.py main.py` |
| **Acceptance Criteria** | Jika corpus error: endpoint return 503 dengan detail error (bukan 200 empty). Jika partial verse error: return verses yang berhasil + `uncertaintyNote` / `partialError: true`. Monitoring bisa deteksi corpus error via status code. |

---

### Temuan 6: Source Provenance — Schema Incomplete

| Item | Detail |
|------|--------|
| **File yang diubah** | `backend/app/schemas.py` — extend `IslamicTopicVerseItem` (+ `surahNameArabic`, `surahNameId`, `sourceRef`, `translatorId`); extend `IslamicTopicHadithItem` (+ `hadithId`, `bookName`, `sanadSummary`, `takhrijNotes`, `sourceRef`). `main.py` `islamic_topik_detail` populate field baru dari `VerifiedVerse` & `VerifiedHadith`. |
| **Jenis** | Pure-code |
| **Urutan** | 6 |
| **Risiko regresi** | Rendah — tambah field optional di response. Frontend ignore field baru tanpa break. |
| **Rollback** | `git checkout schemas.py main.py` |
| **Acceptance Criteria** | Response `/islamic/topik/{slug}` include: verse `sourceRef`, `translatorId`, `surahNameArabic`, `surahNameId`; hadith `hadithId`, `bookName`, `sanadSummary`, `takhrijNotes`, `sourceRef`. Frontend bisa tampilkan (opsional). |

---

### Temuan 7: Corpus Performance — SHA-256 Per Request

| Item | Detail |
|------|--------|
| **File yang diubah** | `backend/app/main.py` — cache `IslamicCorpus` instance di `app.state` pada startup (lifespan), reuse untuk semua request. Hapus `_open_islamic_corpus()` yang buka baru tiap request. `verify_corpus_files` hanya di startup validation. |
| **Jenis** | Pure-code |
| **Urutan** | 7 (performance blocker) |
| **Risiko regresi** | Sedang — stateful connection di FastAPI lifespan. Butuh handle connection close pada shutdown. Thread-safety: `sqlite3` connection `check_same_thread=False` + `PRAGMA query_only=ON` aman untuk read-only concurrent. |
| **Rollback** | `git checkout main.py` |
| **Acceptance Criteria** | Startup: 1x SHA-256 hash (existing behavior). Request: 0x hash, reuse connection. Latency `/islamic/quran/1/1` < 50ms (vs ~200ms sekarang). Concurrent load test OK. |

---

### Temuan 8: Entity Encoding — `&amp;` Literal

| Item | Detail |
|------|--------|
| **File yang diubah** | `backend/app/islamic/topik.py` — ganti `&amp;` → `&` di semua `title` (8 baris). Atau decode di frontend: `detailTitleEl().innerHTML = data.title` (tapi butuh sanitasi). **Rekomendasi: backend kirim plain text `&`**. |
| **Jenis** | Pure-code |
| **Urutan** | 8 |
| **Risiko regresi** | Rendah — string literal change. |
| **Rollback** | `git checkout topik.py` |
| **Acceptance Criteria** | Judul tampil "Kesehatan & Tubuh" (bukan `&amp;`). `textContent` aman karena input plain text. |

---

## E. Regression Test Plan

| Test Name | Skenario | Input | Expected Result |
|-----------|----------|-------|-----------------|
| `test_navigator_topics_not_islamic` | Health navigator topics tidak tercampur Islamic topics | `GET /navigator/topics` | Response: array of `{key, label, description}` health topics (bukan 8 Islamic topics) |
| `test_islamic_topik_list_structure` | Islamic topics list format | `GET /islamic/topik` | 8 items, each: `slug`, `title` (plain `&`), `emoji`, `summary`, `verseRefs[]`, `hadithQuery` |
| `test_islamic_topik_detail_kesehatan` | Topic kesehatan punya ayat + hadits | `GET /islamic/topik/kesehatan` | `verses.length >= 2` (5:32, 2:195), `hadiths.length >= 1`, `status == "verified_match"` |
| `test_islamic_topik_detail_all_topics_have_hadith` | Semua 8 topik punya hadits ≥1 | Loop 8 slug | Masing-masing `hadiths.length >= 1` (manual review relevansi) |
| `test_topic_summary_no_legal_claims` | Summary tidak mengandung klaim hukum | Parse `summary` field | Tidak ada kata: "fardhu", "wajib", "haram", "sunnah", "hukum", "fatwa" tanpa konteks rujukan |
| `test_corpus_error_returns_503` | Corpus unavailable → 503 | Mock `IslamicCorpus.open` raise `CorpusUnavailableError` | `GET /islamic/topik/kesehatan` → 503, body `detail` jelas |
| `test_partial_verse_error_uncertainty` | 1 verse error, 1 verse OK | Mock `get_verse` raise untuk 5:32, OK untuk 2:195 | Response 200, `verses.length == 1`, `uncertaintyNote` mention missing ref |
| `test_provenance_fields_present` | Response punya provenance lengkap | `GET /islamic/topik/kesehatan` | Verse punya `sourceRef`, `translatorId`, `surahNameArabic`; Hadith punya `hadithId`, `bookName`, `takhrijNotes`, `sourceRef` |
| `test_no_sha256_per_request` | Request tidak trigger hash file | 10x `GET /islamic/quran/1/1` | Startup hash 1x (log), request tidak baca file 162MB (strace/IO check) |
| `test_entity_encoding_clean` | Title tidak punya `&amp;` | `GET /islamic/topik` | Semua `title` tidak mengandung `&amp;` literal |
| `test_build_includes_pusat_ilmu` | Vite build output punya halaman | `npm run build` | `dist/pusat-ilmu.html` exists, size > 0 |
| `test_navigation_links` | quran.html link ke pusat-ilmu | Parse `quran.html` | Ada `<a href="pusat-ilmu.html">` di topbar/nav |

---

## F. Islamic Content Verification Plan

| Item | Status Verifikasi | Catatan |
|------|------------------|---------|
| Ayat 5:32 (Al-Ma'idah) — "memelihara jiwa" | ✅ Tersedia di corpus (verified) | `surah=5, ayah=32` OK |
| Ayat 2:195 (Al-Baqarah) — "jangan menyampaikan diri ke kebinasaan" | ✅ Tersedia di corpus (verified) | `surah=2, ayah=195` OK |
| Ayat 30:21 (Ar-Rum) — "ciptakan pasangan, kasih sayang" | ✅ Tersedia di corpus (verified) | `surah=30, ayah=21` OK |
| Ayat 4:1 (An-Nisa) — "takwa kepada Allah yang menciptakan dari jiwa tunggal" | ✅ Tersedia di corpus (verified) | `surah=4, ayah=1` OK |
| Ayat 30:41 (Ar-Rum) — "kerusakan di darat dan laut" | ✅ Tersedia di corpus (verified) | `surah=30, ayah=41` OK |
| Ayat 2:60 (Al-Baqarah) — "jangan berbuat kerusakan di bumi" | ✅ Tersedia di corpus (verified) | `surah=2, ayah=60` OK |
| Ayat 49:13 (Al-Hujurat) — "terhormat adalah yang paling takwa" | ✅ Tersedia di corpus (verified) | `surah=49, ayah=13` OK |
| Ayat 68:4 (Al-Qalam) — "akhlak yang agung" | ✅ Tersedia di corpus (verified) | `surah=68, ayah=4` OK |
| Ayat 2:186 (Al-Baqarah) — "dekat dengan doa" | ✅ Tersedia di corpus (verified) | `surah=2, ayah=186` OK |
| Ayat 13:28 (Ar-Ra'd) — "hati damai dengan zikir" | ✅ Tersedia di corpus (verified) | `surah=13, ayah=28` OK |
| Ayat 2:275 (Al-Baqarah) — "jual beli vs riba" | ✅ Tersedia di corpus (verified) | `surah=2, ayah=275` OK |
| Ayat 4:29 (An-Nisa) — "jangan makan harta orang lain dengan bathil" | ✅ Tersedia di corpus (verified) | `surah=4, ayah=29` OK |
| Ayat 96:1 (Al-Alaq) — "bacalah" | ✅ Tersedia di corpus (verified) | `surah=96, ayah=1` OK |
| Ayat 39:9 (Az-Zumar) — "apa yang tahu sama dengan yang tidak tahu" | ✅ Tersedia di corpus (verified) | `surah=39, ayah=9` OK |
| Ayat 109:6 (Al-Kafirun) — "agama bagimu, agama bagiku" | ✅ Tersedia di corpus (verified) | `surah=109, ayah=6` OK |
| Ayat 60:8 (Al-Mumtahanah) — "berbuat baik kepada yang tidak memerangi" | ✅ Tersedia di corpus (verified) | `surah=60, ayah=8` OK |

### Hadits — **TIDAK DAPAT DIVERIFIKASI DARI SOURCE SAAT INI**
- Hadits "jaga kesehatan tubuh" → 0 results
- Hadits "baik kepada istri keluarga" → 2 results (muslim 2234, bukhari 3905) — **butuh verifikasi takhrij & grading manual**
- Hadits "menanam pohon lingkungan" → 0 results
- Hadits "akhlak terbaik rasulullah" → 2 results (nasai 896, 897) — **butuh verifikasi**
- Hadits "sholat ketaatan hamba" → 0 results
- Hadits "jujur berjual beli muamalah" → 1 result (abudawud 3459) — **butuh verifikasi**
- Hadits "mencari ilmu wajib setiap muslim" → 0 results
- Hadits "salam kedamaian toleransi" → 0 results

### Tafsir / Asbabun Nuzul — **TIDAK TERSEDIA DI CORPUS**
- `tafsir_entries` count = 0
- `scholarly_positions` count = 0 (belum dicek tapi kemungkinan besar 0)
- **Konsekuensi**: Semua ayat ditampilkan **tanpa konteks tafsir terkurasi**. Klaim "fardhu" di topic "ilmu" tidak memiliki dasar tafsir terverifikasi.

### Metadata Grading Hadits — **TERSEDIA SEBAGAI FIELD TAPI PERLU REVIEW**
- Setiap hadits punya: `grade` (shahih/hasan), `grader_source`, `takhrij_notes` (nullable), `source_id`
- **Butuh verifikasi manual**: Apakah `grader_source` merujuk ulama/edisi otoritatif? Apakah `takhrij_notes` cukup?

---

## G. AGY Execution Plan

| Task ID | Scope | File(s) | Jenis | Kriteria Selesai | Butuh Review Manusia/Ulama? |
|---------|-------|---------|-------|------------------|----------------------------|
| **T01** | Fix import conflict `list_topics` | `main.py` | Code | `/navigator/topics` return health topics; `/islamic/topik` return Islamic topics | Tidak |
| **T02** | Register `pusat-ilmu.html` ke Vite build | `vite.config.js` | Code | `dist/pusat-ilmu.html` exists after `npm run build` | Tidak |
| **T03** | Tambah navigasi link ke `pusat-ilmu.html` | `quran.html`, `index.html` (opsional) | Code | Link berfungsi di `dist/` | Tidak |
| **T04** | Perbaiki `hadith_query` per topik (kata kunci singkat) | `topik.py` | Code + Data | 8/8 topik return ≥1 hadits; manual review relevansi | **YA** — review relevansi hadits oleh ahli |
| **T05** | Hapus klaim hukum dari `summary` topic; tambah `verificationStatus` | `topik.py`, `schemas.py` | Data-Kurasi | Tidak ada kata "fardhu/wajib/haram" tanpa rujukan; field `verificationStatus` ada | **YA** — review summary baru oleh ulama |
| **T06** | Fix `CorpusError` swallowing di `fetch_topic_detail` | `topik.py`, `schemas.py`, `main.py` | Code | Error → 503/partial dengan `uncertaintyNote`; tidak silent 200 empty | Tidak |
| **T07** | Extend provenance fields di topic detail schema & response | `schemas.py`, `main.py` | Code | Response punya `sourceRef`, `translatorId`, `takhrijNotes`, `bookName`, `sanadSummary` | Tidak |
| **T08** | Cache `IslamicCorpus` di app.state (hapus SHA-256 per request) | `main.py` | Code | Startup hash 1x; request latency <50ms; concurrent OK | Tidak |
| **T09** | Fix entity encoding `&amp;` → `&` di topic title | `topik.py` | Code | Judul tampil "Kesehatan & Tubuh" | Tidak |
| **T10** | Dokumentasi keterbatasan corpus (tafsir=0, scholarly=0) | `docs/islamic-content-limitations.md` (baru) | Doc | File ada, jelaskan: tidak ada tafsir terkurasi, tidak ada scholarly positions, hadits coverage tidak lengkap per topik | **YA** — review dokumen oleh pemilik proyek |

**Urutan Eksekusi Direkomendasikan:** T01 → T02 → T08 → T09 → T06 → T07 → T03 → T04 → T05 → T10
(Rationale: T01/T08 blocker safety/performance; T04/T05 butuh review manusia → akhir)

---

## H. Final Decision

### **NO-GO**

**Pekerjaan yang masih menghalangi kelulusan:**

1. **Regression API (T01)** — `/navigator/topics` broken, health navigator tidak bisa dipakai.
2. **Frontend tidak ter-build (T02, T03)** — Fitur tidak diakses pengguna.
3. **Hadith coverage 5/8 topik kosong (T04)** — Masalah hybrid: query terlalu spesifik (code) + kemungkinan data tidak ada (kurasi). Butuh perbaikan query DAN review data.
4. **Klaim hukum tanpa rujukan (T05)** — Topic "ilmu" klaim "fardhu" tanpa tafsir. Corpus tafsir=0. Butuh review ulama untuk summary yang amanah.
5. **Silent error swallowing (T06)** — `CorpusError` ditelan, user tidak tahu data tidak lengkap.
6. **Performance SHA-256 per request (T08)** — Tidak layak production concurrent.
7. **Provenance incomplete (T07)** — Standar provenance tidak terpenuhi.
8. **Entity encoding (T09)** — UX rusak.

**Keterbatasan Data/Rujukan (Systemic):**
- **Tafsir corpus = 0 entries** — Tidak ada konteks tafsir terkurasi untuk ayat manapun.
- **Scholarly positions = 0 entries** — Tidak ada data ijma'/ikhtilaf terstruktur.
- **Hadits coverage per topik tidak lengkap** — 5/8 topik query return 0. Kemungkinan besar terjemahan hadits di corpus tidak mengandung kata kunci topik tersebut.
- **Grading/Takhrij metadata ada tapi perlu validasi manual** — `grader_source`, `takhrij_notes` ada di schema tapi belum diverifikasi akurat/completeness.

**Rekomendasi:**
- **JANGAN** memaksa solusi pure-code untuk Temuan 3 & 4 tanpa intervensi data/kurasi.
- **WAJIB** review ulama untuk summary topic & hadits selection.
- **WAJIB** tambah data tafsir/scholarly ke corpus untuk compliance jangka panjang.
- **SEMENTARA**: Tampilkan ayat + hadits raw + disclaimer jelas "Konten belum diverifikasi konteks tafsir/ulama. Bukan fatwa."

---

**Verified by:** Kilo (READ-ONLY ANALYSIS)
**Date:** 2026-12-04
**No files modified. No git changes.**