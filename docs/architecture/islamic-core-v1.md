# VitaNusa AI — Arsitektur Inti Lapisan Al-Qur'an & Hadits Terverifikasi (v1)

> **Status:** Spesifikasi Arsitektur v1 (`IS001`, kelas `DOC`)
> **Workspace Canonical:** `/root/VitaNusa-AI`
> **Tujuan:** Menjadikan Al-Qur'an dan Hadits yang terverifikasi sebagai fondasi rujukan dan pagar batas aplikasi secara teknis, terukur, dapat diaudit, dan bebas halusinasi dalil.

---

## 1. Identitas, Tujuan, dan Hubungan Sumber Kebenaran

Dokumen ini menjabarkan rancangan teknis tahap awal untuk mewujudkan amanat inti VitaNusa AI dalam [ROADMAP.md](../../ROADMAP.md) (Phase P4 *Islamic Knowledge Layer*, Phase P5 *Arabic Verification*, dan Phase P6 *Answer Verification*) serta [vitanusa-master-architecture-2026.md](../vitanusa-master-architecture-2026.md) (Phase 3–8).

Posisi dokumen ini terhadap sumber kebenaran repository mengikuti hierarki pada [.agents/AGENTS.md](../../.agents/AGENTS.md) §1 dan [vitanusa-constitution.md](../vitanusa-constitution.md):

1. **Kode dan test aktual** (`backend/app/main.py`, `backend/app/policy_engine.py`, `backend/app/policies/`, `backend/app/llm/guard.py`, `backend/app/responses.py`).
2. **Peta arsitektur induk** (`docs/vitanusa-master-architecture-2026.md`) dan **Konstitusi Nilai** (`docs/vitanusa-constitution.md`).
3. **Kontrak governance** (`AGENTS.md` dan `.agents/*`) serta **Sistem Hierarki Policy** (`docs/hierarchy-system.md`).
4. **Spesifikasi Lapisan Islam v1 ini** (`docs/architecture/islamic-core-v1.md`) dan **Roadmap/Tasks** (`ROADMAP.md`, `tasks/`).

**Misi utama arsitektur ini:**
- Menyediakan fondasi rujukan Al-Qur'an, analisa kata/bahasa Arab, tafsir, dan hadits yang **terverifikasi keasliannya** sehingga VitaNusa AI tunduk pada batas syariat secara nyata di level kode, bukan hanya slogan di dokumentasi.
- Memastikan VitaNusa AI tetap berada pada batas kewenangannya: memberikan rujukan dalil yang sahih/terverifikasi dan edukasi umum yang amanah, **bukan** berperan sebagai mufti, pemberi fatwa final, atau pengganti ulama maupun tenaga kesehatan.

---

## 2. Invarian Mutlak Anti-Penyelewengan Al-Qur'an & Hadits

Enam aturan berikut bersifat **wajib dan tidak dapat ditawar** pada seluruh implementasi (`IS002`–`IS006` dan seterusnya):

1. **Larangan Mutlak Generasi Wahyu oleh LLM**
   Teks Arab Al-Qur'an maupun matan Hadits **tidak pernah** boleh dihasilkan, dilengkapi, diperbaiki harakatnya, atau diparafrasekan oleh model bahasa (LLM). Seluruh teks ayat dan matan hadits wajib diambil **verbatim** (persis huruf demi huruf) dari korpus lokal yang terverifikasi checksum-nya.
2. **Atomisitas dan Keutuhan Ayat**
   Unit dasar Al-Qur'an adalah `(surah_number, ayah_number)`. Sistem **dilarang keras** menggabungkan dua ayat berbeda seolah-olah satu ayat (sebagaimana penegasan aturan QS. Al-Baqarah: 168 dan 172 pada [vitanusa-constitution.md](../vitanusa-constitution.md) §3) atau memotong bagian ayat secara serampangan hingga mengubah konteks makna.
3. **Pemisahan Empat Lapisan Epistemik**
   Setiap data dan respons sistem wajib memisahkan secara tegas empat lapisan berikut agar pengguna tidak pernah tertukar antara teks wahyu dan penafsiran:
   - **Lapisan 1 — Teks Primer (Wahyu / Riwayat):** Teks Arab Al-Qur'an verbatim beserta nomor surah:ayat, serta matan Hadits dengan kitab, nomor, sumber takhrij, dan derajat.
   - **Lapisan 2 — Terjemahan Terpisah:** Terjemahan dengan identitas penerjemah/edisi resmi di kolom terpisah dari teks Arab.
   - **Lapisan 3 — Analisa Bahasa, Tafsir & Ikhtilaf Ulama:** Analisa kata/akar kata/morfologi, *Asbabun Nuzul*, tafsir/syarah dengan nama kitab dan ulama, serta penanda *ijma'* atau *ikhtilaf* yang terdokumentasi.
   - **Lapisan 4 — Edukasi & Sintesis Aplikasi:** Penjelasan edukatif VitaNusa AI dan catatan batas kewenangan (bukan fatwa final, bukan diagnosis medis).
4. **Fail-Closed Saat Dalil Tidak Ada atau Korpus Rusak**
   Jika pertanyaan meminta ayat, hadits, atau hukum tertentu yang belum tersedia dalam korpus terverifikasi—atau jika pemeriksaan checksum integritas korpus gagal—sistem **wajib menolak mengarang dalil** dan menjawab secara jujur bahwa rujukan terverifikasi belum tersedia di sistem.
5. **Filter Derajat Hadits yang Ketat di v1**
   Pada v1, hanya hadits berstatus `shahih` atau `hasan` dengan kitab, nomor, `grader_source` (sumber pentahqiq), dan `verified_by` manusia yang tercatat yang boleh disajikan sebagai rujukan utama. Hadits berstatus `dhaif`, `maudhu`, atau `unknown` **dilarang** dijadikan dasar hukum atau anjuran.
6. **Human-in-the-Loop Syar'i untuk Kurasi Pengetahuan**
   Tidak boleh ada mekanisme *auto-publish* tafsir, hadits, maupun pemetaan topik ke dalil dari hasil scraping web atau keluaran LLM. Setiap entri tafsir, hadits, posisi ulama, dan pemetaan topik wajib berstatus `approved` oleh peninjau manusia yang berkompeten sebelum dapat disajikan ke pengguna.

---

## 3. Peta Pembangunan Bertingkat (M1 – M5)

Agar pembangunan tetap cepat, terukur, dan tidak membongkar ulang fondasi di tengah jalan, seluruh fitur dibangun bertahap di atas satu skema data inti:

| Tahap | Cakupan Lapisan | Keluaran Nyata |
|---|---|---|
| **M1 — Fondasi Verbatim & Anti-Halusinasi** *(prioritas terdekat)* | Korpus Al-Qur'an Utsmani (Tanzil) + Terjemahan Kemenag terpisah + verifikasi SHA-256 + lookup eksak (`QS surah:ayat`) + **Post-LLM Dalil Guard** | Teks ayat terkunci 100% verbatim; LLM tidak dapat menyelundupkan ayat/hadits karangan |
| **M2 — Analisa Per Kata, Akar Kata & Nahwu/Sharf** | Integrasi korpus linguistik Qur'ani terverifikasi (kata per kata, *judhur*/akar kata, lemma, POS, morfologi/*sharf*, sintaksis/*nahwu*, dan glosarium) | Penelusuran kata per kata, akar kata, bentuk kata, dan kemunculan lintas ayat secara deterministik |
| **M3 — Tafsir, Asbabun Nuzul & Hadits Terverifikasi** | Tabel tafsir klasik beratribusi kitab/ulama, *Asbabun Nuzul*, korpus Hadits Shahih/Hasan terkurasi, serta penanda *ijma'* vs *ikhtilaf* | Jawaban dilengkapi konteks tafsir & hadits terverifikasi dengan pemisahan tegas antara dalil dan pendapat ulama |
| **M4 — Integrasi Otak VitaNusa AI** | Integrasi M1–M3 ke `/ask`, Policy Engine (`IslamicBoundaryPolicy`, `HalalThayyibPolicy`), VitaCheck, Artikel, dan katalog/muamalah | Seluruh respons edukasi kesehatan, amanah, dan muamalah terhubung dengan rujukan dan pagar syariat yang terstruktur |
| **M5 — Antarmuka Studi Al-Qur'an (Frontend)** | Halaman *Qur'an & Dalil Explorer* (tampilan ayat verbatim, klik kata untuk akar/morfologi, panel tafsir & hadits terkait, bookmark; audio qari & tajwid warna di tahap lanjutan) | Pengalaman terpadu di UI publik tanpa meniru logika policy di sisi klien |

---

## 4. Skema Database SQLite Read-Only Terpadu (M1–M3 Ready)

### 4.1 Alasan Teknis Memilih SQLite Read-Only Lokal

Korpus terpadu disimpan sebagai satu berkas SQLite read-only (`backend/data/islamic/islamic_core.sqlite`) yang dibangun oleh skrip deterministik terpisah:

1. **Biaya operasional Rp0:** Berjalan lokal di proses backend tanpa server database eksternal berbayar.
2. **Pencarian cepat & terindeks:** Mendukung query eksak (`surah_number`, `ayah_number`, `root_arabic`) dan pencarian teks penuh lewat **FTS5** tanpa memuat puluhan megabyte JSON ke RAM.
3. **Integritas satu titik:** Seluruh isi korpus dapat diverifikasi dengan satu **SHA-256 checksum** pada manifes build sebelum backend melayani permintaan.
4. **Kompatibilitas dengan guard repository:** `scripts/check_suspicious_unicode.py` memindai berkas teks ter-track (`.md`, `.json`, `.py`, `.js`, `.html`, dll.) untuk karakter zero-width/bidi (`U+200B`, `U+200C`, `U+200D`, dll.). Menyimpan teks Arab terverifikasi di SQLite biner read-only menghindarkan bentrokan dengan guard teks sumber sekaligus menjaga imutabilitas data runtime.

### 4.2 DDL SQL Konseptual (Siap M1, M2, dan M3)

```sql
-- 1. Registri sumber hulu, lisensi, dan bukti verifikasi manusia
CREATE TABLE sources_manifest (
    source_id       TEXT PRIMARY KEY,
    category        TEXT NOT NULL CHECK (category IN (
                        'quran_text', 'quran_translation', 'morphology',
                        'tafsir', 'asbabun_nuzul', 'hadith', 'scholarly_position'
                    )),
    title           TEXT NOT NULL,
    author_or_org   TEXT NOT NULL,
    edition_version TEXT NOT NULL,
    license         TEXT NOT NULL,
    license_notes   TEXT NOT NULL,
    source_url      TEXT NOT NULL,
    sha256          TEXT NOT NULL,
    verified_by     TEXT NOT NULL,
    verified_at     TEXT NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('active', 'deprecated', 'blocked'))
);

-- 2. Metadata 114 surah
CREATE TABLE surahs (
    surah_number     INTEGER PRIMARY KEY CHECK (surah_number BETWEEN 1 AND 114),
    name_arabic      TEXT NOT NULL,
    name_latin       TEXT NOT NULL,
    name_id          TEXT NOT NULL,
    revelation_place TEXT NOT NULL CHECK (revelation_place IN ('makkiyah', 'madaniyah')),
    ayah_count       INTEGER NOT NULL CHECK (ayah_count > 0)
);

-- 3. Teks Arab Al-Qur'an verbatim (M1)
CREATE TABLE quran_verses (
    surah_number           INTEGER NOT NULL,
    ayah_number            INTEGER NOT NULL,
    text_uthmani           TEXT NOT NULL,
    text_imlaei_normalized TEXT NOT NULL,
    source_id              TEXT NOT NULL REFERENCES sources_manifest(source_id),
    verse_sha256           TEXT NOT NULL,
    PRIMARY KEY (surah_number, ayah_number),
    FOREIGN KEY (surah_number) REFERENCES surahs(surah_number)
);

-- 4. Terjemahan terpisah dari teks Arab (M1)
CREATE TABLE quran_translations (
    surah_number     INTEGER NOT NULL,
    ayah_number      INTEGER NOT NULL,
    lang             TEXT NOT NULL,
    translator_id    TEXT NOT NULL,
    translation_text TEXT NOT NULL,
    footnote         TEXT,
    source_id        TEXT NOT NULL REFERENCES sources_manifest(source_id),
    PRIMARY KEY (surah_number, ayah_number, lang, translator_id),
    FOREIGN KEY (surah_number, ayah_number) REFERENCES quran_verses(surah_number, ayah_number)
);

-- 5. Analisa per kata, akar kata, lemma, sharf, dan nahwu (siap M2)
CREATE TABLE quran_word_morphology (
    surah_number    INTEGER NOT NULL,
    ayah_number     INTEGER NOT NULL,
    word_position   INTEGER NOT NULL CHECK (word_position > 0),
    surface_arabic  TEXT NOT NULL,
    lemma           TEXT,
    root_arabic     TEXT,
    pos_tag         TEXT NOT NULL,
    morphology_json TEXT NOT NULL,
    syntax_role     TEXT,
    gloss_id        TEXT,
    gloss_en        TEXT,
    source_id       TEXT NOT NULL REFERENCES sources_manifest(source_id),
    PRIMARY KEY (surah_number, ayah_number, word_position),
    FOREIGN KEY (surah_number, ayah_number) REFERENCES quran_verses(surah_number, ayah_number)
);

CREATE INDEX idx_morphology_root ON quran_word_morphology(root_arabic);
CREATE INDEX idx_morphology_lemma ON quran_word_morphology(lemma);

-- 6. Tafsir klasik dan Asbabun Nuzul terkurasi (siap M3)
CREATE TABLE tafsir_entries (
    entry_id      TEXT PRIMARY KEY,
    surah_number  INTEGER NOT NULL,
    ayah_start    INTEGER NOT NULL,
    ayah_end      INTEGER NOT NULL,
    book_title    TEXT NOT NULL,
    scholar_name  TEXT NOT NULL,
    entry_type    TEXT NOT NULL CHECK (entry_type IN ('tafsir', 'asbabun_nuzul', 'fawaid')),
    content_text  TEXT NOT NULL,
    lang          TEXT NOT NULL,
    source_id     TEXT NOT NULL REFERENCES sources_manifest(source_id),
    review_status TEXT NOT NULL CHECK (review_status IN ('draft', 'approved', 'rejected')),
    verified_by   TEXT,
    verified_at   TEXT,
    CHECK (ayah_end >= ayah_start),
    FOREIGN KEY (surah_number, ayah_start) REFERENCES quran_verses(surah_number, ayah_number),
    FOREIGN KEY (surah_number, ayah_end) REFERENCES quran_verses(surah_number, ayah_number)
);

-- 7. Korpus Hadits terverifikasi dengan derajat dan takhrij (siap M3)
CREATE TABLE hadiths (
    hadith_id      TEXT PRIMARY KEY,
    collection     TEXT NOT NULL,
    book_name      TEXT,
    hadith_number  TEXT NOT NULL,
    matan_arabic   TEXT NOT NULL,
    sanad_summary  TEXT,
    translation_id TEXT NOT NULL,
    grade          TEXT NOT NULL CHECK (grade IN ('shahih', 'hasan', 'dhaif', 'maudhu', 'unknown')),
    grader_source  TEXT NOT NULL,
    takhrij_notes  TEXT,
    source_id      TEXT NOT NULL REFERENCES sources_manifest(source_id),
    review_status  TEXT NOT NULL CHECK (review_status IN ('draft', 'approved', 'rejected')),
    verified_by    TEXT,
    verified_at    TEXT
);

-- 8. Posisi ulama: pemisahan ketat ijma' vs ikhtilaf (siap M3)
CREATE TABLE scholarly_positions (
    position_id        TEXT PRIMARY KEY,
    topic_slug         TEXT NOT NULL,
    classification     TEXT NOT NULL CHECK (classification IN (
                           'ijma_documented', 'ikhtilaf', 'majority_opinion', 'single_scholar'
                       )),
    summary            TEXT NOT NULL,
    scholar_or_madhhab TEXT NOT NULL,
    citation_ref       TEXT NOT NULL,
    review_status      TEXT NOT NULL CHECK (review_status IN ('draft', 'approved', 'rejected')),
    verified_by        TEXT,
    verified_at        TEXT
);

-- 9. Pemetaan topik terkurasi ke dalil (tidak boleh otomatis tanpa review)
CREATE TABLE topic_dalil_map (
    topic_slug     TEXT NOT NULL,
    target_type    TEXT NOT NULL CHECK (target_type IN ('quran', 'hadith', 'tafsir', 'scholarly_position')),
    target_ref     TEXT NOT NULL,
    relevance_note TEXT NOT NULL,
    review_status  TEXT NOT NULL CHECK (review_status IN ('draft', 'approved', 'rejected')),
    verified_by    TEXT,
    verified_at    TEXT,
    PRIMARY KEY (topic_slug, target_type, target_ref)
);
```

*(Indeks pencarian teks penuh **FTS5** ditambahkan pada `quran_translations(translation_text)`, `tafsir_entries(content_text)`, dan `hadiths(translation_id)` saat skrip builder membangun `islamic_core.sqlite`.)*

---

## 5. Sumber Data Hulu & Kepatuhan Lisensi

Seluruh data dibangun **dari sumber hulu yang sah dan terbuka**, bukan menyalin atau melakukan *scraping* terhadap database aplikasi pihak ketiga (seperti aplikasi GTAF) tanpa izin tertulis.

| Lapisan | Sumber Hulu Target | Persyaratan Lisensi & Etika Wajib |
|---|---|---|
| **Teks Arab Al-Qur'an (M1)** | **Tanzil Project** (`tanzil.net`, Rasm Utsmani) | Teks **tidak boleh diubah** sedikit pun; sumber wajib dicantumkan secara jelas dengan tautan ke Tanzil. |
| **Terjemahan Indonesia (M1)** | **Kemenag RI** | Disimpan terpisah di `quran_translations`; nama edisi dan tahun terjemahan dicantumkan di `sources_manifest`. |
| **Per Kata, Akar Kata & Nahwu/Sharf (M2)** | **Quranic Arabic Corpus** (`corpus.quran.com`) | **Gerbang hukum wajib sebelum M2:** Korpus ini berlisensi **GNU GPL**. Sebelum diintegrasikan atau didistribusikan bersama aplikasi, manusia wajib memutuskan model distribusinya (mis. paket data/komponen terpisah yang patuh penuh terhadap syarat GPL dan atribusi) — dilarang menggabungkan tanpa audit lisensi tertulis. |
| **Tafsir & Hadits (M3)** | Kitab tafsir klasik domain publik / berlisensi terbuka yang jelas & himpunan Hadits Shahih/Hasan terkurasi | Wajib mencatat edisi kitab, pentahqiq, derajat hadits, serta tidak menyalin teks berhak cipta tanpa izin. |

---

## 6. Integrasi Pipeline `/ask`, Post-LLM Dalil Guard, & Response Contract

### 6.1 Alur Eksekusi di Backend

```text
Request (/ask)
  ↓
[1] Safety & Policy Engine (sudah ada: MedicalSafety, AuthorityBoundary, IslamicBoundary, HalalThayyib, ProductClaims)
  ↓
[2] Islamic Verified Retriever (BARU — deterministik dari islamic_core.sqlite)
    ├─ Cek integritas SHA-256 korpus; bila gagal → fail-closed
    ├─ Lookup eksak QS surah:ayat / hadith_id / topik terkurasi berstatus 'approved'
    └─ Hasilkan allowed_dalil_bundle (atau status "not_in_verified_corpus")
  ↓
[3] Structured Response Builder
    ├─ Pasang teks ayat/hadits VERBATIM + sumber pada payload terstruktur
    └─ LLM (opsional, bila Ollama live aktif) hanya menyusun pengantar edukatif di luar teks dalil
  ↓
[4] Post-LLM Dalil Guard (BARU — ekstensi backend/app/llm/guard.py)
    └─ Validasi output LLM terhadap allowed_dalil_bundle
       ├─ Lolos → kirim jawaban
       └─ Gagal (ada dalil tak terverifikasi) → TOLAK output LLM, fallback ke jawaban deterministik aman
  ↓
AskResponse (backward-compatible)
```

### 6.2 Kontrak Post-LLM Dalil Guard (`backend/app/llm/guard.py`)

Saat ini `backend/app/llm/guard.py` baru menyaring pola klaim medis dan klaim halal/haram (`_UNSUPPORTED_HALAL`, `_UNSUPPORTED_HARAM`, dll.). Di `IS003`, guard ini diperluas dengan lapisan verifikasi dalil pasca-generasi:

1. **Deteksi kutipan dalil pada output LLM:**
   - Pola rujukan surah/ayat (mis. `QS`, `Q.S.`, `Surah`, pola nomor `surah:ayat`).
   - Pola rujukan hadits (mis. `HR.`, `H.R.`, `diriwayatkan oleh`, `Rasulullah bersabda`, `Nabi bersabda`).
   - Keberadaan blok aksara Arab (`\u0600-\u06FF`).
2. **Pencocokan ketat ke `allowed_dalil_bundle`:**
   - Setiap nomor surah:ayat, referensi kitab/nomor hadits, dan fragmen aksara Arab yang muncul pada output LLM **wajib cocok persis** (setelah normalisasi karakter yang diizinkan, tanpa mengubah huruf/kata) dengan entri yang memang diambil oleh retriever pada request tersebut.
   - Jika `allowed_dalil_bundle` kosong tetapi output LLM memunculkan satu saja kutipan QS/HR/teks Arab → **wajib ditolak**.
3. **Perilaku Fail-Closed:**
   - Penolakan mengembalikan `LlmGuardDecision(allowed=False, reason="unverified_dalil_in_llm_output", ...)` dan caller di `backend/app/main.py` otomatis melakukan fallback ke `rule_based_answer` yang deterministik dan aman.
   - Penolakan dicatat di audit log tanpa membocorkan data sensitif.

### 6.3 Kontrak `AskResponse` (Backward-Compatible)

Seluruh field `AskResponse` yang sudah dipakai frontend lama tetap dipertahankan tanpa perubahan nama atau makna (`answer`, `intent`, `safetyLevel`, `disclaimer`, `recommendedAction`, `actions`, `sources`, `quranicReflection`, `policyDecision`, `sessionId`).

Ditambahkan satu field opsional baru `islamicEvidence` (bernilai `null` jika tidak relevan dengan pertanyaan) dengan struktur:

```json
{
  "islamicEvidence": {
    "status": "verified_match | not_in_verified_corpus | corpus_unavailable | boundary_restricted",
    "verses": [
      {
        "surahNumber": 2,
        "ayahNumber": 168,
        "textUthmani": "...",
        "translationId": "...",
        "sourceRef": "tanzil-uthmani + kemenag-id"
      }
    ],
    "hadiths": [],
    "scholarlyNotes": [],
    "uncertaintyNote": "Bila rujukan belum tersedia atau ada ikhtilaf, dijelaskan jujur di sini.",
    "boundaryNote": "Edukasi dan rujukan terverifikasi; bukan fatwa final."
  }
}
```

### 6.4 Ketahanan Supply Chain & Integritas Build

Untuk mencegah manipulasi pada rantai pasok data maupun dependensi backend:
- Skrip builder korpus membaca berkas sumber hulu yang dipin **SHA-256**-nya di `sources_manifest`, lalu menulis `islamic_core.sqlite` beserta `manifest.json` checksum-nya.
- Runtime backend hanya membuka `islamic_core.sqlite` dalam mode **read-only** (`?mode=ro` URI SQLite) dan memverifikasi SHA-256 korpus saat startup/load.
- Hardening pin versi + hash dependensi Python (`backend/requirements.txt` / lockfile) dan pinning SHA penuh pada GitHub Actions (`.github/workflows/ci.yml`) tetap dikerjakan pada jalur paralel terpisah (`CONFIG + CI`) dengan human approval tertulis karena menyentuh area terlindungi.

---

## 7. Pecahan Task Lanjutan (`IS002` – `IS006`)

| Task ID | Kelas | Memerlukan Human Approval? | Scope Utama | Gate Minimum |
|---|---|---|---|---|
| **`IS002`** | `CODE + TEST` | **Ya** (tertulis di file task sebelum edit) | `backend/app/islamic/corpus.py`, `backend/app/islamic/verifier.py`, skrip builder non-runtime/data M1, serta unit & checksum integrity tests | `unittest` backend lulus, test anti-penggabungan ayat, test fail-closed saat checksum rusak, review terpisah |
| **`IS003`** | `CODE + TEST` | **Ya** | Ekstensi Post-LLM Dalil Guard di `backend/app/llm/guard.py` + regression tests anti-halusinasi ayat & hadits | Unit & regression test guard menolak ayat/hadits karangan LLM, review terpisah |
| **`IS004`** | `CODE + TEST` | **Ya** | `backend/app/islamic/retriever.py`, integrasi `backend/app/main.py`, `backend/app/schemas.py`, `backend/app/responses.py`, + API behavior tests | Seluruh test backend lama (330+) & baru lulus, smoke test HTTP lulus, review terpisah |
| **`IS005`** | `DOC + TOOL + CODE + TEST` | **Ya** (+ keputusan lisensi GPL) | M2: Audit lisensi **Quranic Arabic Corpus** (GNU GPL), loader kata/akar kata/morfologi, serta query endpoint/retriever | Audit lisensi terdokumentasi sebelum kode M2 ditulis, test lookup akar kata & morfologi, review terpisah |
| **`IS006`** | `DOC + CODE + TEST` | **Ya** (+ verifikasi manusia berilmu syar'i) | M3: Impor & verifikasi Tafsir klasik, *Asbabun Nuzul*, Hadits Shahih/Hasan, serta penanda *ijma'*/*ikhtilaf* | Filter keras hanya `shahih`/`hasan` + `review_status='approved'`, test pemisahan lapisan wahyu vs tafsir, review terpisah |

*(Catatan status rilis Kutubus Sittah, Pinning Sumber, & Tafsir — `IS008` / `IS009`:)*
- *Korpus Hadits mendukung 6 kitab **Kutubus Sittah** (`bukhari`, `muslim`, `abudawud`, `tirmidhi`, `nasai`, `ibnmajah`) dengan sumber hulu ter-pin ke revisi commit Git immutable (`cltk/arabic_morphology_quranic-corpus@b5abd4d8fadd775f3329f34cbe10531fac71e391`, `fawazahmed0/hadith-api@df57907be35291c91ad6a6691180e22ca9920784`) dan diverifikasi SHA-256 pra-ingest terhadap `docs/architecture/islamic-source-pins.json` sebelum dimasukkan ke SQLite.*
- *Klasifikasi hadits mengikuti manifes kurasi manusia (`docs/architecture/hadith-curation-manifest.json`): Sunan mewajibkan minimal `min_graders >= 2` penilai tercatat tanpa nilai `dhaif`/`maudhu`/`unknown`; entri dengan `< 2` penilai atau perselisihan/kelemahan ditahan sebagai `draft` dengan `takhrij_notes` lengkap dan dikecualikan dari `hadiths_fts` serta retrieval. Identitas peninjau manusia (`reviewed_by` / `verified_by`) dipisahkan ketat dari provenance build (`built_by`).*
- *Skema dan accessor read-only Tafsir/`Asbabun Nuzul` & *ikhtilaf* (`tafsir_entries`, `scholarly_positions`, `get_tafsir`, `get_scholarly_positions`) telah tersedia dan teruji, namun **konten tafsir terkurasi belum dipasok pada rilis ini** hingga sumber klasik berlisensi terbuka dan terverifikasi manusia disetujui secara eksplisit.*

*(Catatan: `IS001` adalah task kelas `DOC` saja dan tidak mengubah `backend/app/`, `frontend`, `scripts/`, `CI`, maupun manifest dependensi.)*
