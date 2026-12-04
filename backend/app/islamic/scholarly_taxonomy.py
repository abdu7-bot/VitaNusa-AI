"""Epistemic separation of ijma', jumhur, ikhtilaf, and individual scholarly opinions (T045)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .corpus import VerifiedScholarlyPosition

VALID_EPISTEMIC_LEVELS = frozenset(
    {
        "ijma",
        "jumhur",
        "ikhtilaf",
        "single_scholar_opinion",
        "contemporary_ijtihad",
    }
)

_CLASSIFICATION_ALIASES: dict[str, str] = {
    "ijma": "ijma",
    "ijma'": "ijma",
    "konsensus": "ijma",
    "jumhur": "jumhur",
    "mayoritas": "jumhur",
    "ikhtilaf": "ikhtilaf",
    "perbedaan_pendapat": "ikhtilaf",
    "khilafiyah": "ikhtilaf",
    "single_scholar_opinion": "single_scholar_opinion",
    "pendapat_ulama": "single_scholar_opinion",
    "qawl": "single_scholar_opinion",
    "contemporary_ijtihad": "contemporary_ijtihad",
    "ijtihad": "contemporary_ijtihad",
    "ijtihad_kontemporer": "contemporary_ijtihad",
}

_EPISTEMIC_LABELS_ID: dict[str, str] = {
    "ijma": "Ijma' (Konsensus Ulama)",
    "jumhur": "Pendapat Jumhur (Mayoritas Ulama)",
    "ikhtilaf": "Ikhtilaf Ulama (Perbedaan Pendangan Muktabar)",
    "single_scholar_opinion": "Pendapat Ulama Tertentu",
    "contemporary_ijtihad": "Ijtihad / Kajian Kontemporer",
}

NON_FATWA_EPISTEMIC_DISCLAIMER = (
    "Catatan Metodologis: Pemaparan ini bersifat edukasi keilmuan dengan membedakan "
    "konsensus (ijma'), mayoritas (jumhur), perbedaan pendapat (ikhtilaf), dan pendapat "
    "ulama tertentu, bukan penetapan fatwa final atas kondisi pribadi."
)


def normalize_epistemic_level(raw_level: str) -> str:
    """Normalize classification string into canonical epistemic tier or raise ValueError."""
    if not isinstance(raw_level, str) or not raw_level.strip():
        raise ValueError("epistemic_level must be a non-empty string")
    key = raw_level.strip().lower().replace("-", "_").replace(" ", "_")
    if key in _CLASSIFICATION_ALIASES:
        return _CLASSIFICATION_ALIASES[key]
    raise ValueError(f"unsupported epistemic classification: {raw_level!r}")


@dataclass(frozen=True, slots=True)
class ScholarlyClaim:
    """Normalized scholarly position with mandatory attribution and epistemic classification."""

    topic_slug: str
    epistemic_level: str
    summary: str
    scholar_or_madhhab: str
    citation_ref: str
    dalil_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        slug = str(self.topic_slug).strip().lower()
        summary = str(self.summary).strip()
        scholar = str(self.scholar_or_madhhab).strip()
        citation = str(self.citation_ref).strip()
        if not slug:
            raise ValueError("topic_slug must not be empty")
        if not summary:
            raise ValueError("summary must not be empty")
        if not scholar:
            raise ValueError("scholar_or_madhhab must not be empty")
        if not citation:
            raise ValueError("citation_ref must not be empty")

        normalized_level = normalize_epistemic_level(self.epistemic_level)
        cleaned_refs = tuple(str(r).strip() for r in self.dalil_refs if str(r).strip())

        object.__setattr__(self, "topic_slug", slug)
        object.__setattr__(self, "epistemic_level", normalized_level)
        object.__setattr__(self, "summary", summary)
        object.__setattr__(self, "scholar_or_madhhab", scholar)
        object.__setattr__(self, "citation_ref", citation)
        object.__setattr__(self, "dalil_refs", cleaned_refs)


@dataclass(frozen=True, slots=True)
class TopicConsensusBundle:
    """Epistemic classification bundle for a given topic across scholarly sources."""

    topic_slug: str
    dominant_level: str
    positions: tuple[ScholarlyClaim, ...]
    requires_neutral_ikhtilaf_framing: bool
    disclaimer: str


def _to_scholarly_claim(
    topic_slug: str,
    item: VerifiedScholarlyPosition | ScholarlyClaim,
) -> ScholarlyClaim:
    if isinstance(item, ScholarlyClaim):
        return item
    if isinstance(item, VerifiedScholarlyPosition):
        return ScholarlyClaim(
            topic_slug=item.topic_slug or topic_slug,
            epistemic_level=item.classification,
            summary=item.summary,
            scholar_or_madhhab=item.scholar_or_madhhab,
            citation_ref=item.citation_ref,
        )
    raise TypeError(f"Expected ScholarlyClaim or VerifiedScholarlyPosition, got {type(item).__name__}")


def classify_scholarly_positions(
    topic_slug: str,
    positions: Sequence[VerifiedScholarlyPosition | ScholarlyClaim],
) -> TopicConsensusBundle:
    """Classify positions while strictly preventing ikhtilaf/single views from becoming ijma."""
    cleaned_topic = str(topic_slug).strip().lower()
    if not cleaned_topic:
        raise ValueError("topic_slug must not be empty")
    if not positions:
        raise ValueError("at least one scholarly position is required")

    claims = tuple(_to_scholarly_claim(cleaned_topic, item) for item in positions)
    levels = {claim.epistemic_level for claim in claims}
    distinct_scholars = {claim.scholar_or_madhhab.lower() for claim in claims}

    if levels == {"ijma"}:
        dominant = "ijma"
        neutral_framing = False
    elif "ikhtilaf" in levels or len(levels) > 1 or (
        levels == {"single_scholar_opinion"} and len(distinct_scholars) > 1
    ):
        # Never promote mixed, divergent, or multi-scholar non-consensus claims into ijma'.
        dominant = "ikhtilaf"
        neutral_framing = True
    else:
        dominant = next(iter(levels))
        neutral_framing = True

    return TopicConsensusBundle(
        topic_slug=cleaned_topic,
        dominant_level=dominant,
        positions=claims,
        requires_neutral_ikhtilaf_framing=neutral_framing,
        disclaimer=NON_FATWA_EPISTEMIC_DISCLAIMER,
    )


def format_epistemic_summary_id(bundle: TopicConsensusBundle) -> str:
    """Format Indonesian educational summary distinguishing epistemic status without fatwa."""
    header = _EPISTEMIC_LABELS_ID.get(bundle.dominant_level, bundle.dominant_level)
    lines = [f"Topik: {bundle.topic_slug} — Status Epistemik: {header}"]
    for claim in bundle.positions:
        tier_label = _EPISTEMIC_LABELS_ID.get(claim.epistemic_level, claim.epistemic_level)
        lines.append(
            f"- [{tier_label}] {claim.scholar_or_madhhab}: {claim.summary} (Rujukan: {claim.citation_ref})"
        )
    if bundle.requires_neutral_ikhtilaf_framing:
        lines.append(
            "- Bingkai Ikhtilaf: Terdapat ragam pandangan atau catatan mazhab/ulama sehingga tidak disimpulkan sebagai konsensus mutlak."
        )
    lines.append(bundle.disclaimer)
    return "\n".join(lines)


__all__ = [
    "NON_FATWA_EPISTEMIC_DISCLAIMER",
    "ScholarlyClaim",
    "TopicConsensusBundle",
    "VALID_EPISTEMIC_LEVELS",
    "classify_scholarly_positions",
    "format_epistemic_summary_id",
    "normalize_epistemic_level",
]
