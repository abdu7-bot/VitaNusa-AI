"""VitaNusa Knowledge Engine foundation (T031+)."""

from .chunker import (
    SKIP_ARTICLE_FILES,
    chunk_html_article,
    chunk_markdown,
    extract_html_title,
    ingest_vitanusa_articles,
)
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
    "SKIP_ARTICLE_FILES",
    "SOURCE_ID_PATTERN",
    "SourceMetadata",
    "VALID_SOURCE_CATEGORIES",
    "VALID_VERIFICATION_STATUSES",
    "build_knowledge_chunk",
    "chunk_html_article",
    "chunk_markdown",
    "compute_content_sha256",
    "deduplicate_chunks",
    "extract_html_title",
    "ingest_vitanusa_articles",
    "jaccard_similarity",
    "normalize_for_dedup",
    "normalized_fingerprint",
    "token_shingles",
]
