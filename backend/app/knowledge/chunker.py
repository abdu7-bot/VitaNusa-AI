"""Structured Markdown and HTML article chunking for VitaNusa Knowledge Engine (T034)."""

from __future__ import annotations

import html
from html.parser import HTMLParser
from pathlib import Path
import re
from typing import Sequence

from .dedup import deduplicate_chunks
from .provenance import KnowledgeChunk, build_knowledge_chunk
from .schema import SOURCE_ID_PATTERN, SourceMetadata, compute_content_sha256

SKIP_ARTICLE_FILES = frozenset({"index.html", "detail.html"})
_IGNORED_HTML_TAGS = frozenset({"script", "style", "nav", "footer", "noscript", "svg"})
_BLOCK_HTML_TAGS = frozenset(
    {"p", "li", "blockquote", "aside", "div", "section", "header", "tr", "dt", "dd"}
)
_HEADING_LEVELS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4}
_MD_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)(?:\s+#+)?\s*$")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def _clean_inline_whitespace(text: str) -> str:
    return re.sub(r"[ \t\r\f\v]+", " ", html.unescape(text)).strip()


def _normalize_source_id(raw: str) -> str:
    candidate = re.sub(r"[^a-z0-9._-]+", "-", raw.lower()).strip("._-")
    if not candidate or not candidate[0].isalnum():
        candidate = f"src-{candidate}" if candidate else "src-article"
    candidate = candidate[:96]
    if not SOURCE_ID_PATTERN.fullmatch(candidate):
        return "article-vitanusa"
    return candidate


def _hard_split_words(text: str, max_chunk_chars: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    pieces: list[str] = []
    current = ""
    for word in words:
        if len(word) > max_chunk_chars:
            if current:
                pieces.append(current)
                current = ""
            for idx in range(0, len(word), max_chunk_chars):
                pieces.append(word[idx : idx + max_chunk_chars])
            continue
        candidate = f"{current} {word}".strip() if current else word
        if len(candidate) <= max_chunk_chars:
            current = candidate
        else:
            if current:
                pieces.append(current)
            current = word
    if current:
        pieces.append(current)
    return pieces


def _split_long_paragraph(paragraph: str, max_chunk_chars: int) -> list[str]:
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(paragraph) if s.strip()]
    if len(sentences) <= 1:
        return _hard_split_words(paragraph, max_chunk_chars)

    pieces: list[str] = []
    current = ""
    for sentence in sentences:
        if len(sentence) > max_chunk_chars:
            if current:
                pieces.append(current)
                current = ""
            pieces.extend(_hard_split_words(sentence, max_chunk_chars))
            continue
        candidate = f"{current} {sentence}".strip() if current else sentence
        if len(candidate) <= max_chunk_chars:
            current = candidate
        else:
            if current:
                pieces.append(current)
            current = sentence
    if current:
        pieces.append(current)
    return pieces


def _apply_overlap(pieces: list[str], overlap_chars: int, max_chunk_chars: int) -> list[str]:
    if overlap_chars <= 0 or len(pieces) <= 1:
        return pieces
    overlapped = [pieces[0]]
    for prev, curr in zip(pieces, pieces[1:]):
        tail = prev[-overlap_chars:].lstrip()
        # Snap to word start if cut mid-word.
        if len(prev) > overlap_chars and " " in tail:
            tail = tail.split(" ", 1)[1].strip()
        if tail and len(tail) + 1 + len(curr) <= max_chunk_chars:
            overlapped.append(f"{tail} {curr}")
        else:
            overlapped.append(curr)
    return overlapped


def _split_section_text(
    text: str,
    *,
    max_chunk_chars: int,
    overlap_chars: int = 0,
) -> list[str]:
    cleaned = re.sub(r"\n{3,}", "\n\n", text.strip())
    if not cleaned:
        return []

    paragraphs = [re.sub(r"[ \t]+", " ", p).strip() for p in cleaned.split("\n\n")]
    paragraphs = [p for p in paragraphs if p]

    pieces: list[str] = []
    current = ""
    for para in paragraphs:
        if len(para) > max_chunk_chars:
            if current:
                pieces.append(current)
                current = ""
            pieces.extend(_split_long_paragraph(para, max_chunk_chars))
            continue
        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) <= max_chunk_chars:
            current = candidate
        else:
            if current:
                pieces.append(current)
            current = para
    if current:
        pieces.append(current)

    return _apply_overlap(pieces, overlap_chars, max_chunk_chars)


def _validate_chunk_params(max_chunk_chars: int, overlap_chars: int) -> None:
    if isinstance(max_chunk_chars, bool) or max_chunk_chars < 50:
        raise ValueError("max_chunk_chars must be an integer >= 50")
    if isinstance(overlap_chars, bool) or overlap_chars < 0 or overlap_chars >= max_chunk_chars:
        raise ValueError("overlap_chars must satisfy 0 <= overlap_chars < max_chunk_chars")


def _chunks_from_sections(
    source: SourceMetadata,
    sections: Sequence[tuple[tuple[str, ...], str]],
    *,
    max_chunk_chars: int,
    overlap_chars: int = 0,
) -> tuple[KnowledgeChunk, ...]:
    chunks: list[KnowledgeChunk] = []
    chunk_index = 0
    cursor = 0
    for section_path, body_text in sections:
        pieces = _split_section_text(
            body_text,
            max_chunk_chars=max_chunk_chars,
            overlap_chars=overlap_chars,
        )
        for piece in pieces:
            char_start = cursor
            char_end = char_start + len(piece)
            chunks.append(
                build_knowledge_chunk(
                    source,
                    piece,
                    section_path=section_path,
                    chunk_index=chunk_index,
                    char_start=char_start,
                    char_end=char_end,
                )
            )
            chunk_index += 1
            cursor = char_end + 1
    return tuple(chunks)


def chunk_markdown(
    source: SourceMetadata,
    markdown_text: str,
    *,
    max_chunk_chars: int = 650,
    overlap_chars: int = 0,
) -> tuple[KnowledgeChunk, ...]:
    """Split Markdown content into heading-aware KnowledgeChunks with provenance."""
    _validate_chunk_params(max_chunk_chars, overlap_chars)
    if not markdown_text or not markdown_text.strip():
        return ()

    stack: list[tuple[int, str]] = []
    sections: list[tuple[tuple[str, ...], str]] = []
    buffer: list[str] = []

    def _flush() -> None:
        text = "\n".join(buffer).strip()
        buffer.clear()
        if text:
            sections.append((tuple(title for _, title in stack), text))

    for raw_line in markdown_text.splitlines():
        line = raw_line.rstrip()
        match = _MD_HEADING_RE.match(line.strip())
        if match:
            _flush()
            level = len(match.group(1))
            title = _clean_inline_whitespace(match.group(2))
            while stack and stack[-1][0] >= level:
                stack.pop()
            if title:
                stack.append((level, title))
            continue
        buffer.append(line)

    _flush()
    return _chunks_from_sections(
        source,
        sections,
        max_chunk_chars=max_chunk_chars,
        overlap_chars=overlap_chars,
    )


class _ArticleHTMLParser(HTMLParser):
    """Extract structured heading sections and clean paragraphs from HTML articles."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ignore_depth = 0
        self.in_title = False
        self.title_parts: list[str] = []
        self.first_h1: str = ""

        self.article_depth = 0
        self.saw_article = False

        self._active_heading_tag: str | None = None
        self._heading_parts: list[str] = []

        self._article_stack: list[tuple[int, str]] = []
        self._doc_stack: list[tuple[int, str]] = []
        self._article_blocks: list[str] = []
        self._doc_blocks: list[str] = []
        self._article_sections: list[tuple[tuple[str, ...], str]] = []
        self._doc_sections: list[tuple[tuple[str, ...], str]] = []
        self._current_block: list[str] = []
        self._is_li = False

    def _flush_block(self, target_blocks: list[str]) -> None:
        text = _clean_inline_whitespace("".join(self._current_block))
        self._current_block.clear()
        if not text:
            return
        if self._is_li and not text.startswith("- "):
            target_blocks.append(f"- {text}")
        else:
            target_blocks.append(text)

    def _flush_section(self, *, for_article: bool) -> None:
        blocks = self._article_blocks if for_article else self._doc_blocks
        stack = self._article_stack if for_article else self._doc_stack
        sections = self._article_sections if for_article else self._doc_sections
        if not blocks:
            return
        body = "\n\n".join(blocks).strip()
        blocks.clear()
        if body:
            sections.append((tuple(t for _, t in stack), body))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in _IGNORED_HTML_TAGS:
            self.ignore_depth += 1
            return
        if self.ignore_depth > 0:
            return

        if tag == "title":
            self.in_title = True
            return

        if tag == "article":
            self.saw_article = True
            self.article_depth += 1
            return

        if tag in _HEADING_LEVELS:
            target = self._article_blocks if self.article_depth > 0 else self._doc_blocks
            self._flush_block(target)
            self._active_heading_tag = tag
            self._heading_parts.clear()
            return

        if tag == "br":
            self._current_block.append(" ")
            return

        if tag in _BLOCK_HTML_TAGS:
            target = self._article_blocks if self.article_depth > 0 else self._doc_blocks
            self._flush_block(target)
            self._is_li = tag == "li"

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in _IGNORED_HTML_TAGS:
            if self.ignore_depth > 0:
                self.ignore_depth -= 1
            return
        if self.ignore_depth > 0:
            return

        if tag == "title":
            self.in_title = False
            return

        if tag == "article":
            if self.article_depth > 0:
                self._flush_block(self._article_blocks)
                self._flush_section(for_article=True)
                self.article_depth -= 1
            return

        if tag in _HEADING_LEVELS and self._active_heading_tag == tag:
            heading_text = _clean_inline_whitespace("".join(self._heading_parts))
            self._heading_parts.clear()
            self._active_heading_tag = None
            if tag == "h1" and heading_text and not self.first_h1:
                self.first_h1 = heading_text
            if heading_text:
                level = _HEADING_LEVELS[tag]
                for_article = self.article_depth > 0
                self._flush_section(for_article=for_article)
                stack = self._article_stack if for_article else self._doc_stack
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, heading_text))
            return

        if tag in _BLOCK_HTML_TAGS:
            target = self._article_blocks if self.article_depth > 0 else self._doc_blocks
            self._flush_block(target)
            if tag == "li":
                self._is_li = False

    def handle_data(self, data: str) -> None:
        if self.ignore_depth > 0:
            return
        if self.in_title:
            self.title_parts.append(data)
            return
        if self._active_heading_tag is not None:
            self._heading_parts.append(data)
            return
        self._current_block.append(data)

    def sections(self) -> list[tuple[tuple[str, ...], str]]:
        if self.saw_article:
            self._flush_block(self._article_blocks)
            self._flush_section(for_article=True)
            if self._article_sections:
                return list(self._article_sections)
        self._flush_block(self._doc_blocks)
        self._flush_section(for_article=False)
        return list(self._doc_sections)

    def extracted_title(self) -> str:
        if self.first_h1:
            return self.first_h1
        return _clean_inline_whitespace("".join(self.title_parts))


def extract_html_title(html_text: str) -> str:
    """Extract the primary article title from HTML (`<h1>` first, then `<title>`)."""
    if not html_text or not html_text.strip():
        return ""
    parser = _ArticleHTMLParser()
    parser.feed(html_text)
    parser.close()
    return parser.extracted_title()


def chunk_html_article(
    source: SourceMetadata,
    html_text: str,
    *,
    max_chunk_chars: int = 650,
    overlap_chars: int = 0,
) -> tuple[KnowledgeChunk, ...]:
    """Parse an HTML article and emit heading-aware KnowledgeChunks."""
    _validate_chunk_params(max_chunk_chars, overlap_chars)
    if not html_text or not html_text.strip():
        return ()

    parser = _ArticleHTMLParser()
    parser.feed(html_text)
    parser.close()
    sections = parser.sections()
    return _chunks_from_sections(
        source,
        sections,
        max_chunk_chars=max_chunk_chars,
        overlap_chars=overlap_chars,
    )


def ingest_vitanusa_articles(
    articles_dir: str | Path,
    *,
    max_chunk_chars: int = 650,
    base_url_prefix: str = "",
) -> tuple[KnowledgeChunk, ...]:
    """Ingest curated static HTML articles into verified, deduplicated KnowledgeChunks."""
    _validate_chunk_params(max_chunk_chars, 0)
    root = Path(articles_dir)
    if not root.exists() or not root.is_dir():
        return ()

    all_chunks: list[KnowledgeChunk] = []
    prefix = base_url_prefix.rstrip("/")
    for html_path in sorted(root.glob("*.html")):
        if html_path.name in SKIP_ARTICLE_FILES:
            continue
        html_text = html_path.read_text(encoding="utf-8")
        title = extract_html_title(html_text) or html_path.stem.replace("-", " ").title()
        slug = html_path.stem
        slug_words = tuple(part for part in re.split(r"[^a-z0-9]+", slug.lower()) if len(part) >= 2)
        source = SourceMetadata(
            source_id=_normalize_source_id(f"article.{slug}"),
            title=title,
            author_or_org="Tim Edukasi VitaNusa AI",
            category="health_education",
            language="id",
            source_url=f"{prefix}/{html_path.name}" if prefix else "",
            local_path=f"articles/{html_path.name}",
            license="internal",
            verification_status="verified",
            verified_by="Kurasi Editorial VitaNusa AI",
            content_sha256=compute_content_sha256(html_text),
            tags=("artikel", "edukasi", slug, *slug_words),
        )
        all_chunks.extend(chunk_html_article(source, html_text, max_chunk_chars=max_chunk_chars))

    if not all_chunks:
        return ()
    return deduplicate_chunks(all_chunks).kept


__all__ = [
    "SKIP_ARTICLE_FILES",
    "chunk_html_article",
    "chunk_markdown",
    "extract_html_title",
    "ingest_vitanusa_articles",
]
