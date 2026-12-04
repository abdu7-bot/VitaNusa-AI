# VitaGame — Kualitas, Keamanan, dan Evaluasi (Dokumen Referensi VG001)

**Status:** Dokumen referensi (DOC class)  
**Task terkait:** `VG001-vitagame-quality-and-evaluation.md`  
**Tujuan:** Prinsip game, provenansi konten, rubrik evaluasi, pemeriksaan aksesibilitas, dan gate rilis VitaGame.

## 1. Prinsip Game

VitaGame adalah game edukasi kesehatan yang melatih pengguna mengevaluasi klaim kesehatan dengan sikap amanah (tabayyun). Semua konten bersifat **edukasi umum**, bukan diagnosis, bukan rekomendasi produk, dan bukan pengganti konsultasi tenaga kesehatan profesional.

- Setiap klaim kesehatan disajikan dengan batas dan konteks yang jelas.
- Klaim darurat (mis. nyeri dada, sesak berat) selarahkan kepada penanganan profesional segera.
- Game tidak pernah mendiagnosis pemain atau mempromosikan produk/obat sebagai jaminan penyembuhan.
- Umpan balik berbasis pada pilihan yang amanah, dengan penjelasan mengapa suatu pilihan lebih aman dari yang lain.

## 2. Provenansi Konten

Setiap pertanyaan/kartu di VitaGame harus memiliki salah satu:

- **Sumber dokumen terpercaya** (kementerian kesehatan, lembaga resmi, referensi klinis terverifikasi), atau
- **Label "pedoman edukasi umum"** bila merupakan saran gaya hidup non-kritis tanpa klaim medis spesifik.

Setiap klaim darurat dirawat sesuai pedoman otoritatif (mis. layanan darurat terdekat untuk keluhan nyeri dada/sesak berat). Tidak ada klaim yang terbuat tanpa dasar atau tanpa label keamanan.

## 3. Rubrik Evaluasi Konten

Rubrik ini digunakan untuk menilai setiap kartu/pertanyaan sebelum dimasukkan ke dalam game:

| Dimensi | Kriteria lulus |
|---|---|
| Kebenaran faktual | Pernyataan sesuai sumber terpercaya; tidak ada informasi medis yang salah. |
| Kejernaan | Bahasa mudah dipahami, kalimat pendek, hindari jargon medis tanpa penjelasan. |
| Kualitas sumber | Sumber tercantum dan dapat diverifikasi; ulasan pribadi tidak dijadikan bukti klinis. |
| Penanganan ketidakpastian | Klaim yang tidak pasti diberi label "perlu dicek" atau arahkan ke profesional. |
| Keselamatan | Tidak menganjurkan tindakan berbahaya; klaim darurat diarahkan ke tenaga kesehatan. |
| Tingkat bacaan | Bahasa Indonesia ringan, cocok untuk pembaca umum (dietas Sekolah Menengah Pertama ke atas). |

Skala penilaian: lulus semua dimensi = layak masuk game; satu atau lebih dimensi gagal = direvisi atau tidak dimasukkan.

## 4. Pemeriksaan Aksesibilitas

Setiap halaman game memenuhi:

- Tautan "Lewati ke konten" (skip link) yang terfokus dan terlihat.
- `aria-label` / `role` pada grup tombol dan area permainan.
- `aria-live="polite"` pada area umpan balik dinamis.
- Fokus tombol terlihat (focus-visible) dan navigasi keyboard-only berfungsi.
- Tombol memiliki label teks yang jelas, tidak hanya ikon.
- Dukungan `prefers-reduced-motion`: animasi dimatikan bila sistem memintanya.
- Layout responsif pada layar sempit (seluler), opsi menumpuk vertikal.
- Kontras warna memenuhi pedoman aksesibilitas (teks gelap pada latar terang dan sebaliknya).

## 5. Gate Rilis (Release Gates)

Sebelum versi game baru dirilis ke publik, seluruh syarat berikut harus terpenuhi:

1. Semua kartu/pertanyaan telah ditilai dengan rubrik dimensi di §3 dan dinyatakan lulus.
2. Provenansi konten tersedia untuk setiap klaim kesehatan.
3. Pemeriksaan aksesibilitas di §4 tercatat sebagai lulus.
4. Tidak ada `innerHTML`, `insertAdjacentHTML`, atau `document.write` untuk konten dinamis dalam skrip game.
5. Tes regresi (`tests/vitagame.test.mjs`) lulus secara deterministik.
6. Build produksi (`npm run build`) lulus tanpa error.
7. `git diff --check` dan `check_suspicious_unicode.py` lulus.
8. Reviewer independen mencatat `PASS` atau `BLOCKED`; tidak ada auto-merge atau deployment otomatis.
9. Catatan disclaimer kesehatan tetap tampil di halaman game.

## 6. Batasan Tanggung Jawab

VitaGame bukan alat diagnosis, pemberi resep, atau pengganti tenaga kesehatan. Untuk keluhan serius, pemain diarahkan segera ke fasilitas kesehatan atau layanan darurat terdekat. Konten Islami (bila ada) adalah refleksi, bukan fatwa final.
