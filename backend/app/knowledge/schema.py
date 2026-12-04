"""Unified source metadata schema for the VitaNusa Knowledge Engine (T031)."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
from typing import Any
from urllib.parse import urlparse

VALID_VERIFICATION_STATUSES = frozenset({"verified", "reviewed", "unverified", "deprecated"})
VALID_SOURCE_CATEGORIES = frozenset(
    {
        "health_education",
        "islamic_primary",
        "islamic_reflection",
        "product_catalog",
        "research",
        "governance",
    }
)
SOURCE_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{0,95}$")
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
UNSAFE_URL_SCHEMES = frozenset({"javascript", "data", "vbscript", "file"})


def compute_content_sha256(text: str) -> str:
    """Compute canonical UTF-8 SHA-256 hex digest for source or chunk text."""

    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _validate_source_url(url: str) -> str:
    cleaned = str(url).strip()
    if not cleaned:
        return ""
    parsed = urlparse(cleaned)
    scheme = parsed.scheme.lower()
    if scheme in UNSAFE_URL_SCHEMES:
        raise ValueError(f"unsafe source_url scheme '{scheme}'")
    if scheme not in {"http", "https"}:
        raise ValueError(f"source_url must use http or https scheme, got '{scheme or 'empty'}'")
    if not parsed.netloc:
        raise ValueError("source_url must include a network host")
    return cleaned


def _normalize_tags(tags: tuple[str, ...] | list[str] | set[str]) -> tuple[str, ...]:
    if not isinstance(tags, (tuple, list, set)):
        raise ValueError("tags must be a sequence of strings")
    result: list[str] = []
    for raw in tags:
        text = str(raw).strip().lower()
        if not text:
            raise ValueError("tags cannot contain empty values")
        if text not in result:
            result.append(text)
    return tuple(result)


@dataclass(frozen=True)
class SourceMetadata:
    """Validated metadata contract for any ingested VitaNusa knowledge source."""

    source_id: str
    title: str
    author_or_org: str
    category: str
    language: str = "id"
    version: str = "1.0"
    published_at: str = ""
    source_url: str = ""
    local_path: str = ""
    license: str = "internal"
    verification_status: str = "unverified"
    verified_by: str | None = None
    content_sha256: str = ""
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        sid = str(self.source_id).strip()
        if not SOURCE_ID_PATTERN.fullmatch(sid):
            raise ValueError(f"invalid source_id '{self.source_id}'")
        object.__setattr__(self, "source_id", sid)

        title = str(self.title).strip()
        if not title:
            raise ValueError("title cannot be empty")
        object.__setattr__(self, "title", title)

        author = str(self.author_or_org).strip()
        if not author:
            raise ValueError("author_or_org cannot be empty")
        object.__setattr__(self, "author_or_org", author)

        category = str(self.category).strip().lower()
        if category not in VALID_SOURCE_CATEGORIES:
            raise ValueError(f"unsupported category '{self.category}'")
        object.__setattr__(self, "category", category)

        lang = str(self.language).strip().lower()
        if not lang:
            raise ValueError("language cannot be empty")
        object.__setattr__(self, "language", lang)

        version = str(self.version).strip()
        if not version:
            raise ValueError("version cannot be empty")
        object.__setattr__(self, "version", version)

        object.__setattr__(self, "published_at", str(self.published_at).strip())
        object.__setattr__(self, "source_url", _validate_source_url(self.source_url))
        object.__setattr__(self, "local_path", str(self.local_path).strip())
        object.__setattr__(self, "license", str(self.license).strip() or "internal")

        status = str(self.verification_status).strip().lower()
        if status not in VALID_VERIFICATION_STATUSES:
            raise ValueError(f"unsupported verification_status '{self.verification_status}'")
        object.__setattr__(self, "verification_status", status)

        verifier = str(self.verified_by).strip() if self.verified_by is not None else None
        if verifier == "":
            verifier = None
        if status == "verified" and not verifier:
            raise ValueError("verification_status='verified' requires a non-empty verified_by")
        object.__setattr__(self, "verified_by", verifier)

        digest = str(self.content_sha256).strip().lower()
        if digest and not SHA256_PATTERN.fullmatch(digest):
            raise ValueError("content_sha256 must be a 64-character lowercase hex digest")
        object.__setattr__(self, "content_sha256", digest)

        object.__setattr__(self, "tags", _normalize_tags(self.tags))

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "title": self.title,
            "author_or_org": self.author_or_org,
            "category": self.category,
            "language": self.language,
            "version": self.version,
            "published_at": self.published_at,
            "source_url": self.source_url,
            "local_path": self.local_path,
            "license": self.license,
            "verification_status": self.verification_status,
            "verified_by": self.verified_by,
            "content_sha256": self.content_sha256,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SourceMetadata":
        if not isinstance(data, dict):
            raise ValueError("source metadata must be a mapping")
        return cls(
            source_id=data["source_id"],
            title=data["title"],
            author_or_org=data["author_or_org"],
            category=data["category"],
            language=data.get("language", "id"),
            version=data.get("version", "1.0"),
            published_at=data.get("published_at", ""),
            source_url=data.get("source_url", ""),
            local_path=data.get("local_path", ""),
            license=data.get("license", "internal"),
            verification_status=data.get("verification_status", "unverified"),
            verified_by=data.get("verified_by"),
            content_sha256=data.get("content_sha256", ""),
            tags=tuple(data.get("tags", ())),
        )
