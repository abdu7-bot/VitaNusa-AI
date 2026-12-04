"""Verified multi-source evidence retrieval with safety suppression guards (T061)."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TYPE_CHECKING

from app.islamic.text_separation import separate_verse_layers
from app.knowledge.retrieval import HybridKnowledgeIndex, get_default_vitanusa_index

from .intent_classifier import VerifiedIntentClassification

if TYPE_CHECKING:
    from app.islamic.corpus import IslamicCorpus

VALID_EVIDENCE_TYPES = frozenset(
    {
        "quran_verse",
        "hadith",
        "health_article",
        "trusted_evidence",
        "curated_kb",
    }
)
_VERSE_REF_RE = re.compile(
    r"\b(1[01][0-4]|[1-9][0-9]?)\s*:\s*(28[0-6]|2[0-7][0-9]|1[0-9]{2}|[1-9][0-9]?)\b"
)
_HADITH_TRIGGER_RE = re.compile(
    r"\b(?:hadits|hadis|bukhari|muslim|tirmidzi|tirmidhi|abu\s*dawud|nasai|ibnu\s*majah|riwayat)\b",
    re.IGNORECASE,
)
_QUERY_WORD_RE = re.compile(r"[a-z0-9]{3,}")
_HADITH_QUERY_STOPWORDS = frozenset(
    {
        "apa",
        "bagaimana",
        "tentang",
        "mengenai",
        "hadits",
        "hadis",
        "nabi",
        "rasulullah",
        "tolong",
        "jelaskan",
        "sebutkan",
        "dalil",
        "riwayat",
        "shahih",
        "bukhari",
        "muslim",
        "yang",
        "dan",
        "atau",
        "untuk",
        "dalam",
    }
)


@dataclass(frozen=True, slots=True)
class VerifiedEvidenceItem:
    """Single traceable evidence item retrieved from verified VitaNusa stores."""

    evidence_id: str
    evidence_type: str
    source_id: str
    citation_label: str
    text: str
    verification_status: str
    score: float

    def __post_init__(self) -> None:
        if self.evidence_type not in VALID_EVIDENCE_TYPES:
            raise ValueError(f"unsupported evidence_type: {self.evidence_type!r}")


@dataclass(frozen=True, slots=True)
class EvidenceBundle:
    """Aggregated verified evidence package respecting medical emergency boundaries."""

    items: tuple[VerifiedEvidenceItem, ...]
    has_primary_dalil: bool
    has_health_evidence: bool
    suppressed_for_safety: bool
    provenance_sources: tuple[str, ...]


def _extract_distinct_verse_keys(question: str) -> list[tuple[int, int]]:
    keys: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()
    for surah_s, ayah_s in _VERSE_REF_RE.findall(question):
        key = (int(surah_s), int(ayah_s))
        if key not in seen:
            seen.add(key)
            keys.append(key)
    return keys


def _hadith_search_terms(question: str) -> str:
    tokens = [
        tok
        for tok in _QUERY_WORD_RE.findall(question.lower())
        if tok not in _HADITH_QUERY_STOPWORDS
    ]
    return " ".join(tokens[:6])


def _classify_chunk_type(source_id: str) -> str:
    if source_id.startswith("evidence."):
        return "trusted_evidence"
    if source_id.startswith("kb."):
        return "curated_kb"
    return "health_article"


def retrieve_verified_evidence(
    question: str,
    classification: VerifiedIntentClassification,
    *,
    knowledge_index: HybridKnowledgeIndex | None = None,
    corpus: IslamicCorpus | None = None,
    top_k: int = 3,
) -> EvidenceBundle:
    """Retrieve grounded verified evidence while enforcing emergency safety suppression."""
    if classification.verification_domain == "medical_emergency":
        return EvidenceBundle(
            items=(),
            has_primary_dalil=False,
            has_health_evidence=False,
            suppressed_for_safety=True,
            provenance_sources=(),
        )

    items: list[VerifiedEvidenceItem] = []
    seen_ids: set[str] = set()
    provenance: list[str] = []

    def _add_item(item: VerifiedEvidenceItem) -> None:
        if item.evidence_id in seen_ids:
            return
        seen_ids.add(item.evidence_id)
        items.append(item)
        if item.source_id and item.source_id not in provenance:
            provenance.append(item.source_id)

    if corpus is not None and (classification.requires_dalil or classification.verification_domain == "arabic_linguistics"):
        for surah, ayah in _extract_distinct_verse_keys(question)[: max(1, top_k)]:
            verse = corpus.get_verse(surah, ayah)
            if verse is None:
                continue
            if verse.translations:
                separated = separate_verse_layers(verse)
                trans_text = separated.translations[0].translation_text
                rendered = f"{separated.primary_arabic.arabic_text} — Terjemahan: {trans_text}"
            else:
                rendered = verse.text_uthmani
            _add_item(
                VerifiedEvidenceItem(
                    evidence_id=f"quran:{surah}:{ayah}",
                    evidence_type="quran_verse",
                    source_id=verse.verse_source_id,
                    citation_label=f"QS. {verse.surah_name_latin} ({surah}:{ayah})",
                    text=rendered,
                    verification_status="verified",
                    score=1.0,
                )
            )

        if _HADITH_TRIGGER_RE.search(question):
            search_q = _hadith_search_terms(question)
            if search_q:
                for hadith in corpus.search_hadiths(search_q, limit=max(1, top_k)):
                    _add_item(
                        VerifiedEvidenceItem(
                            evidence_id=f"hadith:{hadith.hadith_id}",
                            evidence_type="hadith",
                            source_id=hadith.source_id,
                            citation_label=f"HR. {hadith.collection.title()} No. {hadith.hadith_number} ({hadith.grade})",
                            text=f"{hadith.matan_arabic} — Terjemahan: {hadith.translation_id}",
                            verification_status="verified",
                            score=0.95,
                        )
                    )

    if classification.verification_domain in {
        "health_education",
        "product_info",
        "general_chat",
        "islamic_dalil",
    }:
        idx = knowledge_index if knowledge_index is not None else get_default_vitanusa_index()
        hits = idx.search(
            question,
            top_k=max(1, top_k),
            verification_statuses=("verified", "reviewed"),
            min_score=0.12,
        )
        for hit in hits:
            chunk = hit.chunk
            ev_type = _classify_chunk_type(chunk.provenance.source_id)
            label = chunk.provenance.citation_label or chunk.provenance.source_title
            _add_item(
                VerifiedEvidenceItem(
                    evidence_id=chunk.chunk_id,
                    evidence_type=ev_type,
                    source_id=chunk.provenance.source_id,
                    citation_label=label,
                    text=chunk.text,
                    verification_status=chunk.provenance.verification_status,
                    score=hit.score,
                )
            )

    has_primary_dalil = any(i.evidence_type in {"quran_verse", "hadith"} for i in items)
    has_health_evidence = any(
        i.evidence_type in {"health_article", "trusted_evidence", "curated_kb"} for i in items
    )
    return EvidenceBundle(
        items=tuple(items),
        has_primary_dalil=has_primary_dalil,
        has_health_evidence=has_health_evidence,
        suppressed_for_safety=False,
        provenance_sources=tuple(provenance),
    )


__all__ = [
    "EvidenceBundle",
    "VALID_EVIDENCE_TYPES",
    "VerifiedEvidenceItem",
    "retrieve_verified_evidence",
]
