# Audit Metadata Hadits VitaNusa AI (`T043`)

> **Task:** `T043` (`DOC + TEST`)
> **Basis Audit:** Kueri *read-only* langsung terhadap tabel `hadiths` dan `sources_manifest` pada `backend/data/islamic/islamic_core.sqlite` (`29.233` total baris) serta kontrak `IslamicCorpus` pada `backend/app/islamic/corpus.py`.

---

## 1. Ringkasan Populasi Hadits per Koleksi & Derajat

Total baris di `hadiths`: **29.233** dari 6 koleksi (*Kutub as-Sittah* melalui pin `fawazahmed0/hadith-api` commit `df57907be35291c91ad6a6691180e22ca9920784`):

| Koleksi | `shahih` | `hasan` | `dhaif` | `maudhu` | `unknown` | Total |
|---|---:|---:|---:|---:|---:|---:|
| `bukhari` | 6.857 | 0 | 0 | 0 | 0 | 6.857 |
| `muslim` | 4.890 | 0 | 0 | 0 | 0 | 4.890 |
| `nasai` | 3.279 | 1.431 | 586 | 0 | 29 | 5.325 |
| `abudawud` | 2.190 | 896 | 1.310 | 3 | 6 | 4.405 |
| `ibnmajah` | 2.041 | 815 | 1.367 | 44 | 0 | 4.267 |
| `tirmidhi` | 547 | 1.908 | 999 | 16 | 19 | 3.489 |
| **Total** | **19.804** | **5.050** | **4.262** | **63** | **54** | **29.233** |

---

## 2. Distribusi `review_status` dan Gerbang Kualitas

Sesuai `docs/architecture/hadith-curation-manifest.json` yang diverifikasi oleh `Pemilik Repository VitaNusa (Human Owner)`:

| `review_status` | Rincian Derajat | Jumlah | Perlakuan Runtime `IslamicCorpus` |
|---|---|---:|---|
| `approved` | `19.771 shahih` + `5.038 hasan` | **24.809** | Diizinkan tampil di `/islamic/hadiths` dan `/ask` |
| `draft` | `4.262 dhaif` + `54 unknown` + `33 shahih` + `12 hasan` | **4.361** | Diblokir oleh filter wajib `review_status = 'approved'` |
| `rejected` | `63 maudhu` | **63** | Ditolak permanen dari output publik |

Catatan: **Nol** hadits berderajat `dhaif`, `maudhu`, atau `unknown` berstatus `approved`.

---

## 3. Kelengkapan Field Metadata (`29.233` Baris)

| Kolom Metadata | Terisi | Kosong | Status Audit |
|---|---:|---:|---|
| `collection` | 29.233 | 0 | 100% lengkap |
| `hadith_number` | 29.233 | 0 | 100% lengkap |
| `matan_arabic` | 29.233 | 0 | 100% lengkap |
| `translation_id` | 29.233 | 0 | 100% lengkap |
| `grade` | 29.233 | 0 | 100% lengkap |
| `grader_source` | 29.233 | 0 | 100% lengkap (atribusi muhaqqiq/penilai terisi) |
| `takhrij_notes` | 29.233 | 0 | 100% lengkap |
| `source_id` | 29.233 | 0 | 100% lengkap, terhubung ke `sources_manifest` |
| `book_name` | 28.973 | 260 | 99,11% terisi (260 entri tanpa nama kitab) |
| `sanad_summary` | 0 | 29.233 | 0% (gap untuk pengayaan ringkasan sanad di tahap lanjut) |

---

## 4. Kesimpulan & Batasan Operasional

1. Seluruh hadits yang diizinkan di runtime (`24.809`) memiliki matan Arab, terjemahan Indonesia, nomor hadits, koleksi, derajat (`shahih`/`hasan`), sumber pentahqiq (`grader_source`), catatan takhrij, dan ID sumber manifest yang lengkap.
2. Karena `sanad_summary` masih `NULL`/kosong pada seluruh `29.233` baris dan `260` entri belum memiliki `book_name`, sistem wajib jujur tidak mengarang rantai sanad lengkap bila data belum tersedia.
3. Penegakan kontrak integritas ini diverifikasi otomatis melalui regression test di `backend/tests/test_hadith_metadata_audit.py`.
