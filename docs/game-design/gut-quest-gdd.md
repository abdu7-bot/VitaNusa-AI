# Game Design Document (GDD)

**Judul Kerja:** Gut Quest: Microbiome Empire  
**Genre:** Simulation + Management + Light RPG  
**Platform:** Mobile (Android & iOS) prioritas; ekstensi PC (web/desktop)  
**Target Audience:** Dewasa 18–40 tahun yang peduli kesehatan pencernaan, imunitas, dan gut-brain axis  
**Core Fantasy:** Pemain menjadi "Microbiome Architect" yang membangun dan menjaga kerajaan mikroba di dalam usus manusia. Setiap keputusan makan, tidur, stres, dan olahraga di kehidupan nyata berdampak langsung ke dunia game.  
**Dokumen:** GDD resmi untuk producer dan lead designer — siap presentasi investor & tim pengembang  
**Status:** Draft v1.0 (MVP siap rencana pengembangan)  
**Disclaimer Kesehatan:** Game ini bersifat edukasi dan serius game (serious game). Tidak menggantikan diagnosis, resep, atau konsultasi tenaga kesehatan profesional.

---

## 1. High Concept

Gut Quest: Microbiome Empire adalah simulation-management light RPG di mana pemain bertindak sebagai "Microbiome Architect" yang membangun dan memelihara ekosistem mikroba dalam usus manusia. Keputusan gizi, tidur, stres, aktivitas fisik, dan asupan air di kehidupan nyata diinput ke dalam game dan diterjemahkan menjadi sumber daya, event, dan ancaman di dalam dunia usus. Pemain membangun bangunan (Probiotic Farm, Immune Tower, Prebiotic Grove), mengatur populasi mikroba baik versus mikroba buruk, dan mempertahankan tubuh dari invasi patogen. Setiap hari memberikan "Gut Health Score" dan umpan balik yang memotivasi pemain untuk membuat pilihan gaya hidup yang lebih sehat. Game ini menyatukan gameplay menyenangkan dengan edukasi kesehatan berbasis bukti, tanpa memberikan klaim medis atau diagnosis.

---

## 2. Core Gameplay Loop

### 2.1 Daily Core Loop (Loop Harian)

1. **Input Real-Life**  
   Pemain memasukkan data harian: makanan (scan barcode / foto / pilih manual), kualitas tidur, tingkat stres, aktivitas fisik, dan asupan air.

2. **Proses di Dunia Usus**  
   Data diterjemahkan menjadi resource dan event di dalam usus. Makanan sehat menyediakan nutrisi untuk bakteri baik; makanan tinggi gula / ultra-proses memperkuat bakteri buruk dan memicu "invasi patogen"; tidur buruk dan stres tinggi memberikan debuff yang melambat regenerasi mikroba dan melemahkan pertahanan tubuh.

3. **Kelola & Bertindak**  
   Pemain memasuki dunia usus untuk: membangun/upgrade bangunan (Probiotic Farm, Immune Tower, Prebiotic Grove), mengatur populasi mikroba, melawan invasi patogen, dan mengumpulkan resource serta research point.

4. **Feedback & Reward**  
   Pemain menerima Gut Health Score harian, unlock item / mikroba baru / area baru, dan melihat dampak visual langsung (usus menjadi lebih sehat atau rusak).

5. **Kembali ke Kehidupan Nyata**  
   Game memberikan rekomendasi kecil untuk hari berikutnya (contoh: "Besok coba tambah serat" atau "Tidur sebelum jam 23.00 agar mikroba regenerasi lebih baik").

Loop diulang setiap hari dan terasa bermakna karena keputusan nyata pemain memengaruhi dunia game secara langsung.

### 2.2 Weekly Loop (Loop Mingguan)

- Menyelesaikan Weekly Challenge (contoh: "7 hari tanpa makanan ultra-proses" atau "rata-rata tidur 7 jam+ selama seminggu").
- Membuka area baru di usus atau mengalahkan "Boss Patogen" mingguan.
- Mendapatkan reward besar dan upgrade permanen.

### 2.3 Long-Term Loop (Loop Jangka Panjang)

- Mengembangkan Kerajaan Mikroba dari level 1 menjadi ekosistem stabil dan kuat.
- Membuka cerita dan lore tentang gut-brain axis.
- Mencapai berbagai ending berdasarkan kebiasaan kesehatan jangka panjang pemain.

---

## 3. Main Mechanics

### 3.1 Sistem Scan Makanan / Input Nutrisi

Pemain dapat memasukkan makanan melalui tiga metode:
- **Scan barcode:** membaca label gizi dan mencocokkan dengan database nutrisi (kalori, serat, gula, lemak jenuh, protein, probiotik alami).
- **Foto makanan:** ai-assisted food recognition (versi lanjutan) untuk mengidentifikasi estimasi porsi dan jenis makanan.
- **Pilih manual:** dari daftar makanan umum yang sudah dikategorikan (sehat / netral / risiko).

Setiap makanan memberikan "nutrient package" yang dikirim ke dunia usus:
- Serat → prebiotic resource untuk bakteri baik.
- Gula tambahan tinggi → food untuk bakteri buruk + risiko invasi.
- Makanan fermen (yogurt, kefir, tempe, kimchi) → probiotic resource langsung.
- Ultra-proses → debuff sementara dan peningkatan "inflammation level."

### 3.2 Sistem Keseimbangan Mikroba (Good vs Bad Bacteria)

Dua fraksi mikroba utama:
- **Good Bacteria (Probiotic):** Bifido, Lacto, Akkermansia, dll. Menghasilkan resource "Immunity" dan "Short-Chain Fatty Acid (SCFA)." Membangun bangunan dan pertahanan.
- **Bad Bacteria (Pathogen/Opportunistic):** Candida, Clostridium, H. pylori-ish, dll. Berkembang saat gula tinggi, stres, atau tidur buruk. Membangun "Toxin Tower" dan memicu invasi.

Sistem ini menggunakan rasio (Good : Bad). Jika rasio melewati ambang batas, pemain menerima peringatan dan debuff Gut Health Score. Pemain dapat memindahkan mikroba antar "colon zone" untuk mengoptimalkan keseimbangan.

### 3.3 Sistem Usus Health Score (Gut Health Score)

Skor harian 0–100 yang dihitung berdasarkan:
- Keseimbangan mikroba (Good : Bad).
- Kualitas dan konsistensi input makanan.
- Tidur, stres, aktivitas fisik, asupan air.
- Keberhasilan menangani invasi patogen harian.

Skor dikategorikan:
- **85–100:** Empire Sehat (bonus resource, unlock cepat).
- **65–84:** Stabil (gameplay normal).
- **45–64:** Perlu Perhatian (debuff ringan, rekomendasi interven).
- **< 45:** Krisis Usus (boss invasi otomatis, wajib intervensi).

Skor tidak pernah memberikan diagnosis. Skor disertai disclaimer: "Skor ini adalah indikator gaya hidup, bukan diagnosis medis."

### 3.4 Integrasi Data Real-Life (Tidur, Stres, Olahraga, Water Intake)

Setiap kategori real-life mempengaruhi parameter dunia usus:
- **Tidur:** < 6 jam → debuff regenerasi mikroba 25%; ≥ 7 jam → bonus regenerasi 15%.
- **Stres:** Tinggi → cortisol level naik, memperlambat pertumbuhan bakteri baik dan membuka jalan bagi patogen.
- **Olahraga:** ≥ 30 menit sedang/berat → bonus motility dan SCFA production.
- **Water Intake:** ≥ 2 liter → bonus transit dan penaikan "mucus layer" (pertahanan awal usus).

Data dapat diinput manual atau tersinkronkan dengan wearable/app kesehatan (versi lanjutan, dengan izin pengguna).

### 3.5 Progression & Unlock System

- **Player Level:** Naik melalui XP yang diperoleh dari input harian konsisten dan menangani invasi.
- **Microbiome Level:** Setiap zona usus (Duodenum, Jejunum, Ileum, Colon) memiliki level sendiri. Naik level membuka mikroba dan bangunan baru.
- **Microbe Collection:** Kumpulan mikroba baik yang dapat dikoleksi, ditempatkan, dan diupgrade. Setiap mikroba memiliki spesialisasi (immunity, digestion, mood, skin).
- **Research Point:** Diperoleh dari managing yang sukses. Digunakan untuk unlock "gut-brain axis knowledge," resep makanan sehat, dan tips kesehatan.
- **Building Upgrade:** Probiotic Farm (produksi bakteri baik), Immune Tower (pertahanan dari patogen), Prebiotic Grove (produksi seret resource), Mucus Barrier (pertahanan pasif).

---

## 4. Game Modes

### 4.1 Campaign Mode (Mode Utama)

Cerita progresif dari kolonisasi usus yang rusak menjadi kekaisaran mikroba yang makmur. Setiap bab mewakili salah satu pilar kesehatan: nutrisi, tidur, stres, aktivitas, dan microbiome diversity.

### 4.2 Daily Challenge Mode

Tantangan harian singkat (5–10 menit) yang mengarahkan perilaku tertentu, contoh: "Hari Ini Tanpa Gula Tambah" atau "Minum Air 2 Gelas Sebelum Makan." Selesai memberikan bonus resource dan streak.

### 4.3 Weekly Boss Mode

Setiap minggu muncul "Boss Patogen" (contoh: Candida Overgrowth, H. Pylori Invasion) yang memerlukan strategi komposisi mikroba dan resource tertentu untuk dikalahkan. Reward: mikroba legendaris dan skin zona usus.

### 4.4 Sandbox Mode (Versi Lanjutan)

Pemain dapat bereksperimen dengan komposisi mikroba dan makanan tanpa konsekuensi skor. Cocok untuk edukasi dan eksperimentasi bebas.

---

## 5. Narrative & World Building

### 5.1 Cerita Singkat

Manusia adalah "The Host," raksasa yang tidak sadar akan kerajaan mikroba di dalam ususnya. Pemain dipilih sebagai Microbiome Architect — seseorang yang dapat berkomunikasi dengan mikroba melalui antarmuka canggih. Misi: membangun kembali kekaisaran mikroba yang rusak akibat gaya hidup modern (makan ultra-proses, tidur tidak teratur, stres kronis) sebelum Host mengalami gangguan kesehatan serius.

### 5.2 Karakter Utama

- **The Architect (Pemain):** Pengambil keputusan dan pembangun kerajaan mikroba.
- **Probi (Mascot):** Bakteri baik ramah yang menjadi panduan dan narator.
- **Gut-Brain Oracle:** Entitas misterius yang memberikan wawasan tentang hubungan usus dan otak (mood, fokus, kecemasan).
- **Boss Patogen:** Representasi visual dari ancaman kesehatan (contoh: Sugar Slime, Ultra-Processed Golem, Stress Hydra).

### 5.3 Lore Singkat

Setiap zona usus memiliki sejarah dan ekosistem sendiri. Colon adalah ibukota dengan biodiversitas tertinggi. Small intestine adalah jalur perdagangan nutrisi. Pemain membaca "Microbe Codex" sambil bermain — entri edukatif tentang setiap mikroba, manfaatnya, dan sumber makanan yang mendukungnya. Semua konten edukasi diformulasikan sebagai informasi umum, bukan saran medis.

---

## 6. Art Style & Visual Direction

### 6.1 Gaya Visual

- **Stylized 2.5D / Isometric:** Warna cerah, mikroba digambarkan sebagai karakter lucu dan memersonakan (bakteri baik berbentuk bulat, halus, warna hijau/biru; bakteri buruk berbentuk licin, warnanya kelabu/hitam dengan sorotan merah).
- **Organic & Bioluminescent:** Dunia usus tampak seperti organisme hidup yang bernada, dengan ledakan warna saat mikroba sehat dan tampak kusam/kelabu saat usus dalam kondisi buruk.
- **UI Clean & Medical-Friendly:** Iconografi jelas, tipografi mudah dibaca, kontras tinggi untuk aksesibilitas.

### 6.2 Visual Progression

- Usus sehat: tanaman prebiotic tumbuh subur, mikroba berwarna cerah, arus nutrisi halus.
- Usus rusak: struktur runtuh, mikroba buruk merayap, arus nutrisi kekentalan dan berwarna coklat kehitaman.

### 6.3 Sound Design

Musik ambient organik, efek suara "glut" dan "grow" saat mikroba berkembang, suara peringatan ringan saat stres/tidur buruk. Tidak ada suara medis yang menakutkan.

---

## 7. Monetization Strategy (Etis)

Monetisasi dirancang **tidak memaksa pemain untuk berisiko kesehatan** dan tidak mengunci fitur kesehatan di balik pembayaran.

| Model | Detail |
|-------|--------|
| **Free-to-Play dengan IAP opsi** | Core gameplay gratis. IAP hanya untuk kosmetik (skin zona usus, outfit Probi, frame profil) dan convenience (slot ekspor progresi tambahan). |
| **Battle Pass Musiman (opsional)** | Reward kosmetik dan resource non-kesalahan. Tidak memberikan keuntungan medis atau skip mekanisme kesehatan. |
| **Tanpa Energi/Stamina yang menghentikan edukasi** | Pemain selalu dapat menginput makanan dan melihat edukasi tanpa batasan waktu paksa. |
| **Tanpa iklan mengganggu pada fitur kesehatan** | Jika ada iklan, hanya rewarded video opsi untuk item kosmetik, tidak pada layar skor kesehatan atau rekomendasi. |
| **Langganan "Wellness Insights" (versi lanjutan)** | Akses ke analisis tren panjang, ekspor laporan kebiasaan, dan konten edukasi tambahan. Tidak menyediakan diagnosis. |

**Prinsip:** Pendapatan berasal dari estetik dan kenyamanan, bukan dari menunda atau membatasi akses ke informasi kesehatan.

---

## 8. Retention & Habit-Forming Design (Behavioral Science)

### 8.1 Streak & Habit Stacking

- Streak harian untuk input makanan dan tidur. Streak 3, 7, 30 hari memberikan reward bertambah.
- Habit stacking: menyarankan pasangan kebiasaan (contoh: "minum air setelah bangun" → "makan serat sarapan").

### 8.2 Pemulihan Lembut Tanpa Rasa Bersalah (Gentle Recovery)

- Jika pemain melewatkan beberapa hari input, zona usus hanya beristirahat sementara tanpa hukuman atau rasa bersalah. Cukup 1 input kebiasaan sehat untuk menghidupkan kembali aktivitas ekosistem secara bertahap.

### 8.3 Milestone & Eksplorasi Transparan (Tanpa Loot Acak)

- Pembukaan mikroba baru dan bangunan menggunakan jalur pencapaian yang jelas dan deterministik (*opt-in*), bukan hadiah acak (*variable-ratio loot*) atau mekanik peluang tersembunyi.

### 8.4 Goal Gradient Effect

- Progress bar terlihat jelas ke unlock mikroba/bangunan berikutnya. Semakin dekat target, semakin tinggi motivasi menyelesaikan.

### 8.5 Social Accountability (Opsional, Opt-in)

- Teman sejenjang dapat saling mengirim "probiotic gift" (non-medis) dan melihat progres teman dalam bentuk grup anonim. Tidak membagikan data kesehatan pribadi tanpa izin eksplisit.

### 8.6 Fogg Behavior Model

- **Trigger:** Notifikasi ringan pada waktu sarapan/makan malam.
- **Ability:** Input makanan dalam < 60 detik (scan barcode/cepat).
- **Reward:** Gut Health Score dan umpan balik visual langsung.

---

## 9. Risk & Mitigation

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| **Klaim medis yang tidak didukung** | Pemain menganggap game sebagai diagnosis atau pengganti dokter. | Disclaimer tegas di layar awal dan setiap skor. Tidak ada kata "sembuh," "obat," "diagnosis," atau "penangguna." Konten diformulasikan sebagai edukasi umum. |
| **Ketergantungan game pada pola makan** | Pemain menjadi over-monitor atau cemas akan makanan. | Tidak ada penalti berat pada satu kali pilihan buruk. Fokus pada pola jangka panjang, bukan kontrol makan ekstrim. |
| **Data kesehatan bocor** | Input makanan, tidur, stres adalah data sensitif. | Enkripsi data, simpan lokal prioritas, opsi export/import pengguna, tidak menjual data ke pihak ketiga, kebijakan privasi transparan. |
| **Akurasi input makanan** | Pemain salah mencatat makanan, menghasilkan salah insight. | Label estimasi, opsi koreksi manual, dan peringatan "ini adalah estimasi, bukan catatan medis resmi." |
| **Exploit monetisasi pada pengguna rentan** | Anak-anak atau orang dengan gangguan makan terkena dampak. | Tidak ada mekanisme diet ekstrem. Usia minimum 13+ (dari persetujuan orang tua), konten dewasa 18+ ditargetkan. |

**Medical Claim Boundary:** Game ini menggunakan kata-kata seperti "dukungan," "indikator," "edukasi," dan "gaya hidup." Tidak pernah menggunakan "klinis," "terapi," "obat," "sembuh," atau "diagnosis."

---

## 10. MVP Feature List (Versi Pertama Siap Peluncuran)

| Fitur | Deskripsi |
|-------|-----------|
| Input makanan manual + scan barcode sederhana | 3 metode input, database makanan umum. |
| Sistem keseimbangan mikroba Good vs Bad | Rasio mikroba, debuff/buff berdasarkan input. |
| Gut Health Score harian | Skor 0–100 dengan kategori dan disclaimer. |
| Integrasi tidur, stres, olahraga, air | Input manual harian dengan efek pada dunia usus. |
| 6 bab / 16 skenario cerita | Progresi zona usus dari Duodenum hingga Colon. |
| Probiotic Farm, Immune Tower, Prebiotic Grove | 3 bangunan dasar yang dapat diupgrade. |
| Weekly Challenge + Boss Patogen | Tantangan mingguan dan boss invasian. |
| Streak harian & reward | Motivasi konsistensi input. |
| Export/import progresi (JSON) | Cadangan data pengguna. |
| Pengaturan suara, kesulitan, notifikasi | Aksesibilitas dasar. |
| Disclaimer kesehatan di layar awal & skor | Kepatuhan etis dan medis. |
| UI mobile-responsive (Android & iOS) | Tampilan optimal pada layar kecil. |

### Tidak termasuk di MVP (versi lanjutan)
- Sinkronisasi wearable (Apple Watch, Fitbit).
- AI foto makanan.
- Mode multiplayer / sosial.
- Sandbox mode.
- Langganan Wellness Insights.

---

## 11. Unique Selling Point (USP)

**Gut Quest: Microbiome Empire berbeda dari fitness tracker atau health app biasa karena:**

1. **Metaphor yang bermakna:** Pemain tidak hanya mencatat data, tetapi melindungi dan membangun "kerajaan mikroba" yang hidup. Data kehidupan nyata memiliki konsekuensi visual dan naratif dalam game.
2. **Serious Game dengan genre Simulation + Management + Light RPG:** Tidak hanya aplikasi pelacakan (tracker), tetapi game dengan cerita, karakter, progresi, dan loop yang menyenangkan.
3. **Gut-Brain Axis sebagai narasi inti:** Menghubungkan kesehatan pencernaan dengan mood, fokus, dan imunitas — topik yang sedang tren namun jarang dikemas dalam game.
4. **Edukasi tanpa terapi:** Memberikan informasi gizi dan kebiasaan sehat yang valid tanpa melanggar batas diagnosis medis.
5. **Real-Life Input sebagai gameplay fuel:** Tidak ada pengulangan sentuhan layar yang sia-sia; setiap input makanan, tidur, dan stres secara langsung membangun atau merusak dunia dalam game.

---

## Ringkasan Eksekutif (Untuk Investor)

Gut Quest: Microbiome Empire adalah serious game mobile yang mengubah kebiasaan harian (makan, tidur, stres, olahraga) menjadi gameplay membangun kerajaan mikroba di dalam usus. Dengan kombinasi simulation-management dan light RPG, game ini menawarkan keterlibatan sehat berbasis progresi transparan, pemulihan lembut tanpa shaming, dan tujuan deterministik (bebas dark pattern) sambil mempertahankan batas etis kesehatan yang kuat (tidak ada klaim medis, monetisasi kosmetik-first, data pengguna terlindungi). Target peluncuran MVP pada platform mobile dengan fitur inti input makanan, keseimbangan mikroba, Gut Health Score, dan progresi cerita 6 bab. USP-nya terletak pada metaphor kerajaan mikroba yang membuat data kesehatan terasa bermakna dan bermanfaat bagi perubahan kebiasaan jangka panjang.

---

*Dokumen ini adalah rancangan desain awal (Draft v1.0). Semua fitur, mekanisme, dan konten edukasi harus ditinjau kembali oleh tenaga ahli kesehatan dan tim produksi sebelum pengembangan berskala penuh.*
