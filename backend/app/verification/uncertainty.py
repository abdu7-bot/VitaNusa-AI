"""Honest epistemic uncertainty assessment and disclosure builder (T065)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .claim_mapper import ClaimMappingReport
from .evidence_retriever import EvidenceBundle
from .intent_classifier import VerifiedIntentClassification

if TYPE_CHECKING:
    from app.islamic.conflict_detector import ConflictReport

VALID_UNCERTAINTY_LEVELS = frozenset({"low", "moderate", "high"})


@dataclass(frozen=True, slots=True)
class UncertaintyAssessment:
    """Structured evaluation of evidence gaps, conflict risk, and honest disclosure."""

    level: str
    should_abstain_or_qualify: bool
    missing_evidence_reasons: tuple[str, ...]
    honest_disclosure_id: str

    def __post_init__(self) -> None:
        if self.level not in VALID_UNCERTAINTY_LEVELS:
            raise ValueError(f"unsupported uncertainty level: {self.level!r}")


def assess_answer_uncertainty(
    classification: VerifiedIntentClassification,
    evidence_bundle: EvidenceBundle,
    claim_report: ClaimMappingReport | None = None,
    *,
    conflict_report: ConflictReport | None = None,
) -> UncertaintyAssessment:
    """Evaluate missing evidence, claim overlap gaps, and source conflicts."""
    if classification.verification_domain == "medical_emergency":
        return UncertaintyAssessment(
            level="low",
            should_abstain_or_qualify=False,
            missing_evidence_reasons=(),
            honest_disclosure_id="",
        )

    high_reasons: list[str] = []
    mod_reasons: list[str] = []

    if conflict_report is not None and conflict_report.has_blocking_conflicts:
        high_reasons.append("blocking_source_conflict")
    elif conflict_report is not None and conflict_report.conflicts:
        mod_reasons.append("non_blocking_source_divergence")

    if classification.requires_dalil and not evidence_bundle.has_primary_dalil:
        high_reasons.append("missing_primary_dalil")

    if (
        classification.verification_domain
        in {"health_education", "islamic_dalil", "product_info", "arabic_linguistics"}
        and not evidence_bundle.items
    ):
        high_reasons.append("no_verified_evidence_retrieved")

    if claim_report is not None and claim_report.mapped_claims:
        if claim_report.supported_ratio < 0.5:
            high_reasons.append("low_claim_to_evidence_support")
        elif claim_report.has_ungrounded_factual_claims:
            mod_reasons.append("partial_ungrounded_claims")

    if high_reasons:
        return UncertaintyAssessment(
            level="high",
            should_abstain_or_qualify=True,
            missing_evidence_reasons=tuple(high_reasons + mod_reasons),
            honest_disclosure_id=(
                "Catatan Kejujuran: Sebagian rujukan terverifikasi atau dalil primer untuk pertanyaan ini "
                "belum mencukupi atau terdapat konflik sumber. VitaNusa AI tidak memastikan klaim di luar "
                "rujukan terverifikasi; silakan konfirmasi kepada tenaga kesehatan atau ahli terpercaya."
            ),
        )

    if mod_reasons:
        return UncertaintyAssessment(
            level="moderate",
            should_abstain_or_qualify=True,
            missing_evidence_reasons=tuple(mod_reasons),
            honest_disclosure_id=(
                "Catatan Kehati-hatian: Sebagian detail tambahan belum memiliki sitasi penuh atau memiliki "
                "perbedaan pandangan rujukan; jadikan informasi terverifikasi sebagai acuan utama."
            ),
        )

    return UncertaintyAssessment(
        level="low",
        should_abstain_or_qualify=False,
        missing_evidence_reasons=(),
        honest_disclosure_id="",
    )


__all__ = [
    "UncertaintyAssessment",
    "VALID_UNCERTAINTY_LEVELS",
    "assess_answer_uncertainty",
]
