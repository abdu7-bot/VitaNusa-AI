# VitaJamaah — Foundation Audit & Phase 0 Implementation Plan

**Status**: Implementation-Ready Specification v1.0
**Purpose**: Map every multiplayer game design decision to existing VitaNusa codebase, policy engine, Firestore rules, and frontend patterns. No theoretical architecture — only what can be built on current foundations.

---

## 1. Foundation Mapping: Design → Existing Codebase

### 1.1 Policy Engine Integration Points (VERIFIED EXISTING)

| Design Requirement | Existing Code | Location | Integration Method |
|--------------------|---------------|----------|-------------------|
| **Policy domains** | `POLICY_DOMAINS` frozenset | `backend/app/policies/base.py:16-28` | Add `multiplayer_safety` to frozenset |
| **Policy registry** | `POLICY_REGISTRY` tuple | `backend/app/policies/registry.py:13-20` | Register new `MultiplayerSafetyPolicy` |
| **Policy evaluation** | `PolicyEngine.evaluate()` | `backend/app/policy_engine.py:39-106` | Call from game API endpoints |
| **Context passing** | `PolicyContext` dataclass | `backend/app/policies/base.py:50-57` | Extend metadata for multiplayer context |
| **Result serialization** | `serialize_policy_decision()` | `backend/app/policy_engine.py:145-169` | Return to frontend for UI gating |

**Current domains (9)**: `medical_safety`, `authority_boundary`, `islamic_boundary`, `halal_thayyib`, `product_claims`, `content_integrity`, `privacy`, `user_wellbeing`, `commercial_ethics`

**Required addition**: `multiplayer_safety` (domain 10)

### 1.2 Safety Pipeline Integration (VERIFIED EXISTING)

| Design Requirement | Existing Code | Location |
|--------------------|---------------|----------|
| Emergency detection | `contains_emergency_signal()` | `backend/app/safety_v3.py` (via `safety.py` facade) |
| Risk classification | `classify_risk()` | `backend/app/safety_v3.py` |
| Keywords | `EMERGENCY_KEYWORDS`, `HIGH_RISK_KEYWORDS` | `backend/app/safety_v3.py` |

**Integration**: Multiplayer policy gates call `safety.is_emergency(context)` and `safety.risk_level(context)` before any social feature activation.

### 1.3 Firestore Collections & Rules (VERIFIED EXISTING)

| Collection | Current Rules | Location | Multiplayer Extension Needed |
|------------|---------------|----------|------------------------------|
| `users/{uid}/vitaCheckHistory/{resultId}` | Strict validation, own user only | `firestore.rules:140-146` | New subcollections for halaqah, pacts, mentorship |
| `articles/{articleId}` | Published + admin | `firestore.rules:148-151` | Read-only for study circles |
| `products/{productId}` | Published + admin | `firestore.rules:168-171` | Read-only for claim verification |
| `admins/{uid}` | Owner/admin only | `firestore.rules:128-138` | No change |

**New collections needed** (with rules):
- `halaqahs/{halaqahId}` — core unit, 3-5 members
- `halaqahs/{halaqahId}/members/{uid}` — member metadata
- `halaqahs/{halaqahId}/checkIns/{date}` — daily async check-ins
- `halaqahs/{halaqahId}/verificationJams/{jamId}` — claim verification artifacts
- `halaqahs/{halaqahId}/studyCircles/{circleId}` — article discussions
- `pacts/{pactId}` — dyad micro-habit pacts
- `pacts/{pactId}/checkIns/{date}` — daily pact check-ins
- `mentorships/{mentorshipId}` — mentor-apprentice pairs
- `jamaahs/{jamaahId}` — interest clusters (20-50)
- `jamaahs/{jamaahId}/challenges/{challengeId}` — monthly challenges
- `insights/{insightId}` — anonymized ummah layer (public read)

### 1.4 Frontend Module Patterns (VERIFIED EXISTING)

| Pattern | Example | Location | Multiplayer Adoption |
|---------|---------|----------|---------------------|
| **Module init** | `initVitaCheck({ formSelector })` | `assets/js/modules/vitacheck.js:720` | `initHalaqah({ containerSelector })` |
| **State management** | Closure + event listeners | `assets/js/modules/vitacheck.js:720-925` | Same pattern per multiplayer module |
| **Firebase auth** | `subscribeUserAuth`, `getCurrentPublicUser` | `assets/js/modules/user-auth.js` | Reuse for multiplayer identity |
| **Local storage** | `saveLocalVitaCheckResult` | `assets/js/modules/vitacheck-history.js` | Extend for offline-first multiplayer |
| **Firestore sync** | `saveVitaCheckHistory` | `assets/js/modules/vitacheck-history.js` | New sync functions per collection |
| **UI shell** | `initNusaUiShell()` | `assets/js/modules/nusa-ui-shell.js` | Multiplayer components integrate |
| **PWA/SW** | `registerVitaNusaServiceWorker` | `assets/js/modules/pwa-install.js` | Offline queue for multiplayer mutations |

### 1.5 VitaCheck Data Structures (VERIFIED EXISTING)

```typescript
// EXISTING - from vitacheck.js:18-126, 623-644
QUESTIONS: Array<{
  id: string;           // 'tidur', 'air', 'makan', 'gerak', 'pencernaan', 'energi', 'stres', 'literasi'
  label: string;
  question: string;
  options: Array<{ label: string; value: 0|1|2 }>;
  focus: string;
  attention: string;
  redFlag?: boolean;
  healthyHabit?: boolean;
  productLiteracy?: boolean;
}>

MAX_SCORE = QUESTIONS.length * 2  // 16

// Payload saved to Firestore (validated by firestore.rules:82-117)
VitaCheckPayload = {
  resultId: string;           // createVitaCheckResultId()
  version: 2;
  score: number;              // 0-100
  resultBand: 'strong'|'medium'|'low';
  focusIds: string[];         // max 4, from valid categories
  attentionIds: string[];     // max 4, from valid categories
  recommendationSlugs: string[]; // max 3, slug format
  source: 'vitacheck-v2';
  summary: AnswerSummary;
  articles: Article[];
  createdAt: ISOString;
}
```

**Multiplayer Extension**: VitaCheck answers → feed into Daily Ritual → Social Bridge shares **only** `insightCard` (1 sentence), never raw answers.

---

## 2. Gap Analysis: What Must Be Built

### 2.1 Backend Policy (CRITICAL - Phase 0)

| File | Action | Lines |
|------|--------|-------|
| `backend/app/policies/base.py` | Add `multiplayer_safety` to `POLICY_DOMAINS` frozenset | 16-28 |
| `backend/app/policies/multiplayer_safety.py` | **NEW** - Implement policy class | New file |
| `backend/app/policies/registry.py` | Import + register `MultiplayerSafetyPolicy` | 5-20 |
| `backend/app/policy_engine.py` | No change needed (generic) | — |

**Policy rules to implement** (from design v2.0 Section 9.2):
1. `multiplayer.medical_emergency_override` — priority 1050 (critical_emergency band)
2. `multiplayer.high_risk_solo_mode` — priority 950 (serious_medical_risk band)
3. `multiplayer.ibadah_boundary` — priority 750 (islamic_halal_boundary band)
4. `multiplayer.commercial_spillover` — priority 650 (product_claim_restriction band)
5. `multiplayer.privacy_breach` — priority 550 (content_integrity band)
6. `multiplayer.coercion_detected` — priority 500 (content_integrity band)
7. `multiplayer.comparison_language` — priority 400 (educational_guidance band)
8. `multiplayer.streak_anxiety_contagion` — priority 350 (educational_guidance band)

### 2.2 Firestore Rules (CRITICAL - Phase 0)

| Collection | Rules Function | Validation |
|------------|----------------|------------|
| `halaqahs/{halaqahId}` | `isHalaqahMember()`, `isHalaqahFacilitator()` | Owner = creator, max 5 members, member UIDs validated |
| `halaqahs/{halaqahId}/members/{uid}` | `isOwnHalaqahMember()` | User can read own member doc, write own preferences |
| `halaqahs/{halaqahId}/checkIns/{date}` | `isHalaqahMember()` | Create own, read all halaqah members' |
| `halaqahs/{halaqahId}/verificationJams/{jamId}` | `isHalaqahMember()` | Create (facilitator), read all |
| `halaqahs/{halaqahId}/studyCircles/{circleId}` | `isHalaqahMember()` | Create (facilitator), read all |
| `pacts/{pactId}` | `isPactParticipant()` | 2 participants only, both can read/write |
| `pacts/{pactId}/checkIns/{date}` | `isPactParticipant()` | Create own, read partner's |
| `mentorships/{mentorshipId}` | `isMentorOrApprentice()` | Mentor/apprentice only, max 2 apprentices per mentor |
| `jamaahs/{jamaahId}` | `isJamaahMember()` | Public read for discovery, member write for challenges |
| `jamaahs/{jamaahId}/challenges/{challengeId}` | `isJamaahMember()` | Opt-in only, aggregate progress only |
| `insights/{insightId}` | `true` (public read) | Fully anonymized, aggregated, no PII |

### 2.3 Frontend Modules (Phase 1-3)

| Module | Pattern | Dependencies |
|--------|---------|--------------|
| `assets/js/modules/halaqah.js` | `initHalaqah({ containerSelector })` | `user-auth.js`, `vitacheck.js` (for insight cards) |
| `assets/js/modules/pact.js` | `initPact({ containerSelector })` | `user-auth.js` |
| `assets/js/modules/mentorship.js` | `initMentorship({ containerSelector })` | `user-auth.js` |
| `assets/js/modules/jamaah.js` | `initJamaah({ containerSelector })` | `user-auth.js` |
| `assets/js/modules/vitapath.js` | **NEW** - Core orchestrator (daily ritual + social bridge) | All above |
| `assets/js/modules/multiplayer-sync.js` | **NEW** - Offline-first Firestore sync queue | `pwa-install.js` |

### 2.4 Data Models (TypeScript → JSDoc for JS)

```typescript
// NEW - Halaqah Core
interface Halaqah {
  id: string;
  name: string;                      // User-chosen, max 50 chars
  creatorId: string;
  memberIds: string[];               // Max 5
  createdAt: Timestamp;
  settings: {
    checkInTime: string;             // HH:mm, user-chosen
    weeklySyncDay: 0-6;              // 5 = Jumat
    weeklySyncTime: string;          // HH:mm
    language: 'id' | 'en' | 'ar';
    islamicReflection: boolean;
  };
  collectiveGarden: GardenState;
  status: 'active' | 'paused' | 'archived';
}

interface HalaqahMember {
  userId: string;
  displayName: string;               // First name only
  role: 'member' | 'facilitator';    // Rotates weekly
  joinedAt: Timestamp;
  lastActiveAt: Timestamp;
  preferences: {
    shareInsights: boolean;          // To halaqah
    shareAnonymized: boolean;        // To jama'ah/ummah
    checkInMode: 'text' | 'voice' | 'emoji';
    supportTypes: ('doa' | 'manfaat' | 'tanya' | 'saya_juga')[];
  };
}

// NEW - Daily Check-In (Async)
interface HalaqahCheckIn {
  id: string;                        // date-based: YYYY-MM-DD
  halaqahId: string;
  userId: string;
  insight: string;                   // 1 sentence, max 280 chars
  insightType: 'vitacheck' | 'commitment' | 'learning' | 'reflection';
  reactions: Record<string, Reaction>; // userId -> Reaction
  createdAt: Timestamp;
}

type Reaction = 'doa' | 'manfaat' | 'tanya' | 'saya_juga';

// NEW - Micro-Habit Pact (Dyad)
interface Pact {
  id: string;
  userIds: [string, string];         // Exactly 2
  habit: HabitDefinition;
  startedAt: Timestamp;
  targetDays: number;                // Default 21
  status: 'active' | 'paused' | 'completed' | 'ended';
}

interface HabitDefinition {
  id: string;                        // From library or custom
  name: string;
  description: string;
  checkInTime: string;               // HH:mm
  checkInMode: 'text' | 'voice' | 'emoji';
  difficulty: 'mudah' | 'sedang' | 'tantangan';
}

// NEW - Claim Verification Jam Artifact
interface VerificationArtifact {
  id: string;
  halaqahId: string;
  claim: string;                     // The claim being verified
  classifications: Record<string, Classification>; // userId -> Classification
  consensus: 'fact' | 'check' | 'claim' | 'no_consensus';
  minorityNotes: string[];
  evidenceLinks: string[];           // URLs to sources
  createdAt: Timestamp;
  participants: string[];            // User IDs
}

type Classification = 'fact' | 'check' | 'claim';
```

---

## 3. Phase 0 Implementation Tasks (Concrete, Ordered)

### Task 0.1: Policy Domain Extension
**File**: `backend/app/policies/base.py`
**Change**: Add `'multiplayer_safety'` to `POLICY_DOMAINS` frozenset (line 26)
**Test**: `python -c "from app.policies.base import POLICY_DOMAINS; assert 'multiplayer_safety' in POLICY_DOMAINS"`

### Task 0.2: Multiplayer Safety Policy Implementation
**File**: `backend/app/policies/multiplayer_safety.py` (NEW)
**Content**: Class `MultiplayerSafetyPolicy` extending `BasePolicy`
- `policy_id = "multiplayer_safety.core"`
- `domain = "multiplayer_safety"`
- `evaluate(context: PolicyContext) -> PolicyResult | None`
- Implements 8 rules from Section 2.1 with correct priority bands
- Uses `safety_v3.classify_risk()` and `contains_emergency_signal()`

**Test**: Unit tests for each rule with mocked contexts

### Task 0.3: Policy Registry Registration
**File**: `backend/app/policies/registry.py`
**Changes**:
- Line 10: `from .multiplayer_safety import MultiplayerSafetyPolicy`
- Line 19: Add `MultiplayerSafetyPolicy()` to `POLICY_REGISTRY` tuple
**Test**: `python -c "from app.policies.registry import POLICY_REGISTRY; assert any(p.policy_id == 'multiplayer_safety.core' for p in POLICY_REGISTRY)"`

### Task 0.4: Firestore Rules for Multiplayer Collections
**File**: `firestore.rules`
**Additions** (after line 146, before catch-all):
```javascript
// Halaqah core
match /halaqahs/{halaqahId} {
  allow get: if isHalaqahMember(halaqahId);
  allow list: if false;
  allow create: if signedIn() && request.resource.data.memberIds.hasOnly([request.auth.uid]) && request.resource.data.memberIds.size() <= 5;
  allow update: if isHalaqahFacilitator(halaqahId);
  allow delete: if isHalaqahFacilitator(halaqahId);
}

match /halaqahs/{halaqahId}/members/{uid} {
  allow get: if isHalaqahMember(halaqahId) || uid == request.auth.uid;
  allow create: if isHalaqahMember(halaqahId) && uid == request.auth.uid;
  allow update: if uid == request.auth.uid;
}

match /halaqahs/{halaqahId}/checkIns/{date} {
  allow get, list: if isHalaqahMember(halaqahId);
  allow create: if isHalaqahMember(halaqahId) && request.resource.data.userId == request.auth.uid;
}

// Pact (dyad)
match /pacts/{pactId} {
  allow get: if isPactParticipant(pactId);
  allow create: if signedIn() && request.resource.data.userIds.hasAll([request.auth.uid]) && request.resource.data.userIds.size() == 2;
  allow update: if isPactParticipant(pactId);
}

match /pacts/{pactId}/checkIns/{date} {
  allow get: if isPactParticipant(pactId);
  allow create: if isPactParticipant(pactId) && request.resource.data.userId == request.auth.uid;
}

// ... (mentorships, jamaahs, insights - similar patterns)
```

**Helper functions** (add before match blocks):
```javascript
function isHalaqahMember(halaqahId) {
  return signedIn() && exists(/databases/$(database)/documents/halaqahs/$(halaqahId)/members/$(request.auth.uid));
}

function isHalaqahFacilitator(halaqahId) {
  return isHalaqahMember(halaqahId) && get(/databases/$(database)/documents/halaqahs/$(halaqahId)/members/$(request.auth.uid)).data.role == 'facilitator';
}

function isPactParticipant(pactId) {
  return signedIn() && exists(/databases/$(database)/documents/pacts/$(pactId)) && get(/databases/$(database)/documents/pacts/$(pactId)).data.userIds.hasAll([request.auth.uid]);
}
```

**Test**: `firebase emulators:exec --project vitanusa-ai "npm run test:firestore-rules"`

### Task 0.5: VitaCheck → Social Bridge Data Contract
**File**: `assets/js/modules/vitacheck.js` (extend)
**Add**: Export function `getInsightCardForSharing(payload)` that returns:
```javascript
{
  insight: string,           // 1 sentence from RESULT_COPY + focus
  insightType: 'vitacheck',
  scoreBand: 'strong'|'medium'|'low',
  timestamp: ISOString
}
```
**Rule**: Never exposes raw answers, scores, or red flags. Only educational insight.

**Test**: Verify output with sample payloads

### Task 0.6: Multiplayer Sync Queue (Offline-First)
**File**: `assets/js/modules/multiplayer-sync.js` (NEW)
**Pattern**: Extend `registerVitaNusaServiceWorker` from `pwa-install.js`
**API**:
```javascript
export const multiplayerSync = {
  queueMutation(collection, docId, data, operation),  // 'create'|'update'|'delete'
  flushQueue(),                                        // Called on online
  subscribeCollection(path, callback),                 // Real-time with offline fallback
  getCachedData(path)                                  // Local IndexedDB read
}
```
**Storage**: IndexedDB object store `mutations` + `cache`
**Test**: Offline → create halaqah → online → verify Firestore write

### Task 0.7: Frontend Module Scaffold
**Files** (NEW, following `vitacheck.js` pattern):
- `assets/js/modules/halaqah.js` — `initHalaqah({ containerSelector })`
- `assets/js/modules/pact.js` — `initPact({ containerSelector })`
- `assets/js/modules/vitapath.js` — `initVitaPath({ containerSelector })` (orchestrator)

**Each module exports**:
```javascript
export function initHalaqah({ containerSelector }) {
  // 1. Query container
  // 2. Build shell HTML (like buildVitaCheckShell)
  // 3. Bind events
  // 4. Subscribe to auth + Firestore
  // 5. Return { destroy() } for cleanup
}
```

**Integration**: Add to `assets/js/main.js` modules array

---

## 4. Integration Touchpoints (Verified)

| Touchpoint | Existing Code | Multiplayer Hook |
|------------|---------------|------------------|
| **Daily Ritual Trigger** | `initVitaCheck` in `main.js` | `initVitaPath` wraps `initVitaCheck` + adds Social Bridge |
| **Auth State** | `subscribeUserAuth` in `user-auth.js` | Multiplayer modules subscribe to same event |
| **Firestore Config** | `admin/firebase-config.js` imported in `vitacheck.js:500` | Same import for all multiplayer modules |
| **PWA/SW** | `registerVitaNusaServiceWorker` in `main.js:25` | `multiplayer-sync.js` registers sync handler in SW |
| **UI Shell** | `initNusaUiShell` in `nusa-ui-shell.js` | Multiplayer components use existing CSS variables + card patterns |
| **Policy Evaluation** | `POLICY_ENGINE.evaluate_question()` in `policy_engine.py:108` | Backend API calls before enabling social features |

---

## 5. Acceptance Criteria for Phase 0 Complete

| Criterion | Verification |
|-----------|--------------|
| **Policy domain registered** | `multiplayer_safety` in `POLICY_DOMAINS` and `POLICY_REGISTRY` |
| **8 safety rules implemented** | Unit tests pass for each rule with mocked contexts |
| **Firestore rules deploy** | `firebase deploy --only firestore:rules` succeeds; emulator tests pass |
| **Offline sync queue works** | Create halaqah offline → online → appears in Firestore |
| **VitaCheck insight sharing** | `getInsightCardForSharing()` returns valid insight, no PII |
| **Module scaffold loads** | `initHalaqah`, `initPact`, `initVitaPath` import without error |
| **No regression** | Existing `vitacheck`, `vitagame`, `articles` all functional |

---

## 6. Risk Register (Foundation-Level)

| Risk | Mitigation |
|------|------------|
| **Policy priority conflicts** | Use explicit bands: emergency=1050, high_risk=950, islamic=750, commercial=650, privacy=550, coercion=500, comparison=400, anxiety=350 |
| **Firestore rule complexity** | Test each rule in emulator with 10+ scenarios per collection |
| **Offline sync conflicts** | Last-write-wins for simple fields; server timestamp authority; user-facing conflict banner |
| **Auth dependency** | All multiplayer features degrade gracefully to solo if auth fails |
| **Performance: real-time listeners** | Limit to active halaqah (max 1), pact (max 1), jamaah (max 3); unsubscribe on view change |
| **Cultural/Islamic boundary** | Policy gate `multiplayer.ibadah_boundary` blocks any gamification of ibadah; reviewed by Islamic Advisory |

---

## 7. Next Steps (Post-Phase 0)

| Phase | Focus | Key Deliverable |
|-------|-------|-----------------|
| **1** | Daily Ritual + Social Bridge | `initVitaPath` working end-to-end: VitaCheck → Insight Card → Share to Halaqah → Reactions |
| **2** | Halaqah Core | Create/join halaqah, daily check-in, weekly sync UI, Claim Verification Jam |
| **3** | Pact + Mentorship | Dyad habit pact, 8-week mentorship program |
| **4** | Jama'ah + Ummah | Interest clusters, monthly challenges, anonymized insight wall |

---

**Document Status**: Ready for Phase 0 implementation
**Owner**: VitaNusa Game Design Team
**Review Gate**: All Phase 0 acceptance criteria pass → Phase 1 kickoff