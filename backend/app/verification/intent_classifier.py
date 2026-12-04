"""Verified intent classification mapping safety, dalil, Arabic, and health domains (T060)."""

from __future__ import annotations

from dataclasses import dataclass
import re

from app.intent_router import detect_intent, normalize_text
from app.safety_v3 import SafetyLevel, evaluate_safety

_ARABIC_SCRIPT_RE = re.compile(r"[\u0600-\u06FF]")
_VERSE_REF_RE = re.compile(
    r"\b(?:1[01][0-4]|[1-9][0-9]?)\s*:\s*(?:28[0-6]|2[0-7][0-9]|1[0-9]{2}|[1-9][0-9]?)\b"
)
_DALIL_KEYWORDS = (
    "alquran",
    "al-quran",
    "al-qur'an",
    "quran",
    "qur'an",
    "qs.",
    "qs ",
    "ayat",
    "surah",
    "surat",
    "hadits",
    "hadis",
    "dalil",
    "tafsir",
    "ijma",
    "ikhtilaf",
    "fiqih",
    "fikih",
    "fatwa",
    "bukhari",
    "muslim",
)
_ARABIC_LINGUISTICS_KEYWORDS = (
    "nahwu",
    "sharf",
    "sharaf",
    "i'rab",
    "irab",
    "akar kata",
    "judhur",
    "lemma",
    "morfologi arab",
    "harakat",
    "tasrif",
    "bahasa arab",
)
_MEDICAL_INTENTS = frozenset(
    {
        "danger_sign",
        "medication_request",
        "health_general",
        "health_navigator",
        "vitacheck",
    }
)


@dataclass(frozen=True, slots=True)
class VerifiedIntentClassification:
    """Structured intent and verification-requirement profile for one user question."""

    primary_intent: str
    verification_domain: str
    safety_level: str
    requires_dalil: bool
    requires_arabic_verification: bool
    requires_medical_boundary: bool
    confidence: float
    reasons: tuple[str, ...]


def classify_verified_intent(question: str) -> VerifiedIntentClassification:
    """Classify user question across safety_v3, intent_router, Arabic, and dalil needs."""
    raw = question if isinstance(question, str) else ""
    normalized = normalize_text(raw)
    safety = evaluate_safety(raw)
    routed = detect_intent(raw, safety_decision=safety)

    primary_intent = str(routed.get("intent") or "general_chat")
    safety_level = safety.to_safety_level_string()
    reasons: list[str] = list(safety.reason_codes)

    has_arabic = bool(_ARABIC_SCRIPT_RE.search(raw))
    has_verse_ref = bool(_VERSE_REF_RE.search(raw))
    has_dalil_kw = any(kw in normalized for kw in _DALIL_KEYWORDS)
    has_arabic_ling_kw = any(kw in normalized for kw in _ARABIC_LINGUISTICS_KEYWORDS)

    requires_arabic_verification = has_arabic or has_arabic_ling_kw
    requires_dalil = (
        primary_intent == "quranic_reflection" or has_verse_ref or has_dalil_kw
    )
    requires_medical_boundary = (
        safety.level in (SafetyLevel.EMERGENCY, SafetyLevel.HIGH_RISK)
        or primary_intent in _MEDICAL_INTENTS
    )

    if safety.level == SafetyLevel.EMERGENCY or primary_intent == "danger_sign":
        domain = "medical_emergency"
        confidence = 0.98
        reasons.append("emergency_override")
    elif requires_arabic_verification and not requires_dalil:
        domain = "arabic_linguistics"
        confidence = 0.92
        reasons.append("arabic_script_or_linguistics_detected")
    elif requires_dalil:
        domain = "islamic_dalil"
        confidence = 0.94 if (has_verse_ref or has_arabic) else 0.88
        if has_verse_ref:
            reasons.append("explicit_verse_reference")
        if has_dalil_kw:
            reasons.append("islamic_dalil_keywords")
    elif primary_intent == "product_claim":
        domain = "product_info"
        confidence = 0.88
        reasons.append("product_intent")
    elif primary_intent in {
        "health_general",
        "health_navigator",
        "article_search",
        "vitacheck",
        "medication_request",
    }:
        domain = "health_education"
        confidence = 0.90 if safety.level == SafetyLevel.HIGH_RISK else 0.86
        reasons.append(f"intent:{primary_intent}")
    else:
        domain = "general_chat"
        confidence = 0.80 if primary_intent in {"greeting", "identity"} else 0.70
        reasons.append(f"intent:{primary_intent}")

    return VerifiedIntentClassification(
        primary_intent=primary_intent,
        verification_domain=domain,
        safety_level=safety_level,
        requires_dalil=requires_dalil,
        requires_arabic_verification=requires_arabic_verification,
        requires_medical_boundary=requires_medical_boundary,
        confidence=confidence,
        reasons=tuple(dict.fromkeys(reasons)),
    )


__all__ = [
    "VerifiedIntentClassification",
    "classify_verified_intent",
]
