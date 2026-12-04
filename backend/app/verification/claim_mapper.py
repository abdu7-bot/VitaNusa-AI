"""Claim-to-source verification mapping draft answer sentences to EvidenceBundle (T062)."""

from __future__ import annotations

from dataclasses import dataclass
import re

from .evidence_retriever import EvidenceBundle

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_CITATION_MARKER_RE = re.compile(r"\[(?:\d+|Rujukan:[^\]]+)\]")
_WORD_RE = re.compile(r"[a-z0-9]{3,}")
_STOPWORDS_ID = frozenset(
    {
        "yang",
        "dan",
        "atau",
        "dengan",
        "untuk",
        "dari",
        "pada",
        "dalam",
        "adalah",
        "akan",
        "juga",
        "bisa",
        "dapat",
        "agar",
        "oleh",
        "sebagai",
        "tidak",
        "bukan",
        "belum",
        "sudah",
        "lebih",
        "sangat",
        "secara",
        "kami",
        "anda",
        "kamu",
        "kita",
        "ini",
        "itu",
    }
)
_NON_CLAIM_PREFIXES = (
    "assalamualaikum",
    "waalaikumsalam",
    "halo",
    "hai,",
    "selamat pagi",
    "selamat siang",
    "selamat sore",
    "selamat malam",
    "sumber terverifikasi",
    "catatan metodologis",
    "catatan amanah",
    "disclaimer:",
)
_DISCLAIMER_KEYWORDS = (
    "edukasi umum, bukan diagnosis",
    "bukan pengganti konsultasi dokter",
    "bukan penetapan fatwa final",
)


def _tokens(text: str) -> set[str]:
    return {t for t in _WORD_RE.findall(text.lower()) if t not in _STOPWORDS_ID}


def _is_non_claim_sentence(sentence: str) -> bool:
    lowered = sentence.strip().lower()
    if not lowered or len(_tokens(lowered)) < 2:
        return True
    if any(lowered.startswith(pref) for pref in _NON_CLAIM_PREFIXES):
        return True
    if re.match(r"^\[?\d+\]?\s*:", lowered):
        return True
    return any(kw in lowered for kw in _DISCLAIMER_KEYWORDS)


@dataclass(frozen=True, slots=True)
class MappedClaim:
    """Single substantive claim extracted from answer text with matched evidence IDs."""

    claim_text: str
    supported: bool
    matched_evidence_ids: tuple[str, ...]
    overlap_score: float
    citation_markers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ClaimMappingReport:
    """Aggregated claim grounding report over an entire draft answer."""

    mapped_claims: tuple[MappedClaim, ...]
    supported_ratio: float
    unsupported_claims: tuple[str, ...]
    has_ungrounded_factual_claims: bool


def map_claims_to_evidence(
    answer_text: str,
    evidence_bundle: EvidenceBundle,
    *,
    min_overlap: float = 0.20,
) -> ClaimMappingReport:
    """Map substantive claims in answer_text against EvidenceBundle items."""
    if not answer_text or not str(answer_text).strip():
        return ClaimMappingReport(
            mapped_claims=(),
            supported_ratio=1.0,
            unsupported_claims=(),
            has_ungrounded_factual_claims=False,
        )

    evidence_tokens = [
        (item.evidence_id, _tokens(f"{item.citation_label} {item.text}"))
        for item in evidence_bundle.items
    ]

    mapped: list[MappedClaim] = []
    unsupported: list[str] = []

    for raw_sentence in _SENTENCE_SPLIT_RE.split(answer_text.strip()):
        sentence = raw_sentence.strip(" -*\t")
        if _is_non_claim_sentence(sentence):
            continue

        markers = tuple(_CITATION_MARKER_RE.findall(sentence))
        claim_toks = _tokens(sentence)
        matched_ids: list[str] = []
        best_score = 0.0

        for ev_id, ev_toks in evidence_tokens:
            if not ev_toks or not claim_toks:
                continue
            overlap = len(claim_toks & ev_toks) / len(claim_toks)
            if overlap > best_score:
                best_score = overlap
            if overlap >= min_overlap:
                matched_ids.append(ev_id)

        is_supported = len(matched_ids) > 0
        if not is_supported:
            unsupported.append(sentence)

        mapped.append(
            MappedClaim(
                claim_text=sentence,
                supported=is_supported,
                matched_evidence_ids=tuple(matched_ids),
                overlap_score=round(best_score, 4),
                citation_markers=markers,
            )
        )

    if not mapped:
        return ClaimMappingReport(
            mapped_claims=(),
            supported_ratio=1.0,
            unsupported_claims=(),
            has_ungrounded_factual_claims=False,
        )

    supported_count = sum(1 for item in mapped if item.supported)
    ratio = round(supported_count / len(mapped), 4)
    return ClaimMappingReport(
        mapped_claims=tuple(mapped),
        supported_ratio=ratio,
        unsupported_claims=tuple(unsupported),
        has_ungrounded_factual_claims=len(unsupported) > 0,
    )


__all__ = [
    "ClaimMappingReport",
    "MappedClaim",
    "map_claims_to_evidence",
]
