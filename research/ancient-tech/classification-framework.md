# Ancient Technology Evidence Classification Framework

> Tujuan: mengklasifikasikan klaim teknologi kuno berdasarkan **kualitas bukti**, bukan berdasarkan narasi. Framework ini **tidak** membuktikan atau menyangkal konspirasi penindasan; ia hanya menilai bukti secara jujur.

## 1. Tier bukti (Evidence Tiers)

Urutan dari terkuat ke terlemah:

1. **physical** — artefak fisik yang dapat diperiksa (mis. mekanisme Antikythera, jam air, automaton yang selamat).
2. **textual** — naskah/sumber primer yang masih ada dan dapat diverifikasi (mis. manuskrip di British Library, Gallica, World Digital Library).
3. **secondary** — laporan sejarawan/peneliti yang merujuk sumber, tanpa artefak atau naskah asli yang dapat diperiksa.
4. **claim_only** — hanya klaim lisan/sekunder berulang, tanpa bukti fisik/teks yang dapat diverifikasi.

**Aturan tier:** tier = bukti tertinggi yang tersedia. `claim_only` wajib `confidence: low`.

## 2. Kategori fungsi

`automation | astronomy | medical | military | other`

## 3. Kategori peradaban (contoh)

`greek | abbasid | roman | chinese | indian | mesopotamian | other`

## 4. Field skema (ringkas)

- `id` (unik), `name`, `civilization`, `function`
- `claim` (deskripsi klaim)
- `evidence`: `{ physical: [ref], textual: [ref], secondary: [ref] }`
- `evidenceTier` (turunan dari evidence; divalidasi)
- `confidence` (`high|medium|low`)
- `factVsSpeculation` (`fact|hypothesis|unverified_narrative`)
- `notes`

## 5. Alur kerja

1. Kumpulkan dari sumber primer yang dapat diakses (British Library digital manuscripts, Gallica, World Digital Library).
2. Cross-reference tiap klaim mesin dengan bukti arkeologi.
3. Isi entri JSON sesuai `schema.json`.
4. Jalankan `python scripts/validate_ancient_tech.py research/ancient-tech/entries.json`.
5. Entri `claim_only` atau `unverified_narrative` ditandai jelas — tidak dicampur dengan fakta.

## 6. Pemisahan fakta vs narasi (wajib)

- **Fakta:** artefak/naskah yang ada dan dapat diperiksa.
- **Hipotesis:** interpretasi yang masuk akal tetapi belum terbukti.
- **Narasi tak terverifikasi:** klaim niat/penindasan (mis. "sengaja disembunyikan", "pola berulang kebakaran") — tidak dapat diverifikasi; beri label `unverified_narrative`, jangan diperlakukan sebagai fakta.

## 7. Rujukan

- Antikythera mechanism (National Archaeological Museum, Athens).
- Ibn al-Nadim, *Fihrist* (katalog; keberadaan tercatat, isi banyak yang hilang — status bukti berbeda per entri).
- British Library, Gallica (BnF), World Digital Library.