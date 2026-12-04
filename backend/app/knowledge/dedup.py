"""Exact and near-duplicate chunk deduplication with provenance lineage (T033)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import hashlib
import re
from typing import Any
import unicodedata

from .provenance import KnowledgeChunk

_VERIFICATION_RANK = {
    "verified": 3,
    "reviewed": 2,
    "unverified": 1,
    "deprecated": 0,
}


def normalize_for_dedup(text: str) -> str:
    """Normalize text by NFKC folding, lowercasing, and stripping punctuation noise."""

    folded = unicodedata.normalize("NFKC", str(text)).lower()
    cleaned = re.sub(r"[^\w\s]", " ", folded)
    return re.sub(r"\s+", " ", cleaned).strip()


def normalized_fingerprint(text: str) -> str:
    """Return SHA-256 hex digest of normalized text for exact-duplicate matching."""

    return hashlib.sha256(normalize_for_dedup(text).encode("utf-8")).hexdigest()


def token_shingles(text: str, k: int = 3) -> frozenset[str]:
    """Build k-word shingles from normalized text (falls back to single tokens if short)."""

    if k < 1:
        raise ValueError("shingle_size must be >= 1")
    tokens = normalize_for_dedup(text).split()
    if not tokens:
        return frozenset()
    if len(tokens) <= k:
        return frozenset({" ".join(tokens)})
    return frozenset(" ".join(tokens[idx : idx + k]) for idx in range(len(tokens) - k + 1))


def jaccard_similarity(left: frozenset[str], right: frozenset[str]) -> float:
    """Compute Jaccard similarity in [0.0, 1.0] between two shingle sets."""

    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    intersection = len(left & right)
    union = len(left | right)
    return intersection / union if union else 0.0


@dataclass(frozen=True)
class DuplicateRecord:
    """Lineage record describing why a duplicate chunk was dropped."""

    dropped_chunk_id: str
    kept_chunk_id: str
    reason: str
    similarity: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "dropped_chunk_id": self.dropped_chunk_id,
            "kept_chunk_id": self.kept_chunk_id,
            "reason": self.reason,
            "similarity": round(self.similarity, 4),
        }


@dataclass(frozen=True)
class DeduplicationResult:
    """Result of deduplicating a sequence of KnowledgeChunk objects."""

    kept: tuple[KnowledgeChunk, ...]
    duplicates: tuple[DuplicateRecord, ...]


def _rank_key(chunk: KnowledgeChunk) -> int:
    return _VERIFICATION_RANK.get(chunk.provenance.verification_status, 0)


def deduplicate_chunks(
    chunks: Sequence[KnowledgeChunk],
    *,
    near_duplicate_threshold: float = 0.85,
    shingle_size: int = 3,
) -> DeduplicationResult:
    """Deduplicate chunks while preferring higher-verified sources and recording lineage."""

    if not (0.0 < near_duplicate_threshold <= 1.0):
        raise ValueError("near_duplicate_threshold must be in (0.0, 1.0]")
    if shingle_size < 1:
        raise ValueError("shingle_size must be >= 1")

    kept_list: list[KnowledgeChunk] = []
    kept_fingerprints: list[str] = []
    kept_shingles: list[frozenset[str]] = []
    duplicates: list[DuplicateRecord] = []

    for candidate in chunks:
        fp = normalized_fingerprint(candidate.text)
        sh = token_shingles(candidate.text, k=shingle_size)

        matched_index: int | None = None
        match_reason = ""
        match_sim = 0.0

        for idx, existing_fp in enumerate(kept_fingerprints):
            if fp == existing_fp:
                matched_index = idx
                match_reason = "exact_normalized"
                match_sim = 1.0
                break
            sim = jaccard_similarity(sh, kept_shingles[idx])
            if sim >= near_duplicate_threshold:
                matched_index = idx
                match_reason = "near_duplicate"
                match_sim = sim
                break

        if matched_index is None:
            kept_list.append(candidate)
            kept_fingerprints.append(fp)
            kept_shingles.append(sh)
            continue

        existing_chunk = kept_list[matched_index]
        if _rank_key(candidate) > _rank_key(existing_chunk):
            kept_list[matched_index] = candidate
            kept_fingerprints[matched_index] = fp
            kept_shingles[matched_index] = sh
            duplicates.append(
                DuplicateRecord(
                    dropped_chunk_id=existing_chunk.chunk_id,
                    kept_chunk_id=candidate.chunk_id,
                    reason=match_reason,
                    similarity=match_sim,
                )
            )
        else:
            duplicates.append(
                DuplicateRecord(
                    dropped_chunk_id=candidate.chunk_id,
                    kept_chunk_id=existing_chunk.chunk_id,
                    reason=match_reason,
                    similarity=match_sim,
                )
            )

    return DeduplicationResult(kept=tuple(kept_list), duplicates=tuple(duplicates))
