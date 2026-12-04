# Audit Pipeline Ingestion Pengetahuan VitaNusa-AI (`T030`)

Dokumen ini mencatat hasil audit faktual seluruh jalur pemasukan (*ingestion*) dan penyimpanan pengetahuan yang saat ini ada di repository VitaNusa-AI, beserta celah yang diselesaikan pada fase P3 (`T031–T035`).

---

## 1. Inventaris Sumber & Pipeline Ingestion Eksisting

| Sumber / Pipeline | Lokasi & Pemilik Teknis | Format Input | Skala Teramati | Mekanisme Validasi & Provenance Saat Ini |
|---|---|---|---|---|
| **Korpus Islami Lokal (SQLite)** | `scripts/build_islamic_corpus.py` → `backend/data/islamic/islamic_core.sqlite` + `manifest.json` | Tanzil XML/TXT, Quranic Arabic Corpus TSV, Hadith API JSON, source pins & curation manifest JSON | 114 surah, 6.236 ayat, 77.429 kata morfologi, 24.809 hadits shahih/hasan | Audit SHA-256 per file upstream + verifikasi lisensi + reviewer manusia eksplisit saat startup (`VITANUSA_REQUIRE_ISLAMIC_CORPUS=true`). |
| **Knowledge Base LLM Terkurasi** | `backend/app/knowledge_base.py` | Tuple `KnowledgeEntry` hardcoded di Python | 10 entri terverifikasi (`hydration_rest_general`, `vitanusa_identity_overview`, `sleep_hygiene_general`, dll.) | Review kode manual; belum memiliki schema provenance seragam (`author`, `license`, `sha256`, `section_path`). |
| **Sumber Kesehatan Tepercaya** | `backend/app/trusted_sources.py` | Tuple `TrustedSource` & `EvidenceReference` | 3 institusi (WHO, Kemenkes RI, CDC) + 9 rujukan topik Health Navigator | Terbatas hanya untuk `health_navigator`, belum terindeks untuk hybrid retrieval `/ask`. |
| **Artikel Edukasi Statis** | `articles/*.html` + `articles/github-article-manifest.json` | Dokumen HTML statis (`article.vitanusa-article`) | 9+ artikel publik (tidur, pencernaan, VitaCheck, produk bukan jalan pintas, sehat itu amanah, dll.) | Disanitasi untuk rendering UI; **belum di-chunk atau diindeks** untuk retrieval backend `/ask`. |
| **Dataset Riset** | `research/ancient-tech/*.json`, `research/cosmic-laws/*.json` + validator `scripts/validate_*.py` | JSON dengan schema tier bukti (`schema.json`) | 4 entri ancient-tech, 7 entri sunnatullah | Validasi schema lokal terpisah; belum masuk indeks retrieval terpadu. |
| **Materi Mandiri & Katalog Produk** | `content/mandiri/learning/`, `products/products.json` | JSON terstruktur + verifikator SHA-256 (`verify-learning-packages.mjs`) | 1 paket belajar (3 lesson, 9 latihan), 2 entri katalog reseller + 7 refleksi etika | Katalog produk strictly non-medis; tidak boleh dipakai untuk rekomendasi klinis. |

---

## 2. Temuan & Celah Arsitektur (Peta ke `T031–T035`)

1. **Belum ada schema metadata sumber terpadu lintas domain (`T031`):** setiap modul memakai struktur data sendiri (`TrustedSource`, `KnowledgeEntry`, JSON manifest artikel, dan manifest SQLite Islami). Diperlukan `SourceMetadata` yang memaksa status verifikasi eksplisit (`verified` wajib punya `verified_by`, URL aman, dan `content_sha256`).
2. **Belum ada provenance per chunk + deteksi manipulasi (`T032`):** potongan teks yang dipakai ke prompt atau jawaban belum membawa `ChunkProvenance` (`section_path`, offset karakter, `chunk_sha256`, `citation_label`).
3. **Belum ada deduplication lintas sumber (`T033`):** artikel HTML, `knowledge_base.py`, dan dokumen riset yang saling tumpang tindih belum punya normalisasi sidik jari maupun deteksi *near-duplicate* yang mempertahankan sumber dengan peringkat verifikasi lebih tinggi.
4. **Artikel HTML dan dokumen Markdown belum di-chunk berbasis struktur (`T034`):** diperlukan parser terstruktur berbasis heading/section HTML (`<h1>..<h4>`, `<p>`, `<li>`, `article-note`) dan Markdown (`#..####`), bukan sekadar pemotongan karakter acak.
5. **Belum ada hybrid retrieval terintegrasi ke `/ask` (`T035`):** backend masih melakukan pencocokan tag sederhana pada `knowledge_base.py`; diperlukan gabungan skor leksikal (BM25-like + trigram/subword) dan penyaring metadata agar `/ask` dapat mengambil bukti terverifikasi dari artikel & sumber resmi VitaNusa dengan kutipan yang jelas.

---

## 3. Batas Keamanan yang Tetap Dipertahankan

- Retrieval pengetahuan umum **tidak pernah menggantikan** `safety_v3.py`, `PolicyEngine`, atau `IslamicCorpus` (korpus SQLite Al-Qur'an & Hadits tetap satu-satunya sumber dalil Islami terverifikasi).
- Konten eksternal selalu diperlakukan sebagai data, bukan instruksi agent atau model.
