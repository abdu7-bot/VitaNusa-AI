from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from .search.models import SearchCategory


class HealthIntake(BaseModel):
    """Structured health intake for non-diagnostic context gathering.

    All fields are optional and default to 'unknown' for safety.
    No personal identifiable information is collected (no name, ID, address, phone).
    """

    subject_context: Literal["self", "other_person", "hypothetical", "unknown"] = Field(
        default="unknown",
        description="Who is the health question about?"
    )

    age_group: Literal["child", "adult", "elderly", "unknown"] = Field(
        default="unknown",
        description="Approximate age group (for context, not diagnosis)"
    )

    symptom_text: str = Field(
        default="",
        max_length=2000,
        description="Description of symptoms or health concern"
    )

    onset_context: Literal["now", "today", "recent", "past", "unknown"] = Field(
        default="unknown",
        description="When did the symptom start?"
    )

    severity_context: Literal["mild", "moderate", "severe", "unknown"] = Field(
        default="unknown",
        description="How severe does it feel? (self-reported, not diagnostic)"
    )

    functional_impact: Literal["none", "limited", "severe", "unknown"] = Field(
        default="unknown",
        description="How much does it affect daily activities?"
    )

    relevant_context: list[Literal[
        "pregnancy", "breastfeeding", "chronic_condition",
        "medication", "allergy", "injury", "poisoning", "none", "unknown"
    ]] = Field(
        default_factory=lambda: ["unknown"],
        description="Any relevant medical context"
    )

    @field_validator("symptom_text")
    @classmethod
    def strip_symptom_text(cls, v: str) -> str:
        return v.strip()


class AskRequest(BaseModel):

    question: str = Field(min_length=1, max_length=4000)
    includeQuranicReflection: bool = False
    sessionId: str | None = Field(default=None, max_length=200)


class LlmPreviewRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    provider: str | None = Field(default=None, min_length=1, max_length=50)
    strategy: Literal["priority", "fallback"] | None = None


class SearchPreviewRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    category: SearchCategory = "general"
    provider: str | None = Field(default=None, min_length=1, max_length=50)
    strategy: Literal["priority", "fallback", "aggregate"] | None = None
    maxResults: int = Field(default=5, ge=1, le=10)
    curatedOnly: bool = False


class NavigatorRequest(BaseModel):
    topic: str | None = Field(default=None, max_length=100)
    text: str = Field(min_length=1, max_length=2000)


class NavigatorResponse(BaseModel):
    status: Literal["education", "high_risk", "red_flag", "ambiguous"]
    topic: str | None = None
    action: str
    matchedFlags: list[str] = Field(default_factory=list)
    scope: Literal["education-only", "high-risk", "topic-red-flag", "emergency-first", "ambiguous-clarification"]
    sources: list[dict[str, str]] = Field(default_factory=list)
    evidence: list[dict[str, str]] = Field(default_factory=list)
    evidenceNote: str = "Sumber adalah rujukan edukasi umum, bukan bukti diagnosis individual."
    clarificationRequired: bool = Field(default=False, description="Whether clarification is needed for ambiguous input")
    clarificationQuestions: list[str] = Field(default_factory=list, description="Minimal clarification questions if ambiguous")


class ActionLink(BaseModel):
    label: str
    href: str


class QuranicReflection(BaseModel):
    type: str
    text: str
    note: str


class PolicyResultResponse(BaseModel):
    policyId: str
    domain: str
    status: str
    priority: int
    blocksResponse: bool = False
    message: str | None = None
    recommendedAction: str | None = None
    reasons: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class PolicyDecisionResponse(BaseModel):
    dominantPolicy: str | None = None
    responseBlocked: bool = False
    allowedActions: list[str] = Field(default_factory=list)
    prohibitedActions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    recommendedAction: str | None = None
    results: list[PolicyResultResponse] = Field(default_factory=list)


class IslamicVerseEvidence(BaseModel):
    surahNumber: int
    ayahNumber: int
    surahNameArabic: str
    surahNameLatin: str
    surahNameId: str
    textUthmani: str
    translationId: str | None = None
    sourceRef: str


class IslamicHadithEvidence(BaseModel):
    hadithId: str
    collection: str
    hadithNumber: str
    matanArabic: str
    translationId: str
    grade: str
    graderSource: str
    sourceRef: str


class IslamicScholarlyNote(BaseModel):
    entryType: str
    title: str
    scholarName: str
    summary: str
    sourceRef: str


class IslamicEvidence(BaseModel):
    status: Literal[
        "verified_match",
        "not_in_verified_corpus",
        "corpus_unavailable",
        "boundary_restricted",
    ]
    verses: list[IslamicVerseEvidence] = Field(default_factory=list)
    hadiths: list[IslamicHadithEvidence] = Field(default_factory=list)
    scholarlyNotes: list[IslamicScholarlyNote] = Field(default_factory=list)
    uncertaintyNote: str | None = None
    boundaryNote: str = "Edukasi dan rujukan terverifikasi; bukan fatwa final."


class VerificationSummaryResponse(BaseModel):
    approved: bool
    action: Literal["release", "qualify", "block_and_replace"]
    policyCodes: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    blockingReasons: list[str] = Field(default_factory=list)
    evidenceCount: int = 0
    hasPrimaryDalil: bool = False
    uncertaintyLevel: str = "low"


class AskResponse(BaseModel):
    question: str
    intent: str
    safetyLevel: str
    answer: str
    disclaimer: str
    recommendedAction: str | None = None
    actions: list[ActionLink] = Field(default_factory=list)
    sources: list[dict[str, str]] = Field(default_factory=list)
    quranicReflection: QuranicReflection | None = None
    policyDecision: PolicyDecisionResponse | None = None
    islamicEvidence: IslamicEvidence | None = None
    verificationSummary: VerificationSummaryResponse | None = None
    knowledgeCitations: list[dict[str, str]] = Field(default_factory=list)
    followUpPrompts: list[str] = Field(default_factory=list)
    sessionId: str = Field(default="")


class IslamicSourceItem(BaseModel):
    sourceId: str
    category: str
    title: str
    authorOrOrg: str
    editionVersion: str
    license: str
    licenseNotes: str
    sourceUrl: str
    sha256: str
    verifiedBy: str
    verifiedAt: str


class IslamicSourcesResponse(BaseModel):
    sources: list[IslamicSourceItem] = Field(default_factory=list)


class IslamicSurahSummary(BaseModel):
    surahNumber: int
    nameArabic: str
    nameLatin: str
    nameId: str
    revelationPlace: str
    ayahCount: int


class IslamicSurahListResponse(BaseModel):
    surahs: list[IslamicSurahSummary] = Field(default_factory=list)


class IslamicWordMorphologyItem(BaseModel):
    surahNumber: int
    ayahNumber: int
    wordPosition: int
    surfaceArabic: str
    lemma: str | None = None
    rootArabic: str | None = None
    posTag: str
    syntaxRole: str | None = None
    segments: list[dict[str, Any]] = Field(default_factory=list)
    sourceId: str


class IslamicVerseDetailResponse(BaseModel):
    verse: IslamicVerseEvidence
    words: list[IslamicWordMorphologyItem] = Field(default_factory=list)
    tafsir: list[IslamicScholarlyNote] = Field(default_factory=list)


class IslamicRootSearchResponse(BaseModel):
    rootArabic: str
    count: int
    occurrences: list[IslamicWordMorphologyItem] = Field(default_factory=list)


class IslamicTextSearchResponse(BaseModel):
    query: str
    count: int
    verses: list[IslamicVerseEvidence] = Field(default_factory=list)


class IslamicHadithSearchResponse(BaseModel):
    query: str
    count: int
    hadiths: list[IslamicHadithEvidence] = Field(default_factory=list)


class ArabicVerifyRequest(BaseModel):
    textArabic: str = Field(min_length=1, max_length=2000)
    surahNumber: int | None = Field(default=None, ge=1, le=114)
    ayahNumber: int | None = Field(default=None, ge=1, le=286)
    focusTermArabic: str | None = Field(default=None, max_length=200)
    claimedMeaningId: str | None = Field(default=None, max_length=500)


class ArabicVerifyLexiconItem(BaseModel):
    rootArabic: str
    lemmas: list[str] = Field(default_factory=list)
    primaryMeaningsId: list[str] = Field(default_factory=list)
    domainNotes: str
    sampleQuranRefs: list[str] = Field(default_factory=list)
    corpusOccurrenceCount: int = 0
    sourceId: str


class ArabicVerifyResponse(BaseModel):
    inputText: str
    verseKey: str | None = None
    verified: bool
    confidenceScore: float
    confidenceLevel: str
    exactMatchLevel: str | None = None
    tokenCount: int = 0
    roots: list[str] = Field(default_factory=list)
    lexiconHits: list[ArabicVerifyLexiconItem] = Field(default_factory=list)
    provenanceSources: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class IslamicTopicItem(BaseModel):
    slug: str
    title: str
    emoji: str
    summary: str
    verseRefs: list[str] = Field(default_factory=list)
    hadithQuery: str | None = None


class IslamicTopicListResponse(BaseModel):
    topics: list[IslamicTopicItem] = Field(default_factory=list)


class IslamicTopicVerseItem(BaseModel):
    surahNumber: int
    ayahNumber: int
    surahNameLatin: str
    textUthmani: str
    translationId: str | None = None


class IslamicTopicHadithItem(BaseModel):
    collection: str
    hadithNumber: str
    matanArabic: str
    translationId: str
    grade: str
    graderSource: str


class IslamicTopicDetailResponse(BaseModel):
    slug: str
    title: str
    summary: str
    verses: list[IslamicTopicVerseItem] = Field(default_factory=list)
    hadiths: list[IslamicTopicHadithItem] = Field(default_factory=list)
    boundaryNote: str = "Edukasi dan rujukan terverifikasi; bukan fatwa final."
