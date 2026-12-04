"""VitaNusa Knowledge Engine foundation (T031+)."""

from .schema import (
    SOURCE_ID_PATTERN,
    SHA256_PATTERN,
    SourceMetadata,
    VALID_SOURCE_CATEGORIES,
    VALID_VERIFICATION_STATUSES,
    compute_content_sha256,
)

__all__ = [
    "SHA256_PATTERN",
    "SOURCE_ID_PATTERN",
    "SourceMetadata",
    "VALID_SOURCE_CATEGORIES",
    "VALID_VERIFICATION_STATUSES",
    "compute_content_sha256",
]
