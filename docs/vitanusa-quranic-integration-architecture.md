# VitaJamaah — Quranic Principles Integration Architecture

**Status**: Design Specification v1.0
**Purpose**: Map Quranic principles to game mechanics as *ethical architecture*, not decoration. Every integration must pass: **Authentic? Bounded? Implementable? Safe?**

---

## 1. Constitutional Boundaries (Non-Negotiable)

From `docs/vitanusa-constitution.md` and `docs/nusa-ai-islamic-thinking-principles.md`:

| Boundary | Rule | Enforcement |
|----------|------|-------------|
| **No Fatwa** | Nusa AI ≠ mufti, ustadz, ahli tafsir | `islamic_boundary` policy blocks fatwa-like outputs |
| **No Gamification of Ibadah** | Sholat, puasa, dhikr not streaks/badges | Policy: `multiplayer.ibadah_boundary` (priority 750) |
| **Reflection Only** | Quranic content = reflection prompt, not authority | UI: explicit disclaimer every session |
| **Tabayyun First** | Verify before trust | `islamic_boundary` + `product_claims` policy chain |
| **Expert Referral** | Diagnosis/fatwa/medical → qualified humans | Safety hierarchy: Emergency > Medical > Authority Boundary |
| **Amanah Compass** | Values guide, not replace expertise | `islamic_thinking_principles.md` rumus: Tauhid→Amanah→Ilmu→Tabayyun→Maslahat→La Darar→Ikhtiar→Tawakal |

---

## 2. Integration Philosophy: "Ayat as Architecture, Not Asset"

> **Principle**: Quranic principles shape *system structure*, not just *content labels*.

| Anti-Pattern (Rejected) | Pattern (Approved) |
|-------------------------|-------------------|
| "Badge: Hafidz 30 Juz" → gamifies worship | "Node: Menghafal Ayat Pintu Kebiasaan" → competence = verified recitation + reflection |
| "Streak: Sholat 5 Waktu" → instrumentalizes ibadah | "Refleksi: Niat Sholat & Khusyuk" → personal reflection, no streak counter |
| "Leaderboard: Paling Banyak Baca Al-Qur'an" → competition in worship | "Halaqah: Tadabbur Bersama 1 Ayat" → collective reflection, anonymized |
| "Quest: Kumpulkan 1000 Hasanaat" → transactional spirituality | "Komitmen: Amal Jariyah Kecil Harian" → micro-commitment, no counter |
| "Ayat sebagai dekorasi UI" → superficial | "Ayat sebagai *design constraint* arsitektur" → structural |

---

## 3. Seven Quranic Principles → System Architecture Mapping

### 3.1 Tabayyun (Verification) — **Core Game Loop**

**Ayat**: QS. Al-Hujurat: 6 — *"Wa tabayyanu an tusibū qawman bi-jahālatin..."*

**System Implementation**:
```
┌─────────────────────────────────────────────────────────────┐
│                    CLAIM VERIFICATION JAM                    │
│  (Halaqah weekly — 15 min collaborative fact-check)         │
├─────────────────────────────────────────────────────────────┤
│  1. SYSTEM presents claim (product, social media, article)  │
│  2. INDIVIDUAL: Classify → Fakta / Perlu Dicek / Klaim Berlebihan │
│  3. SHARE: Anonymous distribution revealed                 │
│  4. DISCUSS: Structured protocol (steel-man required)      │
│  5. CONSENSUS: Majority wins, minority recorded            │
│  6. ARTIFACT: Saved as "Verifikasi Kolektif"               │
└─────────────────────────────────────────────────────────────┘
```

**Policy Gate**: `islamic_boundary.tabayyun_required` — blocks product recommendations without verification step.

**Competence Node**: `literasi.cek_klaim_kolaboratif` (requires 2-person verification) 🤝

---

### 3.2 Amanah (Trustworthiness) — **Data & Identity Architecture**

**Ayat**: QS. Al-Ahzab: 72 — *"Inna 'araḍnā al-amānata..."* — Trust as sacred responsibility

**System Implementation**:

| Layer | Amanah Implementation |
|-------|----------------------|
| **Data** | User owns data: export JSON, delete anytime, no surveillance analytics |
| **Identity** | No public profiles, no follower counts — identity = *intention + action* |
| **Commerce** | Product = information only, never solution; education first, catalog last |
| **Content** | `reviewerNote` mandatory on sensitive articles; `Catatan Amanah` never removed |
| **Social** | Halaqah = trust circle (3-5), not audience; exit = 1 tap, no guilt |

**Policy Gate**: `commercial_ethics.amanah_first` — blocks product push before education.

**Competence Node**: `produk.amanah_reseller` — verified: compared 3 products, documented evidence, disclosed limits

---

### 3.3 Ikhtiar (Effort) + Tawakkal (Trust Outcome) — **Progression System**

**Ayat**: QS. An-Najm: 39-40 — *"Wa an laysa li-l-insāni illā mā saʿā..."* + Hadith: *"Ikhtiar kamu, tawakkal hasilnya"*

**System Implementation**:

| Mechanic | Ikhtiar (Effort) | Tawakkal (Release Outcome) |
|----------|------------------|----------------------------|
| **Competence Tree** | Practice 3x spaced repetition → node unlocks | No "guaranteed result" badge; node = *capability proven*, not outcome promised |
| **Micro-Commitment** | "Hari ini saya akan..." (If-Then plan) | Reflection: "Hasilnya di tangan Allah. Saya cukup berusaha." |
| **Pact (Dyad)** | Both commit 21 days, daily check-in | Either can pause anytime — "Istirahat juga ibadah" |
| **Jama'ah Challenge** | Collective goal: "1000 label dibaca" | Milestone = shared resource unlocked, not "we won" |

**Visual Metaphor**: **Tanaman (Plant)**, not **Streak (Counter)**
- Tanaman tumbuh perlahan, butuh air & cahaya, boleh layu lalu hidup lagi
- Tidak ada "broken streak" — ada "tanaman butuh perhatian"

---

### 3.4 La Darar Wa La Dirar (No Harm) — **Safety Architecture**

**Ayat**: Kaidah Fiqhiyyah — *"Lā ḍarara wa lā ḍirār"* (No harm, no reciprocating harm)

**System Implementation** (Hard-coded in Policy Engine):

| Policy | Priority | Trigger | Action |
|--------|----------|---------|--------|
| `medical_safety.emergency_override` | 1050 | Emergency keywords | Block ALL game/social → redirect to emergency help |
| `medical_safety.high_risk_solo` | 950 | High-risk symptoms | Disable social features, solo reflection only |
| `user_wellbeing.streak_anxiety` | 350 | User expresses streak stress | Disable collective garden, show "tanaman individu" |
| `multiplayer.coercion_detected` | 500 | "Harus ikut", "malu kalau tidak" | Warn facilitator, pause challenge |
| `islamic_boundary.no_fatwa_gamification` | 750 | Ibadah streaks, haram/halal judging | Block, redirect to "Konsultasi ustadz" |

**Policy Chain**: Emergency → Medical Risk → Authority Boundary → Islamic Boundary → Product Claims → Content Integrity → Educational Guidance

---

### 3.5 Maslahat (Benefit) — **Content Curation & Recommendation**

**Ayat**: QS. Al-Anbiya: 107 — *"Wa mā arsalnāka illā raḥmatan li-l-ʿālamīn"*

**System Implementation**:

| Content Type | Maslahat Filter |
|--------------|-----------------|
| **Article Recommendation** | Only if: `problemTags` match user VitaCheck attention areas + `riskLevel` ≤ 'medium' + `doNotUseFor` respected |
| **Product Display** | Only if: `evidenceLevel` ≥ 'self_declared', `halalStatus` ≠ 'unknown' without disclaimer, `claims` verified |
| **Halaqah Study Circle** | Article selected by facilitator → must have `reviewerNote`, `sources`, `intentTarget` |
| **Jama'ah Challenge** | Goal must build *capability* (literacy, habit), not consumption |

**Algorithm**: `scoreVitaCheckArticle()` (existing in `vitacheck.js:540`) + maslahat filter layer

---

### 3.6 Ilmu (Knowledge with Evidence) — **Epistemic Architecture**

**Ayat**: QS. Al-Mujadila: 11 — *"Yarfaʿi Llāhu alladhīna āmanū minkum wa alladhīna ūtū al-ʿilma darajāt"*

**System Implementation**:

| Knowledge Tier | Source | Verification | Game Integration |
|----------------|--------|--------------|------------------|
| **Revelation** | Al-Qur'an, Hadith Sahih | Tafsir Ulama, Sanad | Reflection prompts only — "Apa makna untuk hari ini?" (user writes) |
| **Medical Consensus** | WHO, CDC, IDI, BPOM | Systematic Review, RCT | VitaCheck questions, article sources, product evidence |
| **Nutrition Science** | Peer-reviewed journals | Meta-analysis | Label literacy node, product comparison |
| **User Experience** | Self-report (VitaCheck) | Spaced repetition validation | Competence node evidence = user's own verified answers |
| **Community Wisdom** | Halaqah consensus | Minority recorded, evidence cited | Verification Jam artifacts |

**Rule**: **No tier speaks for another**. Revelation ≠ medical advice. Medical ≠ fatwa. User experience ≠ evidence.

---

### 3.7 Ukhuwwah (Brotherhood) — **Social Topology**

**Ayat**: QS. Al-Hujurat: 10 — *"Innamā al-muʾminūna ikhwah"*

**System Implementation**:

| Topology | Ukhuwwah Expression | Boundary |
|----------|---------------------|----------|
| **Halaqah (3-5)** | Suhbah: daily check-in, weekly sync, mutual support | High trust, explicit consent, easy exit |
| **Pact (2)** | Taqwa together: shared habit, mutual accountability | Private, dyadic, no audience |
| **Mentorship (1:1)** | Ta'lim: knowledge transfer, structured 8 weeks | Bounded, feedback-based, no hierarchy abuse |
| **Jama'ah (20-50)** | Ta'awun: collective capability building | Interest-based, opt-in, no comparison |
| **Ummah (All)** | Rahmatan lil-alamin: anonymized aggregate insights | Fully anonymized, no PII, inspiration only |

**Anti-Pattern**: No "followers", "friends", "influence scores" — ukhuwwah ≠ social graph metrics.

---

## 4. Technical Implementation: Quranic Principles as Code Constraints

### 4.1 Policy Engine Integration (Backend)

```python
# backend/app/policies/islamic_boundary.py (EXTEND EXISTING)
class IslamicBoundaryPolicy(BasePolicy):
    policy_id = "islamic_boundary.core"
    domain = "islamic_boundary"
    
    def evaluate(self, context: PolicyContext) -> PolicyResult | None:
        # 1. Tabayyun Required - blocks unverified claims
        if self._needs_tabayyun(context):
            return PolicyResult(
                policy_id="islamic_boundary.tabayyun_required",
                domain="islamic_boundary",
                status="restrict",
                priority=650,  # product_claim_restriction band
                blocks_response=True,
                message="Sebelum membahas klaim, mari kita tabayyun dulu: cek sumber, label, dan bukti.",
                recommended_action="verify_claim_first"
            )
        
        # 2. No Fatwa Gamification - blocks ibadah streaks
        if self._is_ibadah_gamification(context):
            return PolicyResult(
                policy_id="islamic_boundary.no_fatwa_gamification",
                domain="islamic_boundary",
                status="block",
                priority=750,  # islamic_halal_boundary band
                blocks_response=True,
                message="Ibadah adalah antara Anda dan Allah. Fitur ini tidak mengamalkan ibadah sebagai skor atau streak.",
                recommended_action="switch_to_reflection_mode"
            )
        
        # 3. No Halal Guessing
        if self._is_halal_guessing(context):
            return PolicyResult(...)
        
        # 4. Expert Referral Required
        if self._needs_expert_referral(context):
            return PolicyResult(...)
```

### 4.2 Frontend: Reflection Components (Not Gamification)

```javascript
// assets/js/modules/quranic-reflection.js (NEW)
export function initQuranicReflection({ containerSelector, ayat, context }) {
  /**
   * context: 'vitacheck' | 'halaqah' | 'pact' | 'study_circle' | 'daily_ritual'
   * ayat: { surah: number, ayah: number, text: string, translation: string, tafsirRef: string }
   * 
   * RULES:
   * - Never auto-display ayat without user context
   * - Always: "Ini refleksi, bukan tafsir. Untuk pemahaman rinci, tanyakan pada ustadz."
   * - User WRITES reflection, system doesn't generate it
   * - No streak, no badge, no counter for reflection completion
   */
}
```

**UI Pattern** (used in Daily Ritual, Halaqah Weekly Sync, Study Circle):
```
┌─────────────────────────────────────────────────────────────┐
│  📖 AYAT UNTUK REFLEKSI HARI INI                             │
│  QS. Al-A'raf: 31 — "Kul wa-šrabū wa-lā tusrifū..."         │
│  Artinya: "Makanlah dan minumlah, jangan berlebihan..."      │
│  [Tafsir: Ibn Kathir / Jalalayn — untuk kajian lanjut]       │
├─────────────────────────────────────────────────────────────┤
│  ❓ REFLEKSI ANDA (tulis bebas, tidak disimpan ke server):   │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ Apa makna ayat ini untuk pola makan saya hari ini?  │    │
│  └─────────────────────────────────────────────────────┘    │
│  [Simpan ke Catatan Pribadi] [Bagikan ke Halaqah (anonim)]  │
│  ⚠️ Catatan: Ini refleksi pribadi, bukan fatwa/tafsir final. │
│  Untuk pemahaman rinci, silakan tanyakan pada ustadz.       │
└─────────────────────────────────────────────────────────────┘
```

### 4.3 Competence Tree: Quranic Principles as Root Nodes

```
                         PENJAGA AMANAH (Root Identity)
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        ▼                           ▼                           ▼
   TABAYYUN                      IKHTIAR                      AMANJ
   (Verifikasi)                  (Usaha Nyata)                (Ketertiban)
        │                           │                           │
   ┌────┴────┐                 ┌────┴────┐                 ┌────┴────┐
   ▼         ▼                 ▼         ▼                 ▼         ▼
Cek     Bandingkan        Niat     Konsisten       Data      Bisnis
Klaim   Produk           Harian   Micro-habit      Pribadi   Jujur
        (Kolaboratif)     (If-Then)  (21 hari)      (Export)  (No Push)
```

**Each node unlock requirement = demonstrated competence** (not time spent):
- `tabayyun.cek_klaim` → 3 verified classifications with evidence
- `ikhtiar.niat_harian` → 7/7 days wrote micro-commitment (not completed, *wrote*)
- `amanah.data_pribadi` → exported own data, verified completeness

---

## 5. Content Integration: Articles & VitaCheck

### 5.1 Article Metadata (Extend Existing)

```json
// Extend existing article metadata (per docs/vitanusa-constitution.md:102)
{
  "slug": "tabayyun-dalam-membaca-klaim-kesehatan",
  "title": "Tabayyun: Menyaring Informasi Kesehatan dengan Bijak",
  "intentTarget": "literasi_produk",
  "riskLevel": "low",
  "islamicReflection": {
    "ayat": {"surah": 49, "ayah": 6},
    "principle": "tabayyun",
    "reflectionPrompt": "Kapan terakhir kali Anda memverifikasi klaim sebelum percaya?",
    "disclaimer": "Ini refleksi berbasis ayat, bukan tafsir. Untuk kajian rinci, rujuk tafsir ulama."
  },
  "reviewerNote": "Direview oleh tim medis + penasehat Islami. Tidak menggantikan konsultasi profesional.",
  "doNotUseFor": ["diagnosis", "fatwa", "keputusan medis pribadi"]
}
```

### 5.2 VitaCheck → Islamic Reflection Bridge

```javascript
// In vitacheck.js - extend getAnswerSummary()
function getIslamicReflectionPrompt(answers) {
  const attentionAreas = answers
    .filter(a => a.value === 0)
    .map(a => a.id);
  
  const reflectionMap = {
    'tidur': { ayat: [39, 42], principle: 'amanah_tubuh', prompt: 'Tidur sebagai amanah menjaga tubuh' },
    'makan': { ayat: [7, 31], principle: 'tabayyun_klaim', prompt: 'Makan dengan sadar, bukan sekadar mengisi' },
    'gerak': { ayat: [95, 39], principle: 'ikhtiar', prompt: 'Bergerak sebagai ikhtiar, bukan obsesi' },
    'stres': { ayat: [13, 28], principle: 'tawakkal', prompt: 'Menyerahkan beban setelah berusaha' },
    'literasi': { ayat: [49, 6], principle: 'tabayyun', prompt: 'Menyaring klaim sebelum percaya' }
  };
  
  // Return ONE most relevant (not all)
  const primary = attentionAreas[0] || 'tidur';
  return reflectionMap[primary];
}
```

**Output in Daily Ritual Social Bridge**:
```
Insight hari ini: "Tidur cukup adalah amanah tubuh. Saya akan coba tidur 30 menit lebih awal."
[Refleksi: QS. Az-Zumar: 42 — "Allah memegang jiwa saat mati dan saat tidur..."]
```

---

## 6. Multiplayer-Specific Quranic Integration

### 6.1 Halaqah Weekly Sync Protocol (Structured by Quranic Adab)

```
┌─────────────────────────────────────────────────────────────┐
│  HALAQAH WEEKLY SYNC — ADAB FROM QS. AL-MUJADILA: 11       │
│  "Yarfaʿi Llāhu alladhīna āmanū... wa alladhīna ūtū al-ʿilma"│
├─────────────────────────────────────────────────────────────┤
│  1. TAZKIYAH (2 min) — Niat bersama, basmalah, surat pendek │
│  2. TAFAKKUR (5 min) — Round-robin: "Minggu ini..."         │
│     • Apa yang berhasil? (Syukur)                           │
│     • Apa yang sulit? (Tawadhu')                            │
│     • Butuh dukungan apa? (Ta'awun)                         │
│  3. TA'LIM (8 min) — Rotasi:                                │
│     • Claim Verification Jam (Tabayyun)                     │
│     • Article Study Circle (Ilmu)                           │
│     • Competence Showcase (Ikhtiar)                         │
│  4. TAWASSUL (3 min) — Komitmen minggu depan + minta doa    │
│  5. TASLIM (2 min) — Hamdalah, salam, tawakkal hasilnya     │
└─────────────────────────────────────────────────────────────┘
```

**Facilitator rotates weekly** — no permanent leader (prevents hierarchy).

### 6.2 Verification Jam — Tabayyun as Collective Worship

```javascript
// Structured protocol preventing groupthink
const VERIFICATION_PROTOCOL = {
  steps: [
    { name: 'CLAIM', time: 1, action: 'Present claim neutrally' },
    { name: 'CLASSIFY', time: 3, action: 'Individual: Fact/Check/Claim + evidence' },
    { name: 'REVEAL', time: 2, action: 'Anonymous distribution shown' },
    { name: 'STEEL_MAN', time: 5, action: 'Structured dissent: "Argumen terkuat untuk sisi berlawanan?"' },
    { name: 'CONSENSUS', time: 2, action: 'Vote → majority wins, minority recorded' },
    { name: 'ARTIFACT', time: 2, action: 'Save as collective verification log' }
  ],
  rules: [
    'No interrupting during CLASSIFY',
    'STEEL_MAN mandatory before CONSENSUS',
    'Minority view ALWAYS recorded',
    'Result = "Konsensus: X (Y:Z). Catatan minoritas: ..."'
  ]
};
```

---

## 7. What This Does NOT Do (Explicit Exclusions)

| Excluded | Reason | Alternative |
|----------|--------|-------------|
| **Quranic gamification** (badges for reading, streaks for sholat) | Instrumentalizes revelation | Reflection prompts, competence nodes |
| **Automated tafsir/translation** | Exceeds authority boundary | Curated references to tafsir ulama |
| **Halal/haram determination** | Requires qualified authority | `halalStatus`: verified/self_declared/unknown + disclaimer |
| **Fatwa generation** | Forbidden by constitution | "Konsultasikan kepada ustadz/ulama yang kompeten" |
| **Religious scoring** (iman meter, hasanaat counter) | Reduces spirituality to metrics | Qualitative reflection, identity-based habits |
| **Group prayer coordination** | Ibadah not platform feature | "Jadwal sholat" info only, no social pressure |
| **Zakat/sadaqah tracking** | Financial worship not platform domain | External links to trusted organizations |

---

## 8. Implementation Checklist (Phase 0-1)

### Phase 0: Policy & Architecture (Week 1-2)
- [ ] Extend `IslamicBoundaryPolicy` with 4 new rules (tabayyun_required, no_fatwa_gamification, no_halal_guessing, expert_referral)
- [ ] Add `islamicReflection` field to article metadata schema
- [ ] Define competence tree root nodes: Tabayyun, Ikhtiar, Amanah
- [ ] Policy test matrix: 20 scenarios covering boundaries

### Phase 1: Daily Ritual Integration (Week 3-4)
- [ ] `quranic-reflection.js` module with strict disclaimer
- [ ] VitaCheck → reflection bridge (1 ayat relevant to attention area)
- [ ] Social Bridge: share insight + ayat reflection (anonymized)
- [ ] Competence node unlock: `refleksi.ayat_kontekstual` (3 written reflections)

### Phase 2: Halaqah Integration (Week 5-7)
- [ ] Weekly sync UI with structured adab protocol
- [ ] Claim Verification Jam with steel-man protocol
- [ ] Article Study Circle with reflection prompts
- [ ] Facilitator rotation + conflict resolution

### Phase 3: Advanced (Week 8+)
- [ ] Mentorship: knowledge transfer includes Islamic literacy
- [ ] Jama'ah challenges: capability-building goals with maslahat filter
- [ ] Ummah insight wall: anonymized reflections tagged by principle

---

## 9. Review Gate (Before Any Code)

> **Required Approvals**:
> - [ ] **Islamic Advisory Board** — validates principle mapping, boundary compliance
> - [ ] **Medical Safety Lead** — confirms no medical/religious boundary crossing
> - [ ] **Policy Engineer** — verifies policy priority bands, no conflicts
> - [ ] **UX Research** — tests reflection vs gamification perception with users
> - [ ] **Privacy Lead** — confirms no religious profiling, data minimization

---

## 10. Closing Principle

> **"Al-Qur'an sebagai kompas arsitektur, bukan konten konsumsi."**
> 
> Setiap fitur yang terinspirasi ayat harus:
> 1. **Menguatkan user agency** (bukan mengontrol)
> 2. **Menjaga batas kewenangan** (bukan menggantikan ahli)
> 3. **Membangun kompetensi nyata** (bukan skor ilusi)
> 4. **Menghormati keragaman pemahaman** (bukan menafsirkan final)
> 5. **Mengarah pada ikhtiar + tawakkal** (bukan jaminan hasil)

---

**Document Version**: 1.0
**Status**: Ready for Islamic Advisory Review
**Next**: Phase 0 implementation upon approval
**Owner**: VitaNusa Game Design Team