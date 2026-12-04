"""Per-chunk provenance and integrity contract for VitaNusa Knowledge Engine (T032)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .schema import (
    SHA256_PATTERN,
    SourceMetadata,
    VALID_VERIFICATION_STATUSES,
    compute_content_sha256,
)


def _normalize_section_path(section_path: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    if not isinstance(section_path, (tuple, list)):
        raise ValueError("section_path must be a tuple or list of strings")
    parts: list[str] = []
    for item in section_path:
        cleaned = str(item).strip()
        if cleaned:
            parts.append(cleaned)
    return tuple(parts)


@dataclass(frozen=True)
class ChunkProvenance:
    """Lineage and citation metadata bound to a single KnowledgeChunk."""

    source_id: str
    source_title: str
    author_or_org: str
    section_path: tuple[str, ...]
    chunk_index: int
    char_start: int
    char_end: int
    source_sha256: str
    chunk_sha256: str
    verification_status: str
    source_url: str = ""
    local_path: str = ""
    citation_label: str = ""

    def __post_init__(self) -> None:
        sid = str(self.source_id).strip()
        title = str(self.source_title).strip()
        author = str(self.author_or_org).strip()
        if not sid or not title or not author:
            raise ValueError("source_id, source_title, and author_or_org are required")
        object.__setattr__(self, "source_id", sid)
        object.__setattr__(self, "source_title", title)
        object.__setattr__(self, "author_or_org", author)

        path_tuple = _normalize_section_path(self.section_path)
        object.__setattr__(self, "section_path", path_tuple)

        if isinstance(self.chunk_index, bool) or self.chunk_index < 0:
            raise ValueError("chunk_index must be >= 0")
        if isinstance(self.char_start, bool) or isinstance(self.char_end, bool):
            raise ValueError("char_start and char_end must be integers")
        if self.char_start < 0 or self.char_end < self.char_start:
            raise ValueError("invalid character span: require 0 <= char_start <= char_end")

        chunk_digest = str(self.chunk_sha256).strip().lower()
        if not SHA256_PATTERN.fullmatch(chunk_digest):
            raise ValueError("chunk_sha256 must be a valid 64-char hex digest")
        object.__setattr__(self, "chunk_sha256", chunk_digest)

        src_digest = str(self.source_sha256).strip().lower()
        if src_digest and not SHA256_PATTERN.fullmatch(src_digest):
            raise ValueError("source_sha256 must be a valid 64-char hex digest when provided")
        object.__setattr__(self, "source_sha256", src_digest)

        status = str(self.verification_status).strip().lower()
        if status not in VALID_VERIFICATION_STATUSES:
            raise ValueError(f"unsupported verification_status '{self.verification_status}'")
        object.__setattr__(self, "verification_status", status)

        object.__setattr__(self, "source_url", str(self.source_url).strip())
        object.__setattr__(self, "local_path", str(self.local_path).strip())

        label = str(self.citation_label).strip()
        if not label:
            label = f"{title} — {' > '.join(path_tuple)}" if path_tuple else title
        object.__setattr__(self, "citation_label", label)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source_title": self.source_title,
            "author_or_org": self.author_or_org,
            "section_path": list(self.section_path),
            "chunk_index": self.chunk_index,
            "char_start": self.char_start,
            "char_end": self.char_end,
            "source_sha256": self.source_sha256,
            "chunk_sha256": self.chunk_sha256,
            "verification_status": self.verification_status,
            "source_url": self.source_url,
            "local_path": self.local_path,
            "citation_label": self.citation_label,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ChunkProvenance":
        if not isinstance(data, dict):
            raise ValueError("provenance data must be a mapping")
        return cls(
            source_id=data["source_id"],
            source_title=data["source_title"],
            author_or_org=data["author_or_org"],
            section_path=tuple(data.get("section_path", ())),
            chunk_index=int(data["chunk_index"]),
            char_start=int(data["char_start"]),
            char_end=int(data["char_end"]),
            source_sha256=data.get("source_sha256", ""),
            chunk_sha256=data["chunk_sha256"],
            verification_status=data["verification_status"],
            source_url=data.get("source_url", ""),
            local_path=data.get("local_path", ""),
            citation_label=data.get("citation_label", ""),
        )


@dataclass(frozen=True)
class KnowledgeChunk:
    """Integrity-checked text unit with bound source provenance."""

    chunk_id: str
    text: str
    provenance: ChunkProvenance
    tags: tuple[str, ...] = ()
    metadata: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        cid = str(self.chunk_id).strip()
        if not cid:
            raise ValueError("chunk_id cannot be empty")
        object.__setattr__(self, "chunk_id", cid)

        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("text cannot be empty")
        if not isinstance(self.provenance, ChunkProvenance):
            raise TypeError("provenance must be a ChunkProvenance instance")

        expected_digest = compute_content_sha256(self.text)
        if expected_digest != self.provenance.chunk_sha256:
            raise ValueError("chunk text does not match provenance.chunk_sha256")

        cleaned_tags = tuple(dict.fromkeys(str(t).strip().lower() for t in self.tags if str(t).strip()))
        object.__setattr__(self, "tags", cleaned_tags)
        object.__setattr__(self, "metadata", tuple((str(k), str(v)) for k, v in self.metadata))

    def verify_integrity(self) -> bool:
        return compute_content_sha256(self.text) == self.provenance.chunk_sha256

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "text": self.text,
            "provenance": self.provenance.to_dict(),
            "tags": list(self.tags),
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "KnowledgeChunk":
        if not isinstance(data, dict):
            raise ValueError("chunk data must be a mapping")
        meta = data.get("metadata", {})
        meta_pairs = tuple(sorted((str(k), str(v)) for k, v in meta.items())) if isinstance(meta, dict) else tuple(meta)
        return cls(
            chunk_id=data["chunk_id"],
            text=data["text"],
            provenance=ChunkProvenance.from_dict(data["provenance"]),
            tags=tuple(data.get("tags", ())),
            metadata=meta_pairs,
        )


def build_knowledge_chunk(
    source: SourceMetadata,
    text: str,
    *,
    section_path: tuple[str, ...] = (),
    chunk_index: int = 0,
    char_start: int = 0,
    char_end: int | None = None,
    tags: tuple[str, ...] = (),
    metadata: tuple[tuple[str, str], ...] = (),
) -> KnowledgeChunk:
    """Create a KnowledgeChunk with deterministic ID, digest, and citation label."""

    if not isinstance(source, SourceMetadata):
        raise TypeError("source must be a SourceMetadata instance")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text cannot be empty")
    end_pos = char_start + len(text) if char_end is None else char_end
    chunk_digest = compute_content_sha256(text)
    chunk_id = f"{source.source_id}#{chunk_index}:{chunk_digest[:12]}"
    combined_tags = tuple(dict.fromkeys([*source.tags, *tags]))

    provenance = ChunkProvenance(
        source_id=source.source_id,
        source_title=source.title,
        author_or_org=source.author_or_org,
        section_path=section_path,
        chunk_index=chunk_index,
        char_start=char_start,
        char_end=end_pos,
        source_sha256=source.content_sha256,
        chunk_sha256=chunk_digest,
        verification_status=source.verification_status,
        source_url=source.source_url,
        local_path=source.local_path,
    )
    return KnowledgeChunk(
        chunk_id=chunk_id,
        text=text,
        provenance=provenance,
        tags=combined_tags,
        metadata=metadata,
    )
