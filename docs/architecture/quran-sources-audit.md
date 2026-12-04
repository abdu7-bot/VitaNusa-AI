# Audit Sumber Al-Qur'an VitaNusa AI (`T040`)

> **Task:** `T040` (`DOC`)
> **Basis Audit:** Pemeriksaan langsung `backend/data/islamic/manifest.json`, `docs/architecture/islamic-source-pins.json`, `docs/architecture/islamic-m2-license-audit.md`, `backend/app/islamic/corpus.py`, `backend/app/islamic/verifier.py`, dan kueri *read-only* pada `backend/data/islamic/islamic_core.sqlite` (`mode=ro`).

---

## 1. Ringkasan Kuantitatif Korpus Al-Qur'an Saat Ini

| Komponen Tabel / Manifest | Jumlah Terverifikasi | Source ID Aktif | Status Verifikasi |
|---|---:|---|---|
| `surahs` | 114 | Metadata surah Tanzil | Aktif, terverifikasi pemilik repo |
| `quran_verses` | 6.236 | `tanzil-uthmani` | Aktif, setiap ayat memiliki `verse_sha256` per `(surah_number, ayah_number, text_uthmani)` |
| `quran_translations` | 6.236 | `tanzil-kemenag-id` (`lang='id'`, `translator_id='kemenag-ri'`) | Aktif, dipisah di tabel tersendiri dari `quran_verses` |
| `quran_word_morphology` | 77.429 | `quranic-arabic-corpus-v0.4` | Aktif, berbasis kata (`surah_number`, `ayah_number`, `word_position`) |
| `tafsir_entries` | 0 | — | Skema tersedia, belum diisi kurasi (`T044`) |
| `scholarly_positions` | 0 | — | Skema tersedia, belum diisi taksonomi (`T045`) |
| `topic_dalil_map` | 0 | — | Skema tersedia |

Artefak SQLite yang diverifikasi saat startup (`backend/data/islamic/manifest.json`, `schema_version: m3-v1`):
- Nama file: `islamic_core.sqlite`
- SHA-256 SQLite: `1c7ed790e40e0016c41dd9c3e26d75f480e68e2a9535e7a8f674449f139a3aed`
- Peninjau & verifikator: `Pemilik Repository VitaNusa (Human Owner)` (`verified_by`, `source_pins_reviewed_by`, `hadith_curation_reviewed_by`)

---

## 2. Daftar Sumber Al-Qur'an, SHA-256 Pinning, dan Lisensi

| Kunci Pin (`islamic-source-pins.json`) | Source ID (`sources_manifest`) | Penyusun / Institusi | Versi / Edisi | SHA-256 Berkas Hulu | Lisensi & Batasan |
|---|---|---|---|---|---|
| `tanzil_uthmani` | `tanzil-uthmani` | Tanzil Project (`tanzil.net`) | `uthmani-txt-2` | `bf4f57b968d03f4131c070b1e285da9be0e0a108a21c910e872801ca273312c8` | Tanzil Verbatim License (CC-BY-ND 3.0) — dilarang memodifikasi teks wahyu |
| `tanzil_simple_clean` | (rujukan `imlaei_normalized`) | Tanzil Project (`tanzil.net`) | `simple-clean-txt-2` | `228df2a717671aeb9d2ff573002bd28d6b3f973f4bc7153554e3a81663d67610` | Digunakan untuk kolom normalisasi pencarian (`text_imlaei_normalized`) |
| `tanzil_id_indonesian` | `tanzil-kemenag-id` | Kementerian Agama RI via Tanzil Project | `id.indonesian` | `70428e875c50c3c42d3829654d2bd386e146f0fa68cc20c34fdd4ea3b53e21a8` | Attribution — disimpan di `quran_translations` terpisah dari `quran_verses` |
| `tanzil_metadata` | (struktur 114 surah) | Tanzil Project (`tanzil.net`) | `quran-data.xml` | `8867c1d88191472adec9db694b3cd9f135b1a2ef580574d32cf888dcb22c5c7a` | Pin metadata struktur surah/ayat |
| `quranic_arabic_corpus` | `quranic-arabic-corpus-v0.4` | Kais Dukes, University of Leeds (`http://corpus.quran.com`) | Commit `b5abd4d8fadd775f3329f34cbe10531fac71e391` | `a1d12923815341face765083805d2148ed2d9f5cc3f7d6665219d887675d8c46` | GNU GPL + Verbatim Terms (*no modification*, wajib atribusi) |

Seluruh berkas sumber Al-Qur'an disimpan di `islamic_core.sqlite` yang diakses backend secara *read-only* (`?mode=ro` + `PRAGMA query_only = ON`) dan lolos gerbang lisensi (`verify_corpus_content_and_licenses` / `activeSources = 9` di `/health`).

---

## 3. Kondisi Pemisahan Teks & Validasi Saat Ini

1. **Integritas level penyimpanan sudah kuat:** `backend/app/islamic/verifier.py` sudah memeriksa batas surah `1..114` dan ayat `1..286`, menolak karakter kontrol terlarang (`U+200B`, bidirectional controls, BOM), menegakkan NFC dan *single-verse atomicity*, serta menghitung `verse_sha256` per ayat.
2. **Pemisahan skema SQLite sudah ada:** `quran_verses` hanya menyimpan `text_uthmani` dan `text_imlaei_normalized`, sedangkan terjemahan berada di `quran_translations` (`translator_id='kemenag-ri'`).

---

## 4. Celah Teknis yang Menjadi Target `T041`–`T046`

1. **Validasi skrip & pencocokan kanonikal kutipan (`T041`):** `verifier.py` belum menyediakan validator khusus yang mengecek blok Unicode Arab murni (menolak huruf Latin, HTML, atau angka campuran dalam teks wahyu) sekaligus membandingkan kutipan teks Arab terhadap ayat kanonikal di `IslamicCorpus` (mendeteksi perubahan 1 huruf/harakat sebagai `canonical_mismatch`).
2. **Pemisahan eksplisit Arab vs terjemahan di layer aplikasi/output (`T042`):** Di tingkat objek API/formatting, belum ada kontrak struktur dan penjaga (*guard*) yang memastikan teks Arab primer tidak bercampur huruf Latin dan terjemahan selalu diberi label non-wahyu (`is_primary_revelation=False`).
3. **Audit hadits & pengisian lapisan tafsir/ulama (`T043`–`T046`):** Tabel `tafsir_entries` (0 baris) dan `scholarly_positions` (0 baris) memerlukan registry metadata tafsir terverifikasi (`T044`), taksonomi epistemik (`ijma`, `jumhur`, `ikhtilaf`, pendapat ulama tunggal — `T045`), serta deteksi konflik teks/derajat/klaim antar sumber (`T046`).
