# VitaNusa Game Design — Psychological Engagement Architecture (Multiplayer Edition)

**Status**: Design Document v2.0
**Purpose**: Comprehensive game system using behavioral psychology to drive sustained engagement, habit formation, and positive health behavior change — **multiplayer, socially connected**, ethically within VitaNusa's safety/amanah boundaries.

---

## 1. Design Philosophy: "Psychology as Guide, Not Control"

> **Core Principle**: Use behavioral science to *empower* user agency, not exploit cognitive biases. Every mechanic must pass the **Amanah Test**:
> - Does it respect user autonomy? (Self-Determination Theory)
> - Does it build genuine competence? (Mastery, not illusion)
> - Does it foster relatedness to community/values? (Not isolation)
> - Is it transparent about its purpose? (No dark patterns)
> - Does it align with health/Islamic values? (Safety boundaries)

**Rejected Mechanics**: Loot boxes, pay-to-win, artificial scarcity, fear-driven retention, social comparison leaderboards that shame, streaks that punish rest, variable-ratio gambling loops, **public rankings, competitive PvP, follower counts, viral loops**.

**Approved Mechanics**: Mastery progression, meaningful choice, implementation intentions, **cooperative accountability, collaborative learning, collective intelligence, mentor/apprentice bonds, shared purpose**, reflective journaling, spaced repetition, identity-based habits.

---

## 2. Psychological Framework Map (Multiplayer Extended)

| Psychological Theory | VitaNusa Multiplayer Application | Safety Guardrail |
|---------------------|----------------------------------|------------------|
| **Self-Determination Theory** (Autonomy, Competence, Relatedness) | Core: user chooses path, builds real skill, **connects deeply to small trusted circle** | No forced groups; competence = real knowledge; relatedness = opt-in, small, meaningful |
| **Social Identity Theory** | "Penjaga Amanah" identity **co-constructed in group** — "Kami yang menjaga amanah" | Identity = shared values proof, not exclusive club; no out-group derogation |
| **Collective Efficacy** (Bandura) | Group belief "Kita bisa membangun kebiasaan sehat bersama" → higher persistence | Measured via group reflection, not outcome comparison |
| **Cooperative Learning** (Johnson & Johnson) | Positive interdependence: **shared goal, individual accountability, promotive interaction** | No free-riding; each member contributes unique piece |
| **Social Support Theory** | 4 types: Emotional (doa/dukungan), Informational (tips/artikel), Instrumental (ingatkan), Appraisal (feedback jujur) | Support ≠ surveillance; opt-in per type |
| **Implementation Intentions (Group)** | "Jika [situasi], maka **kita** akan [tindakan]" — shared if-then plans | Group plan = sum of individual commitments, not conformity pressure |
| **Common Identity Model** | Superordinate identity "Penjaga Amanah" reduces in-group/out-group bias | Inclusive: anyone practicing amanah values belongs |
| **Distributed Cognition** | Group verifies claims together → **collective intelligence > individual** | No groupthink: structured dissent (steel-man) required |
| **Reciprocity (Ethical)** | "Saya bantu kamu cek klaim, kamu bantu saya baca label" — generalized reciprocity | No transactional ledger; trust-based, not point-based |
| **Narrative Identity** | Group co-authors "Cerita Kesehatan Kami" — shared meaning making | Story owned by group, exportable, not platform-locked |

---

## 3. Multiplayer Architecture: "VitaJamaah" (Nama Sementara)

### 3.1 Connection Topology: **Small World, High Trust**

```
┌─────────────────────────────────────────────────────────────────┐
│                    VITAJAMAAH ECOSYSTEM                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐        │
│   │  HALAQAH    │    │  HALAQAH    │    │  HALAQAH    │  ...   │
│   │  (3-5 org)  │    │  (3-5 org)  │    │  (3-5 org)  │        │
│   │  Core Unit  │    │  Core Unit  │    │  Core Unit  │        │
│   └──────┬──────┘    └──────┬──────┘    └──────┬──────┘        │
│          │                  │                  │                │
│          └──────────────────┼──────────────────┘                │
│                             ▼                                    │
│                  ┌─────────────────────┐                         │
│                  │   JAMA'AH LAYER     │                         │
│                  │   (Optional, 20-50) │                         │
│                  │   Shared Interest   │                         │
│                  │   (e.g., "Ibu Hamil",│                         │
│                  │    "Diabetes Care",  │                         │
│                  │    "Remaja Sehat")   │                         │
│                  └──────────┬──────────┘                         │
│                             │                                    │
│                             ▼                                    │
│                  ┌─────────────────────┐                         │
│                  │   UMMAH LAYER       │                         │
│                  │   (Public, Read-Only)│                        │
│                  │   Anonymized Insights│                        │
│                  │   "1.247 orang belajar│                        │
│                  │    baca label minggu ini"                  │
│                  └─────────────────────┘                         │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

**Design Rules**:
- **Halaqah** = Primary unit (3-5 orang, high trust, daily/weekly sync)
- **Jama'ah** = Optional interest-based cluster (20-50, weekly async)
- **Ummah** = Aggregate anonymized insights (inspiration, not comparison)
- **No friend lists, no followers, no public profiles** — connection by *shared intention*, not identity

### 3.2 Multiplayer Game Modes

| Mode | Size | Frequency | Core Mechanic | Output |
|------|------|-----------|---------------|--------|
| **Halaqah Check-In** | 3-5 | Daily 5 min | Sync VitaCheck → share 1 insight + 1 doa/dukungan | Collective awareness |
| **Claim Verification Jam** | 3-5 | Weekly 15 min | Collaborative fact-check 3 claims → consensus + evidence | Shared literacy artifact |
| **Article Study Circle** | 3-5 | Weekly 20 min | Read same article → discuss application → co-write commitment | Collective implementation |
| **Micro-Habit Pact** | 2-3 | Daily async | Pair commits to same micro-habit → mutual check-in (text/voice) | Accountability partner |
| **Mentor-Apprentice** | 1:1 | Weekly 30 min | Experienced guides newcomer through competence tree | Knowledge transfer |
| **Jama'ah Challenge** | 20-50 | Monthly | Collective goal: "1000 label dibaca" → unlock shared resource | Community capability |
| **Ummah Insight Wall** | All | Continuous | Anonymized "Hari ini 342 orang belajar cek KLIK" | Normative inspiration |

---

## 4. Core Loop — Multiplayer Enhanced

### 4.1 Daily Ritual (Solo → Social Bridge)

```
┌─────────────────────────────────────────────────────────────┐
│              DAILY VITAPATH RITUAL (Multiplayer)             │
├─────────────────────────────────────────────────────────────┤
│  SOLO (2 min)                                               │
│  1. VitaCheck (3Q adaptive) → Insight Card                  │
│  2. Micro-Commitment: "Hari ini saya akan..."               │
│  3. Reflection: "Apa yang saya pelajari?"                   │
│                       ↓                                      │
│  SOCIAL BRIDGE (1 min, optional)                            │
│  4. Share to Halaqah: "Insight hari ini: [1 kalimat]"       │
│     → Auto-anonymized to Jama'ah/Ummah                      │
│  5. See Halaqah insights (3-4 cards, no names)              │
│  6. React: 🤲 Doa | 💡 Manfaat | ❓ Tanya | 🤝 Saya juga      │
│                       ↓                                      │
│  CLOSURE                                                    │
│  7. Personal streak garden + Halaqah collective garden      │
└─────────────────────────────────────────────────────────────┘
```

**Key**: Social = **bridge, not destination**. Solo reflection first, then *choose* to share. No pressure.

### 4.2 Weekly Halaqah Sync (Synchronous, 15-20 min)

```
┌─────────────────────────────────────────────────────────────┐
│              HALAQAH WEEKLY SYNC (Structured)                │
├─────────────────────────────────────────────────────────────┤
│  1. BUKA (2 min)   → Salam, niat bersama, baca ayat pendek  │
│  2. REFLEKSI (5 min) → Putar giliran: "Minggu ini..."       │
│     - Apa yang berhasil? (1 kebiasaan)                      │
│     - Apa yang sulit? (1 hambatan)                          │
│     - Apa yang dibutuhkan dukungan?                         │
│  3. BELAJAR (8 min)  → Mode rotasi:                          │
│     - Claim Verification Jam (kolaboratif cek 3 klaim)      │
│     - Article Study Circle (diskusi 1 artikel)              │
│     - Competence Tree Showcase (satu orang demo node)       │
│  4. KOMITMEN (3 min) → Setiap orang: 1 micro-commitment     │
│     minggu depan + minta dukungan spesifik jika butuh       │
│  5. TUTUP (2 min)  → Doa bersama, salam                     │
└─────────────────────────────────────────────────────────────┘
```

**Facilitation**: Rotating facilitator (not permanent leader). Structured protocol prevents dominance.

---

## 5. Progression Systems — Multiplayer

### 5.1 Competence Tree — **Shared Branches**

```
                    PENJAGA AMANAH (Shared Root Identity)
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
   LITERASI KESEHATAN  LITERASI PRODUK   REFLEKSI ISLAMI
        │                  │                  │
   ┌────┴────┐        ┌────┴────┐        ┌────┴────┐
   ▼         ▼        ▼         ▼        ▼         ▼
Baca    Cek     Cek     Bandingkan  Niat      Konteks
Label   KLIK    Klaim   Produk      Sholat    Ayat/
Nutrisi           Berlebihan        Harian    Hadits
        │                  │                  │
   ┌────┴────────┐   ┌────┴────────┐   ┌────┴────────┐
   ▼             ▼   ▼             ▼   ▼             ▼
SOLO        HALAQAH    SOLO        HALAQAH    SOLO      HALAQAH
Mastery    *Co-verify* Mastery    *Co-compare* Mastery   *Co-reflect*
  (3x)      (2 orang)   (3x)       (2 orang)   (3x)       (2 orang)
```

**Multiplayer Unlock**: Certain nodes **require halaqah collaboration** (marked 🤝):
- `literasi.cek_klaim_kolaboratif` — 2 orang verifikasi klaim yang sama → konsensus
- `produk.bandingkan_kolaboratif` — 2 orang bandingkan 2 produk → laporan bersama
- `refleksi.konteks_ayat_kolaboratif` — 2 orang tulis refleksi ayat → sintesa bersama

**Evidence**: Each node stores **both individual + collaborative proofs**. Exportable as group portfolio.

### 5.2 Collective Gardens (Visual Metaphor)

| Garden Type | Growth Logic | Visual | Shared? |
|-------------|--------------|--------|---------|
| **Personal** | Solo ritual completion | 🌱 → 🌿 → 🌳 | Private |
| **Halaqah** | All 3-5 members complete daily ritual | 🌱Shared → Hutan kecil | Halaqah only |
| **Jama'ah** | % members active weekly | Taman komunitas | Jama'ah members |
| **Ummah** | Aggregate anonymized | "Hutan Amanah Nusantara" | Public read-only |

**Rule**: Missing day → personal garden pauses, **halaqah garden shows "menunggu air dari [anggota]"** — no blame, just visual interdependence.

### 5.3 Social Identity Badges (Earned Collectively)

| Badge | Criteria | Visibility | Psychology |
|-------|----------|------------|------------|
| **Penjaga Amanah** | 30 hari ritual + 5 node mastery | Personal + Halaqah | Identity internalization |
| **Tim Verifikasi** | Halaqah complete 10 Claim Verification Jams | Halaqah | Collective efficacy |
| **Mitra Sehat** | 21/30 hari micro-habit pact dengan partner | Pair only | Dyadic accountability |
| **Pembimbing** | Mentor 1 apprentice through 5 nodes | Mentor profile | Generativity |
| **Jama'ah Builder** | Initiate jama'ah + 10 members active 60 hari | Jama'ah | Community leadership |

**No**: Global leaderboards, rarity tiers, "exclusive" badges. All badges = **capability proof**, not status.

---

## 6. Multiplayer Mechanics Deep Dive

### 6.1 Claim Verification Jam (Collaborative Fact-Checking)

**Flow** (15 min, 3-5 orang, synchronous/async):

```
1. SYSTEM presents 3 claims (from articles, products, social media)
   Example: "Produk X mengandung 100% ekstrak alami, aman untuk ibu hamil"

2. INDIVIDUAL (3 min each): Classify + cite evidence
   - Fakta / Perlu Dicek / Klaim Berlebihan
   - Source: Label, BPOM, jurnal, dsb.

3. SHARE (2 min): Reveal all classifications anonymously
   - See distribution: "3 Fakta, 1 Perlu Dicek, 1 Klaim Berlebihan"

4. DISCUSS (5 min): Structured protocol
   - "Siapa yang bilang Perlu Dicek? Alasannya?"
   - "Ada bukti yang beda?"
   - Steel-man: "Argumen terkuat untuk sisi berlawanan?"

5. CONSENSUS (2 min): Vote → majority wins, minority recorded
   - Result: "Konsensus: Klaim Berlebihan (4:1)"
   - Minority note: "1 orang: butuh cek sertifikat BPOM terbaru"

6. ARTIFACT: Save as "Verifikasi Kolektif #[ID]" → shared library
```

**Output**: 
- Shared verification artifact (exportable)
- Competence node progress for all participants
- Anonymized insight to Jama'ah: "Halaqah kami memverifikasi klaim produk X → Klaim Berlebihan"

### 6.2 Micro-Habit Pact (Dyadic Accountability)

**Mechanic**: 2 orang commit to **same micro-habit** for 21 days.

```
Setup (async):
1. User A invites User B (via halaqah or contact)
2. Both select habit from library OR co-create:
   "Minum 2L air/hari" | "Tidur jam 22:00" | "Cek label sebelum beli"
3. Set check-in time (e.g., 21:00 daily)
4. Choose check-in mode: 
   - Text: "Sudah?" → "Sudah/Belum + 1 kata"
   - Voice note (max 30s)
   - Emoji only: ✅/❌ + 💧/😴/🏷️

Daily (30s):
- Both get nudge at check-in time
- Respond → see partner response instantly
- If one misses: "Partner kamu belum check-in. Kirim dukungan?" → 🤲/💪/☕

Weekly Review (5 min):
- Shared calendar view (green/red dots)
- "Apa yang membantu? Apa yang menghambat?"
- Adjust habit difficulty together (not alone)

Completion:
- 21/30 days both complete → "Mitra Sehat" badge (pair only)
- Export shared journey as PDF/JSON
```

**Safety**: 
- Either can pause/end anytime → no guilt messaging
- No streak penalty for partner's miss
- Data shared **only between the two**

### 6.3 Mentor-Apprentice (Knowledge Transfer)

**Structure**: 1 experienced (mastered ≥5 nodes) + 1 newcomer.

```
Onboarding:
1. System suggests matches based on:
   - Competence tree overlap (mentor has nodes apprentice wants)
   - Schedule compatibility
   - Interest alignment (jama'ah overlap)
2. Both accept → 8-week program auto-scheduled

Weekly Session (30 min, structured):
Week 1-2: Orientation + Competence Tree walkthrough
Week 3-4: Co-verify claims (mentor models, apprentice practices)
Week 5-6: Co-compare products + co-reflect ayat
Week 7: Apprentice teaches mentor one thing (reciprocity)
Week 8: Graduation → apprentice can now mentor

Artifacts:
- Shared verification/comparison/reflection logs
- Mentor writes "Surat Amanah" for apprentice (exportable)
- Apprentice writes "Refleksi Perjalanan" 
- Both get "Pembimbing"/"Pelajar Amanah" badge
```

**Guardrails**:
- Max 2 apprentices per mentor
- Mentor cannot be in same halaqah (avoid power dynamic)
- Either can end early → no penalty, feedback collected
- No commercial relationship allowed (policy enforced)

### 6.4 Jama'ah Challenge (Collective Goal)

**Monthly**: Interest-based clusters (20-50 orang) work toward shared capability goal.

```
Example: "Bulan Ini: 1.000 Label Nutrisi Dibaca Bersama"

Mechanics:
1. Jama'ah admin (rotating) proposes challenge
2. Members opt-in (not auto-enrolled)
3. Daily: Log label reads (scan/manual) → counts toward collective
4. Progress bar: Visual "Rakyat Membaca Label" (not individual names)
5. Milestones:
   - 250: Unlock "Panduan Cepat Label" PDF for all
   - 500: Unlock video "Mitos Label" for all
   - 750: Live Q&A dengan ahli gizi (recorded)
   - 1000: "Sertifikat Komunitas Literasi" + badge untuk semua opt-in

No: Individual rankings, "top contributors", penalties for non-participation
Yes: "Kami mencapai 1000 label!" — collective pride
```

---

## 7. Technical Architecture — Multiplayer

### 7.1 Extended Data Model (Firestore)

```typescript
// Halaqah (Core Unit, 3-5 members)
interface Halaqah {
  id: string;
  name: string;                      // User-chosen, e.g., "Halaqah As-Salam"
  members: HalaqahMember[];          // Max 5
  createdAt: Timestamp;
  createdBy: string;                 // Initiator
  settings: {
    checkInTime: string;             // Daily sync time
    weeklySyncDay: 0-6;              // 5 = Jumat
    weeklySyncTime: string;
    language: 'id' | 'en' | 'ar';
    islamicReflection: boolean;
  };
  collectiveGarden: GardenState;     // Shared visual
  verificationLog: VerificationArtifact[]; // Claim Verification Jams
  studyCircleLog: StudyCircleSession[];    // Article Study Circles
  status: 'active' | 'paused' | 'archived';
}

// Halaqah Member (Minimal profile)
interface HalaqahMember {
  userId: string;
  displayName: string;               // First name only, no photo required
  role: 'member' | 'facilitator';    // Rotates weekly
  joinedAt: Timestamp;
  lastActiveAt: Timestamp;
  preferences: {
    shareInsights: boolean;          // To halaqah
    shareAnonymized: boolean;        // To jama'ah/ummah
    checkInMode: 'text' | 'voice' | 'emoji';
    supportTypes: ('doa' | 'manfaat' | 'tanya' | 'saya_juga')[]; // What they want to receive
  };
}

// Jama'ah (Interest Cluster, 20-50)
interface Jamaah {
  id: string;
  name: string;                      // "Ibu Hamil Sehat", "Diabetes Care Indonesia"
  category: 'kondisi' | 'usia' | 'peran' | 'minat' | 'lokasi';
  halaqahIds: string[];              // Member halaqahs
  memberCount: number;
  challenge?: JamaahChallenge;       // Current monthly challenge
  insightWall: AnonymizedInsight[];  // Aggregated from halaqahs
  settings: {
    isPublic: boolean;               // Discoverable
    requireInvite: boolean;
    moderatorIds: string[];          // Rotating
  };
}

// Micro-Habit Pact (Dyad)
interface MicroHabitPact {
  id: string;
  userIds: [string, string];         // Exactly 2
  habit: HabitDefinition;
  startedAt: Timestamp;
  targetDays: number;                // Default 21
  checkIns: PactCheckIn[];           // Daily logs
  status: 'active' | 'paused' | 'completed' | 'ended';
  completedAt?: Timestamp;
}

// Mentor-Apprentice
interface Mentorship {
  id: string;
  mentorId: string;
  apprenticeId: string;
  startedAt: Timestamp;
  targetNodes: string[];             // Competence nodes to cover
  sessions: MentorshipSession[];
  status: 'active' | 'completed' | 'ended';
  artifacts: MentorshipArtifact[];
}

// Collective Garden State
interface GardenState {
  personal: Record<string, PlantState>;  // userId → plant
  collective: PlantState;                // Shared plant
  lastWateredAt: Record<string, Timestamp>; // userId → timestamp
}

// Anonymized Insight (Ummah Layer)
interface AnonymizedInsight {
  id: string;
  type: 'vitacheck' | 'commitment' | 'verification' | 'learning';
  content: string;                     // "Belajar cek KLIK sebelum beli suplemen"
  halaqahCount: number;                // How many halaqahs contributed
  timestamp: Timestamp;
  tags: string[];                      // ['label', 'suplemen', 'cekklaim']
}
```

### 7.2 Real-Time Sync (Firebase)

```typescript
// Presence & Sync
interface PresenceService {
  // Halaqah real-time presence (daily check-in window)
  subscribeHalaqahPresence(halaqahId: string, callback: (members: Presence[]) => void);
  
  // Pact check-in real-time (dyad)
  subscribePactCheckIn(pactId: string, callback: (checkIn: PactCheckIn) => void);
  
  // Jama'ah challenge progress (aggregate)
  subscribeJamaahProgress(jamaahId: string, callback: (progress: ChallengeProgress) => void);
  
  // Typing indicators for structured chat (claim jam, study circle)
  subscribeTyping(sessionId: string, callback: (userId: string, isTyping: boolean) => void);
}

// Offline-First: All mutations go to local IndexedDB first → sync when online
// Conflict Resolution: Last-write-wins for simple fields; Operational Transform for collaborative text
```

### 7.3 Multiplayer Policy Gates (Extended)

```python
# In policy_engine.py - multiplayer specific
def evaluate_multiplayer_action(user_id, action_type, context):
    # 1. Medical emergency supersedes ALL multiplayer
    if safety.is_emergency(context):
        return PolicyResult(block=True, redirect='emergency_help', 
                           notify_halaqah="Darurat kesehatan - game dihentikan")
    
    # 2. High medical risk → solo mode only, no social pressure
    if safety.risk_level(context) >= 'high':
        return PolicyResult(modify={
            'disable_social_bridge': True,
            'disable_halaqah_sync': True,
            'message': 'Fokus pada kesehatan Anda. Fitur sosial dijeda sementara.'
        })
    
    # 3. Islamic boundary: no gamification of ibadah in groups
    if action_type in ['ibadah_streak_group', 'sholat_leaderboard']:
        return PolicyResult(block=True, 
                           message='Ibadah adalah antara Anda dan Allah. Tidak digamifikasikan.')
    
    # 4. Commercial ethics: no product promotion in groups
    if action_type == 'product_share' and context.is_affiliate_link:
        return PolicyResult(block=True)
    
    # 5. Privacy: halaqah data never leaves halaqah without explicit consent
    if action_type == 'export_halaqah_data' and not context.all_members_consent:
        return PolicyResult(block=True)
    
    # 6. Coercion prevention: no mandatory participation
    if action_type == 'auto_enroll_challenge':
        return PolicyResult(block=True, modify={'require_explicit_opt_in': True})
    
    # 7. Comparison trap: hide individual metrics in group views
    if action_type == 'show_group_leaderboard':
        return PolicyResult(modify={'show_only_collective': True})
    
    return PolicyResult(allow=True)
```

### 7.4 Frontend Module Structure (Extended)

```
/src
  /game
    /core
      VitaPathEngine.ts
      CompetenceTree.ts
      RitualScheduler.ts
      MultiplayerOrchestrator.ts    # NEW: Coordinates all multiplayer modes
    /multiplayer
      /halaqah
        HalaqahManager.ts
        HalaqahSync.tsx             # Daily check-in UI
        WeeklySync.tsx              # Structured weekly session
        ClaimVerificationJam.tsx    # Collaborative fact-check
        StudyCircle.tsx             # Article discussion
        CollectiveGarden.tsx        # Shared visual
      /pact
        PactManager.ts
        PactSetup.tsx
        DailyCheckIn.tsx
        PactReview.tsx
      /mentorship
        MentorshipManager.ts
        MatchingAlgorithm.ts
        SessionGuide.tsx
        Graduation.tsx
      /jamaah
        JamaahManager.ts
        ChallengeEngine.ts
        InsightWall.tsx
        Discovery.tsx               # Find/join jama'ah
    /components
      DailyRitual.tsx
      CompetenceTreeView.tsx
      MicroCommitmentBuilder.tsx
      StreakGarden.tsx
      SocialBridge.tsx              # NEW: Solo→Social transition
      ReactionBar.tsx               # 🤲💡❓🤝 reactions
    /hooks
      useVitaPath.ts
      useCompetenceTree.ts
      useRitualReminders.ts
      useHalaqah.ts                 # NEW
      usePact.ts                    # NEW
      useMentorship.ts              # NEW
      useJamaah.ts                  # NEW
      usePresence.ts                # NEW: Real-time presence
    /utils
      spacedRepetition.ts
      adaptiveDifficulty.ts
      collaborativeConsensus.ts     # NEW: Claim jam consensus algo
      steelManProtocol.ts           # NEW: Structured dissent
      anonymization.ts              # NEW: Ummah layer privacy
```

---

## 8. Adaptive Multiplayer Difficulty

### 8.1 Halaqah Composition Algorithm

```python
def form_halaqah(candidates: List[User], max_size=5) -> Halaqah:
    """
    Match users for optimal psychological safety + learning diversity
    """
    # 1. Filter: Same language, similar time zone (±2 jam), 
    #    similar depth level preference
    compatible = [u for u in candidates if 
        u.preferences.language == candidates[0].preferences.language and
        abs(u.timezone - candidates[0].timezone) <= 2 and
        u.preferences.depth_level == candidates[0].preferences.depth_level]
    
    # 2. Diversify: Mix competence levels (not all beginners/experts)
    #    Target: 1-2 advanced, 2-3 intermediate, 1-2 beginner
    levels = group_by(compatible, lambda u: u.competence_level)
    selected = []
    for level, count in [('advanced', 2), ('intermediate', 2), ('beginner', 1)]:
        selected.extend(sample(levels.get(level, []), min(count, len(levels.get(level, [])))))
    
    # 3. Diversify: Mix health interests (not all diabetes, all pregnancy)
    interests = group_by(selected, lambda u: u.primary_health_interest)
    # Ensure max 2 from same interest category
    
    # 4. Safety: No existing conflicts (blocked users, past harassment reports)
    selected = [u for u in selected if not has_conflict(u, selected)]
    
    # 5. Opt-in: All must accept invitation
    return Halaqah(members=selected[:max_size])
```

### 8.2 Mentor Matching

```python
def match_mentor_apprentice(apprentice: User, mentors: List[User]) -> Optional[User]:
    """
    Match based on: competence gap, schedule, interest, psychological safety
    """
    scored = []
    for mentor in mentors:
        if mentor.id == apprentice.id: continue
        if mentor.competence_mastered < 5: continue  # Min qualification
        if mentor.current_apprentices >= 2: continue
        
        # Competence overlap: mentor has nodes apprentice wants
        gap = apprentice.target_nodes - mentor.mastered_nodes
        overlap_score = len(gap) / max(1, len(apprentice.target_nodes))
        
        # Schedule compatibility
        schedule_score = 1 - (abs(mentor.preferred_time - apprentice.preferred_time) / 12)
        
        # Interest alignment
        interest_score = jaccard(mentor.interests, apprentice.interests)
        
        # Safety: No same halaqah, no commercial relationship
        if mentor.halaqah_id == apprentice.halaqah_id: continue
        if has_commercial_link(mentor, apprentice): continue
        
        # Psychological safety: Mentor's apprentice feedback score
        safety_score = mentor.apprentice_feedback_avg or 0.5
        
        total = (overlap_score * 0.4 + schedule_score * 0.2 + 
                interest_score * 0.2 + safety_score * 0.2)
        scored.append((mentor, total))
    
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[0][0] if scored and scored[0][1] > 0.6 else None
```

---

## 9. Ethical Safeguards — Multiplayer Specific

### 9.1 Dark Pattern Audit (Multiplayer Extended)

| Pattern | Status | Multiplayer Implementation |
|---------|--------|----------------------------|
| **Social comparison leaderboards** | ❌ Banned | Only collective metrics; no individual ranks |
| **Public shaming for inactivity** | ❌ Banned | "Menunggu air dari [anggota]" — visual, not text |
| **Forced grouping / auto-enroll** | ❌ Banned | Explicit opt-in at every level (halaqah, jama'ah, pact) |
| **Influencer/celebrity mechanics** | ❌ Banned | No follow counts, no "top mentors" list |
| **Viral loops / invite spam** | ❌ Banned | Invite = personal link, max 3 pending, no rewards |
| **FOMO / artificial scarcity** | ❌ Banned | Challenges always available; no "limited spots" |
| **Data harvesting via social graph** | ❌ Banned | No friend graph export; halaqah data stays in halaqah |
| **Algorithmic feed manipulation** | ❌ Banned | Insight wall = chronological, anonymized, no ranking |

### 9.2 Safety-Specific Multiplayer Policies

| Policy ID | Trigger | Action | Rationale |
|-----------|---------|--------|-----------|
| `multiplayer.medical_emergency_override` | Any member reports emergency | Pause all group features for that member; notify facilitator only | Safety > social |
| `multiplayer.streak_anxiety_contagion` | 2+ members express streak stress | Auto-disable collective garden visual; switch to "tanaman individu" | Prevent anxiety spread |
| `multiplayer.comparison_language` | Chat contains "lebih baik dari", "kalah dari" | Auto-replace with "berbeda dengan", "belajar dari" | Language shapes mindset |
| `multiplayer.coercion_detected` | "Harus ikut", "wajib", "malu kalau tidak" | Warning to facilitator; pause challenge if persistent | Psychological safety |
| `multiplayer.commercial_spillover` | Product links shared in halaqah/jama'ah | Auto-remove link; educate "Ruang ini untuk belajar, bukan jual" | Commercial ethics |
| `multiplayer.islamic_boundary_cross` | Fatwa requests, haram/halal judging | Redirect to "Konsultasi ustadz"; disable group discussion on topic | Authority boundary |
| `multiplayer.privacy_breach` | Screenshot/share halaqah content outside | Warn; repeat → auto-leave halaqah option | Trust preservation |

### 9.3 Transparency & Consent Flow

```
ONBOARDING MULTIPLAYER (Progressive Disclosure):

Step 1: Solo First (Days 1-7)
  "VitaPath membantu refleksi pribadi. Fitur sosial opsional, buka nanti."

Step 2: Halaqah Invitation (Day 8+)
  "Beberapa orang belajar lebih baik bersama. Mau coba Halaqah 3-5 orang?"
  → Shows: What happens, what's shared, what's private, how to leave
  → Consent: [Ya, coba] [Nanti] [Tidak, terima kasih]

Step 3: Halaqah Onboarding (If yes)
  - Create/join halaqah
  - Set preferences: share insights? (Y/N), anonymized to jama'ah? (Y/N)
  - Practice: 1 mock check-in with bot → see exactly what others see

Step 4: Progressive Unlock
  - Week 2: Micro-Habit Pact (dyad)
  - Week 4: Jama'ah Discovery (optional)
  - Week 8: Mentorship (if eligible)

DATA CONTROL (Always Accessible):
  [Lihat data yang dibagikan] → [Ubah preferensi] → [Keluar halaqah] → [Hapus semua data sosial]
```

---

## 10. Implementation Roadmap — Multiplayer Phases

### Phase 0: Foundation (Week 1-2) — **Solo Core**
- [ ] Data model + Firestore indexes (solo + multiplayer collections)
- [ ] Policy domain `user_wellbeing` + `multiplayer_safety` registry
- [ ] Core engine: ritual scheduler, competence tree logic
- [ ] Unit tests: spaced repetition, adaptive difficulty, policy gates

### Phase 1: Daily Ritual MVP + Social Bridge (Week 3-4)
- [ ] DailyRitual component (3-min solo flow)
- [ ] VitaCheck integration (adaptive 3Q)
- [ ] **Social Bridge**: Share insight → see 3-4 anonymized halaqah insights → react
- [ ] Local persistence + sync
- [ ] **Policy gates**: session limit, late night, streak pressure

### Phase 2: Competence Tree + Collaborative Nodes (Week 5-6)
- [ ] Tree visualization + unlock logic (solo + collaborative nodes 🤝)
- [ ] Evidence portfolio (individual + collaborative proofs)
- [ ] Spaced repetition scheduler
- [ ] Export/import JSON

### Phase 3: Halaqah Core (Week 7-9)
- [ ] Halaqah create/join (invite link, max 5, opt-in)
- [ ] Daily async check-in (insight share + reactions)
- [ ] Weekly sync protocol (structured 20-min session UI)
- [ ] Claim Verification Jam (collaborative fact-check)
- [ ] Article Study Circle (guided discussion)
- [ ] Collective Garden visual
- [ ] Facilitator rotation + conflict resolution

### Phase 4: Dyad & Mentorship (Week 10-12)
- [ ] Micro-Habit Pact (2-person, 21-day, async check-in)
- [ ] Pact review + adjustment flow
- [ ] Mentor matching algorithm
- [ ] 8-week mentorship program (structured sessions)
- [ ] Graduation artifacts + badges

### Phase 5: Jama'ah & Ummah Layer (Week 13-15)
- [ ] Jama'ah create/discover (interest-based clusters)
- [ ] Monthly Challenge engine (collective goals)
- [ ] Anonymized Insight Wall (Ummah layer)
- [ ] Aggregate analytics (privacy-preserving)

### Phase 6: Polish & Safety Hardening (Week 16-18)
- [ ] Dark pattern audit (external review)
- [ ] Multiplayer policy stress test (simulate edge cases)
- [ ] Accessibility (WCAG 2.1 AA) — all multiplayer flows
- [ ] Offline-first PWA (sync queue for all modes)
- [ ] Analytics: engagement without surveillance (differential privacy)
- [ ] Rollout: 5% → 25% → 100% with monitoring

---

## 11. Success Metrics — Multiplayer

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Halaqah Formation Rate** | > 30% active users in halaqah by Day 30 | Halaqah created/joined |
| **Halaqah Retention** | > 60% halaqah active at 90 days | Weekly sync completion |
| **Collaborative Node Mastery** | > 2 🤝 nodes/user in 90 days | Co-verification/co-reflection completion |
| **Pact Completion** | > 50% pacts reach 21 days | Both partners complete |
| **Mentorship Graduation** | > 70% matches complete 8 weeks | Session attendance + artifacts |
| **Jama'ah Challenge Success** | > 40% jama'ah hit monthly target | Collective goal achievement |
| **Collective Efficacy Score** | > 4.2/5 | "Kita bisa mencapai tujuan bersama" survey |
| **Psychological Safety** | > 4.5/5 | "Aman berbagi di sini" survey |
| **Negative Churn** | < 3% cite "tekanan sosial/komparasi" | Exit survey |

**Anti-Metrics** (Must NOT Increase):
- Halaqah dissolution due to conflict
- "Streak anxiety" reports in groups
- Commercial spam in halaqah/jama'ah
- Fatwa requests in group chat
- Screenshot/sharing complaints

---

## 12. Risk Register — Multiplayer

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **Halaqah becomes therapy group** | Medium | High | Facilitator guide: "Ini bukan terapi. Ruang refleksi & belajar." Referral button to professional help. |
| **Dominant member silences others** | Medium | High | Structured protocol (round-robin), rotating facilitator, "steel-man" rule |
| **Comparison anxiety despite no leaderboards** | Medium | High | Collective garden only; no individual metrics anywhere; user can disable all social visuals |
| **Commercial infiltration (resellers joining)** | Medium | High | Auto-detect affiliate links; jama'ah moderation; "Ruang belajar, bukan jual" culture |
| **Religious debate / fatwa requests** | Medium | High | Policy gate blocks; redirect to "Konsultasi ustadz"; clear boundary in onboarding |
| **Privacy breach (screenshots shared)** | Low | High | Watermark insights with "Private - Halaqah [name]"; educate; auto-leave option |
| **Mentor power abuse** | Low | High | Max 2 apprentices; no same halaqah; feedback system; easy exit |
| **Algorithm matches poorly** | Medium | Medium | Human review for first 100 matches; feedback loop; manual override |
| **Offline sync conflicts** | Medium | Medium | Operational Transform for collaborative text; last-write-wins for simple; test extensively |
| **Scale: too many jama'ah, fragmented** | Low | Medium | Merge similar jama'ah; suggest existing before create; max 3 jama'ah per user |

---

## 13. Appendix: Psychological References (Multiplayer Extended)

1. **Ryan & Deci (2000)** — Self-Determination Theory
2. **Bandura (1997)** — Collective Efficacy
3. **Johnson & Johnson (2009)** — Cooperative Learning
4. **Cohen & Wills (1985)** — Social Support Buffering Hypothesis
5. **Gollwitzer (1999)** — Implementation Intentions (Group extension: Marien et al., 2018)
6. **Tajfel & Turner (1979)** — Social Identity Theory
7. **Brewer (1991)** — Common Identity Model (reducing intergroup bias)
8. **Hutchins (1995)** — Distributed Cognition
9. **Trivers (1971)** — Reciprocal Altruism (generalized reciprocity)
10. **McAdams (2001)** — Narrative Identity
11. **Islamic Psychology**: 
    - Al-Ghazali — *Ihya Ulum al-Din*: Suhbah (companionship), Nasiha (advice), Ukhuwwah (brotherhood)
    - Ibn Miskawayh — *Tahdhib al-Akhlaq*: Collective virtue formation
    - Contemporary: Rothman & Coyle (2018) — Islamic Integrated Psychotherapy

---

## 14. Approval Gate — Multiplayer

> **Before Implementation**: This design must be reviewed by:
> - [ ] Medical Safety Lead (policy gate validation, emergency override)
> - [ ] Islamic Advisory (ibadah boundaries, suhbah ethics, fatwa prevention)
> - [ ] UX Research (dark pattern audit, psychological safety testing)
> - [ ] Privacy/Security Lead (data minimization, anonymization, consent flow)
> - [ ] Engineering Lead (real-time sync, offline-first, scale architecture)
> - [ ] Community/Trust & Safety (moderation, coercion detection, exit paths)
> - [ ] Product Owner (scope + timeline + phased rollout)

**Document Version**: 2.0
**Next Review**: Post-Phase 3 Halaqah MVP validation
**Owner**: VitaNusa Game Design Team

---

## 15. Quick Reference: Multiplayer Modes Summary

| Mode | Participants | Sync | Duration | Core Value | Safety Key |
|------|--------------|------|----------|------------|------------|
| **Daily Check-In** | Halaqah (3-5) | Async | 1 min | Awareness + support | Anonymized, opt-in reactions |
| **Weekly Sync** | Halaqah (3-5) | Sync | 20 min | Reflection + learning | Structured protocol, rotating facilitator |
| **Claim Verification Jam** | Halaqah (3-5) | Sync/Async | 15 min | Collective literacy | Consensus + minority recorded |
| **Article Study Circle** | Halaqah (3-5) | Sync | 20 min | Shared application | Co-commitment, not conformity |
| **Micro-Habit Pact** | Dyad (2) | Async | 30s/day | Accountability | Private, either can pause |
| **Mentorship** | 1:1 | Sync | 30 min/week | Knowledge transfer | Structured, bounded, feedback |
| **Jama'ah Challenge** | 20-50 | Async | Monthly | Collective capability | Opt-in, no individual tracking |
| **Ummah Insight Wall** | All | Async | Continuous | Normative inspiration | Fully anonymized, aggregated |

---

**Principle Inging**: *Koneksi yang membangun, bukan yang memecah. Belajar bersama, bukan bersaing. Amanah bersama, bukan ego sendiri.*