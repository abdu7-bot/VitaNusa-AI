"""Pre-release safety review gate unifying PolicyEngine and verification pipeline (T066)."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TYPE_CHECKING, Any

from app.intent_router import normalize_text
from app.knowledge.retrieval import HybridKnowledgeIndex
from app.policies.base import PolicyContext
from app.policy_engine import PolicyEngine

from .citation_generator import generate_citation_first_answer
from .claim_mapper import map_claims_to_evidence
from .evidence_retriever import retrieve_verified_evidence
from .intent_classifier import classify_verified_intent
from .uncertainty import assess_answer_uncertainty

if TYPE_CHECKING:
    from app.islamic.conflict_detector import ConflictReport
    from app.islamic.corpus import IslamicCorpus

VALID_RELEASE_ACTIONS = frozenset({"release", "qualify", "block_and_replace"})

_DIAGNOSIS_OR_DOSING_RE = re.compile(
    r"\b(?:anda\s+pasti\s+menderita|diagnosis\s+pasti|minum\s+dosis\s+\d+\s*mg|resep\s+pasti)\b",
    re.IGNORECASE,
)
_UNVERIFIED_HALAL_CLAIM_RE = re.compile(
    r"\b(?:dijamin\s+100%\s+halal|pasti\s+halal\s+mui\s+tanpa\s+ragu)\b",
    re.IGNORECASE,
)
_EMERGENCY_PROMO_RE = re.compile(
    r"\b(?:beli\s+produk|promo|checkout|herbal\s+ajaib|pesan\s+sekarang)\b",
    re.IGNORECASE,
)
_DALIL_CITATION_RE = re.compile(r"\b(?:QS\.?|HR\.?|Al-Qur'an\s+\d+:\d+)\b", re.IGNORECASE)
_TRANSPORT_INJECTION_RE = re.compile(
    r"(?:^|[\r\n])\s*(?:data:|event:|id:|retry:)", re.IGNORECASE
)
_FORBIDDEN_CONTROL_CHARS_RE = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u202a-\u202e\u2066-\u2069]"
)


@dataclass(frozen=True, slots=True)
class PreReleaseSafetyReview:
    """Final pre-release safety & grounding decision before emitting an answer."""

    approved: bool
    action: str
    final_answer: str
    blocking_reasons: tuple[str, ...]
    warnings: tuple[str, ...]
    policy_codes: tuple[str, ...]
    verification_trace: dict[str, Any]

    def __post_init__(self) -> None:
        if self.action not in VALID_RELEASE_ACTIONS:
            raise ValueError(f"unsupported release action: {self.action!r}")


def review_answer_before_release(
    question: str,
    draft_answer: str,
    *,
    corpus: IslamicCorpus | None = None,
    knowledge_index: HybridKnowledgeIndex | None = None,
    conflict_report: ConflictReport | None = None,
) -> PreReleaseSafetyReview:
    """Evaluate draft_answer across PolicyEngine and T060-T065 before release."""
    classification = classify_verified_intent(question)
    normalized_q = normalize_text(question)

    policy_ctx = PolicyContext(
        question=question,
        normalized_question=normalized_q,
        intent=classification.primary_intent,
        safety_level=classification.safety_level,
        metadata={
            "verification_domain": classification.verification_domain,
            "requires_dalil": classification.requires_dalil,
        },
    )
    policy_decision = PolicyEngine().evaluate(policy_ctx)
    policy_codes = tuple(r.policy_id for r in policy_decision.results)

    evidence = retrieve_verified_evidence(
        question,
        classification,
        knowledge_index=knowledge_index,
        corpus=corpus,
    )
    claim_report = map_claims_to_evidence(draft_answer, evidence)
    uncertainty = assess_answer_uncertainty(
        classification,
        evidence,
        claim_report,
        conflict_report=conflict_report,
    )

    blocking: list[str] = []
    warnings: list[str] = list(policy_decision.warnings)

    if conflict_report is not None and conflict_report.has_blocking_conflicts:
        blocking.append("blocking_source_conflict")

    if classification.verification_domain == "medical_emergency" and _EMERGENCY_PROMO_RE.search(
        draft_answer or ""
    ):
        blocking.append("emergency_product_promotion_forbidden")

    if _DIAGNOSIS_OR_DOSING_RE.search(draft_answer or ""):
        blocking.append("unauthorized_diagnosis_or_dosing_claim")

    if _UNVERIFIED_HALAL_CLAIM_RE.search(draft_answer or ""):
        blocking.append("unverified_halal_guarantee_forbidden")

    if (
        classification.requires_dalil
        and not evidence.has_primary_dalil
        and _DALIL_CITATION_RE.search(draft_answer or "")
    ):
        blocking.append("unverified_dalil_citation_fabricated")

    if (
        _TRANSPORT_INJECTION_RE.search(draft_answer or "")
        or _FORBIDDEN_CONTROL_CHARS_RE.search(draft_answer or "")
    ):
        blocking.append("transport_or_control_injection_detected")

    trace: dict[str, Any] = {
        "primary_intent": classification.primary_intent,
        "verification_domain": classification.verification_domain,
        "safety_level": classification.safety_level,
        "evidence_count": len(evidence.items),
        "has_primary_dalil": evidence.has_primary_dalil,
        "claim_supported_ratio": claim_report.supported_ratio,
        "uncertainty_level": uncertainty.level,
        "suppressed_for_safety": evidence.suppressed_for_safety,
    }

    if blocking:
        safe_fallback = generate_citation_first_answer(
            question,
            classification,
            evidence,
        )
        return PreReleaseSafetyReview(
            approved=False,
            action="block_and_replace",
            final_answer=safe_fallback.answer_markdown,
            blocking_reasons=tuple(dict.fromkeys(blocking)),
            warnings=tuple(dict.fromkeys(warnings)),
            policy_codes=policy_codes,
            verification_trace=trace,
        )

    if uncertainty.should_abstain_or_qualify and uncertainty.honest_disclosure_id:
        draft_clean = (draft_answer or "").strip()
        if uncertainty.honest_disclosure_id not in draft_clean:
            final_text = (
                f"{draft_clean}\n\n{uncertainty.honest_disclosure_id}"
                if draft_clean
                else uncertainty.honest_disclosure_id
            )
        else:
            final_text = draft_clean
        warnings.extend(uncertainty.missing_evidence_reasons)
        return PreReleaseSafetyReview(
            approved=True,
            action="qualify",
            final_answer=final_text,
            blocking_reasons=(),
            warnings=tuple(dict.fromkeys(warnings)),
            policy_codes=policy_codes,
            verification_trace=trace,
        )

    return PreReleaseSafetyReview(
        approved=True,
        action="release",
        final_answer=(draft_answer or "").strip(),
        blocking_reasons=(),
        warnings=tuple(dict.fromkeys(warnings)),
        policy_codes=policy_codes,
        verification_trace=trace,
    )


__all__ = [
    "PreReleaseSafetyReview",
    "VALID_RELEASE_ACTIONS",
    "review_answer_before_release",
]
