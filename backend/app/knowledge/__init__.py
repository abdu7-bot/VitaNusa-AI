"""VitaNusa Knowledge Engine foundation (T031+)."""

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
    "KnowledgeChunk",
    "SHA256_PATTERN",
    "SOURCE_ID_PATTERN",
    "SourceMetadata",
    "VALID_SOURCE_CATEGORIES",
    "VALID_VERIFICATION_STATUSES",
    "build_knowledge_chunk",
    "compute_content_sha256",
]
