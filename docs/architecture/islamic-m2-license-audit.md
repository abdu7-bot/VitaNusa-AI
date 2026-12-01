# Audit Kepatuhan Lisensi M2 — Quranic Arabic Corpus v0.4

> **Task:** `IS005` (`DOC + TOOL + CODE + TEST`)
> **Gerbang Wajib:** Sesuai `docs/architecture/islamic-core-v1.md` §5, integrasi data morfologi Al-Qur'an wajib mendokumentasikan audit lisensi **Quranic Arabic Corpus** sebelum kode M2 ditulis.

---

## 1. Identitas Sumber Hulu

- **Nama dataset:** Quranic Arabic Corpus (Morphology, version 0.4)
- **Pencipta / Hak cipta:** Copyright (C) 2011 Kais Dukes, University of Leeds (`http://corpus.quran.com`)
- **Sumber distribusi:** Mirror resmi `cltk/arabic_morphology_quranic-corpus` (`quranic-corpus-morphology-0.4.txt`)
- **Lisensi:** **GNU General Public License (GNU GPL)** disertai syarat penggunaan verbatim:
  1. Dilarang mengubah teks atau anotasi asli (*CHANGING IT IS NOT ALLOWED*).
  2. Wajib mencantumkan atribusi jelas kepada **Quranic Arabic Corpus** dan tautan `http://corpus.quran.com`.
  3. Wajib menyertakan teks pemberitahuan hak cipta dan lisensi pada distribusi turunan yang memuat porsi substansial dari berkas dataset tersebut.

---

## 2. Arsitektur Kepatuhan di VitaNusa AI

Untuk menjaga kepatuhan hukum, etika amanah, dan kebersihan repository:

1. **Pemisahan data hulu dari source code ter-track:**
   - Berkas mentah `quranic-corpus-morphology-0.4.txt` dan hasil kompilasi SQLite (`backend/data/islamic/islamic_core.sqlite`) **tidak** disalin ke dalam kode sumber Git (direktori `backend/data/` berada pada `.gitignore`).
   - Pengambilan dan verifikasi dataset hanya dijalankan secara eksplisit oleh pengelola melalui perkakas non-runtime [scripts/build_islamic_corpus.py](../../scripts/build_islamic_corpus.py) (`--fetch-morphology` / `--morphology-file`).
2. **Atribusi & Jejak Audit Runtime:**
   - Tabel `sources_manifest` di `islamic_core.sqlite` menyimpan ID `quranic-arabic-corpus-v0.4`, hak cipta penuh, jenis lisensi (`GNU GPL + Verbatim Terms`), URL resmi `http://corpus.quran.com`, SHA-256 berkas hulu, dan status aktif.
   - Endpoint `GET /islamic/sources` dan footer antarmuka `quran.html` menampilkan atribusi eksplisit beserta tautan ke `http://corpus.quran.com` dan `https://tanzil.net`.
3. **Imutabilitas & Integritas:**
   - Pembacaan oleh backend tetap 100% read-only (`?mode=ro` + `PRAGMA query_only = ON`) dan hanya melayani baris morfologi dari sumber yang berstatus `active` di `sources_manifest`.
