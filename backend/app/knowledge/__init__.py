"""VitaNusa Knowledge Engine foundation (T031+)."""

from .dedup import (
    DeduplicationResult,
    DuplicateRecord,
    deduplicate_chunks,
    jaccard_similarity,
    normalize_for_dedup,
    normalized_fingerprint,
    token_shingles,
)
from .provenance import ChunkProvenance, KnowledgeChunk, build_knowledge_chunk
from .schema import (
    SOURCE_ID_PATTERN,
    SHA256_PATTERN,
    SourceMetadata,
    VALID_SOURCE_CATEGORIES,
    VALID_VERIFICATION_STATUSES,
    compute_content_sha256,
)

__all__ = [
    "ChunkProvenance",
    "DeduplicationResult",
    "DuplicateRecord",
    "KnowledgeChunk",
    "SHA256_PATTERN",
    "SOURCE_ID_PATTERN",
    "SourceMetadata",
    "VALID_SOURCE_CATEGORIES",
    "VALID_VERIFICATION_STATUSES",
    "build_knowledge_chunk",
    "compute_content_sha256",
    "deduplicate_chunks",
    "jaccard_similarity",
    "normalize_for_dedup",
    "normalized_fingerprint",
    "token_shingles",
]
