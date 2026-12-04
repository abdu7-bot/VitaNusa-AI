"""VitaNusa Answer Verification Pipeline package (P6: T060+)."""

from .citation_generator import (
    CitationFirstAnswer,
    generate_citation_first_answer,
)
from .claim_mapper import (
    ClaimMappingReport,
    MappedClaim,
    map_claims_to_evidence,
)
from .epistemic_labels import (
    EpistemicSeparationReport,
    LabeledAnswerSection,
    VALID_ANSWER_LAYERS,
    validate_and_format_epistemic_sections,
)
from .evidence_retriever import (
    VALID_EVIDENCE_TYPES,
    EvidenceBundle,
    VerifiedEvidenceItem,
    retrieve_verified_evidence,
)
from .intent_classifier import (
    VerifiedIntentClassification,
    classify_verified_intent,
)

__all__ = [
    "CitationFirstAnswer",
    "ClaimMappingReport",
    "EpistemicSeparationReport",
    "EvidenceBundle",
    "LabeledAnswerSection",
    "MappedClaim",
    "VALID_ANSWER_LAYERS",
    "VALID_EVIDENCE_TYPES",
    "VerifiedEvidenceItem",
    "VerifiedIntentClassification",
    "classify_verified_intent",
    "generate_citation_first_answer",
    "map_claims_to_evidence",
    "retrieve_verified_evidence",
    "validate_and_format_epistemic_sections",
]
