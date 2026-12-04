"""Hybrid lexical (BM25) + subword TF-IDF retrieval for VitaNusa Knowledge Engine (T035)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import re
from typing import Sequence

from .chunker import ingest_vitanusa_articles
from .dedup import deduplicate_chunks
from .embeddings import OllamaEmbeddingClient, SQLiteEmbeddingCache, cosine_similarity
from .provenance import KnowledgeChunk, build_knowledge_chunk
from .schema import SOURCE_ID_PATTERN, SourceMetadata, compute_content_sha256

_WORD_RE = re.compile(r"[a-z0-9]{2,}")
_DEFAULT_ACTIVE_STATUSES = frozenset({"verified", "reviewed", "unverified"})
_VERIFICATION_RANK = {
    "verified": 3,
    "reviewed": 2,
    "unverified": 1,
    "deprecated": 0,
}
_VERIFICATION_BOOST = {
    "verified": 0.03,
    "reviewed": 0.015,
    "unverified": 0.0,
    "deprecated": -0.02,
}


def _tokenize_words(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


def _extract_char_trigrams(text: str) -> Counter[str]:
    cleaned = re.sub(r"\s+", " ", text.lower()).strip()
    if not cleaned:
        return Counter()
    if len(cleaned) < 3:
        return Counter({cleaned: 1})
    padded = f" {cleaned} "
    return Counter(padded[i : i + 3] for i in range(len(padded) - 2))


def _normalize_id(raw: str, prefix: str = "src") -> str:
    candidate = re.sub(r"[^a-z0-9._-]+", "-", raw.lower()).strip("._-")
    if not candidate or not candidate[0].isalnum():
        candidate = f"{prefix}-{candidate}" if candidate else prefix
    candidate = candidate[:96]
    if not SOURCE_ID_PATTERN.fullmatch(candidate):
        return prefix
    return candidate


@dataclass(frozen=True)
class RetrievalHit:
    """Ranked search match with breakdown of lexical and vector subscores."""

    chunk: KnowledgeChunk
    score: float
    lexical_score: float
    vector_score: float
    dense_score: float = 0.0


class HybridKnowledgeIndex:
    """In-memory hybrid BM25 + character n-gram TF-IDF index over KnowledgeChunks."""

    def __init__(
        self,
        chunks: Sequence[KnowledgeChunk],
        *,
        lexical_weight: float = 0.60,
        vector_weight: float = 0.40,
        k1: float = 1.5,
        b: float = 0.75,
        embedding_client: OllamaEmbeddingClient | None = None,
        embedding_cache: SQLiteEmbeddingCache | None = None,
        dense_weight: float = 0.25,
    ) -> None:
        self.chunks: tuple[KnowledgeChunk, ...] = tuple(chunks)
        self.lexical_weight = float(lexical_weight)
        self.vector_weight = float(vector_weight)
        self.k1 = float(k1)
        self.b = float(b)
        self.embedding_client = embedding_client
        self.embedding_cache = embedding_cache
        self.dense_weight = max(0.0, min(1.0, float(dense_weight)))

        self._doc_count = len(self.chunks)
        self._doc_word_tf: list[Counter[str]] = []
        self._doc_lengths: list[int] = []
        self._word_idf: dict[str, float] = {}
        self._avgdl = 0.0

        self._gram_idf: dict[str, float] = {}
        self._doc_gram_vectors: list[dict[str, float]] = []

        if self._doc_count > 0:
            self._build()

    @staticmethod
    def _searchable_text(chunk: KnowledgeChunk) -> str:
        sections = " ".join(chunk.provenance.section_path)
        tags = " ".join(chunk.tags)
        return f"{chunk.provenance.source_title} {sections} {chunk.text} {tags}".strip()

    def _build(self) -> None:
        word_df: Counter[str] = Counter()
        gram_df: Counter[str] = Counter()
        raw_gram_tfs: list[Counter[str]] = []

        total_words = 0
        for chunk in self.chunks:
            text = self._searchable_text(chunk)
            words = _tokenize_words(text)
            word_tf = Counter(words)
            self._doc_word_tf.append(word_tf)
            self._doc_lengths.append(len(words))
            total_words += len(words)
            for term in word_tf:
                word_df[term] += 1

            gram_tf = _extract_char_trigrams(text)
            raw_gram_tfs.append(gram_tf)
            for gram in gram_tf:
                gram_df[gram] += 1

        n = self._doc_count
        self._avgdl = (total_words / n) if n else 0.0

        for term, df in word_df.items():
            self._word_idf[term] = math.log(1.0 + (n - df + 0.5) / (df + 0.5))

        for gram, df in gram_df.items():
            self._gram_idf[gram] = math.log((n + 1.0) / (df + 1.0)) + 1.0

        for gram_tf in raw_gram_tfs:
            vec: dict[str, float] = {}
            norm_sq = 0.0
            for gram, count in gram_tf.items():
                weight = (1.0 + math.log(count)) * self._gram_idf.get(gram, 1.0)
                vec[gram] = weight
                norm_sq += weight * weight
            if norm_sq > 0.0:
                inv_norm = 1.0 / math.sqrt(norm_sq)
                vec = {g: w * inv_norm for g, w in vec.items()}
            self._doc_gram_vectors.append(vec)

    def _query_gram_vector(self, query: str) -> dict[str, float]:
        gram_tf = _extract_char_trigrams(query)
        if not gram_tf:
            return {}
        vec: dict[str, float] = {}
        norm_sq = 0.0
        for gram, count in gram_tf.items():
            if gram not in self._gram_idf:
                continue
            weight = (1.0 + math.log(count)) * self._gram_idf[gram]
            vec[gram] = weight
            norm_sq += weight * weight
        if norm_sq <= 0.0:
            return {}
        inv_norm = 1.0 / math.sqrt(norm_sq)
        return {g: w * inv_norm for g, w in vec.items()}

    def _raw_bm25(self, idx: int, query_terms: Sequence[str]) -> float:
        if not query_terms or self._avgdl <= 0.0:
            return 0.0
        tf_map = self._doc_word_tf[idx]
        dl = self._doc_lengths[idx]
        denom_norm = self.k1 * (1.0 - self.b + self.b * (dl / self._avgdl))
        total = 0.0
        for term in query_terms:
            tf = tf_map.get(term, 0)
            if tf <= 0:
                continue
            idf = self._word_idf.get(term, 0.0)
            total += idf * ((tf * (self.k1 + 1.0)) / (tf + denom_norm))
        return total

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        verification_statuses: Sequence[str] | None = None,
        tags: Sequence[str] | None = None,
        source_ids: Sequence[str] | None = None,
        min_score: float = 0.05,
    ) -> tuple[RetrievalHit, ...]:
        """Search chunks using hybrid BM25 + char-trigram cosine with metadata filtering."""
        if self._doc_count == 0 or top_k <= 0 or not query:
            return ()

        query_terms = list(dict.fromkeys(_tokenize_words(query)))
        query_vec = self._query_gram_vector(query)
        if not query_terms and not query_vec:
            return ()

        allowed_statuses = (
            frozenset(s.strip().lower() for s in verification_statuses if str(s).strip())
            if verification_statuses is not None
            else _DEFAULT_ACTIVE_STATUSES
        )
        required_tags = (
            frozenset(t.strip().lower() for t in tags if str(t).strip()) if tags else frozenset()
        )
        allowed_sources = (
            frozenset(s.strip().lower() for s in source_ids if str(s).strip())
            if source_ids
            else frozenset()
        )

        query_dense = (
            self.embedding_client.embed_text(query)
            if self.embedding_client is not None and self.embedding_client.config.enabled
            else None
        )

        candidate_indices: list[int] = []
        raw_lexical: list[float] = []
        raw_vector: list[float] = []
        raw_dense: list[float] = []
        consecutive_embed_failures = 0
        embed_circuit_open = False

        for idx, chunk in enumerate(self.chunks):
            status = chunk.provenance.verification_status
            if status not in allowed_statuses:
                continue
            if allowed_sources and chunk.provenance.source_id.lower() not in allowed_sources:
                continue
            if required_tags:
                chunk_tags = {t.lower() for t in chunk.tags}
                if not required_tags.issubset(chunk_tags):
                    continue

            lex = self._raw_bm25(idx, query_terms)
            doc_vec = self._doc_gram_vectors[idx]
            vec = sum(w * doc_vec[g] for g, w in query_vec.items() if g in doc_vec) if query_vec else 0.0
            dense = 0.0
            if query_dense is not None and self.embedding_client is not None:
                chunk_vec = (
                    self.embedding_cache.get(
                        self.embedding_client.config.model,
                        chunk.provenance.chunk_sha256,
                    )
                    if self.embedding_cache is not None
                    else None
                )
                if chunk_vec is None and not embed_circuit_open:
                    chunk_vec = self.embedding_client.embed_chunk_with_cache(
                        chunk,
                        cache=self.embedding_cache,
                    )
                    if chunk_vec is None:
                        consecutive_embed_failures += 1
                        if consecutive_embed_failures >= 2:
                            embed_circuit_open = True
                    else:
                        consecutive_embed_failures = 0
                if chunk_vec is not None:
                    dense = cosine_similarity(query_dense, chunk_vec)
            if lex <= 0.0 and vec <= 0.0 and dense <= 0.25:
                continue
            candidate_indices.append(idx)
            raw_lexical.append(lex)
            raw_vector.append(vec)
            raw_dense.append(dense)

        if not candidate_indices:
            return ()

        max_lex = max(raw_lexical) if raw_lexical else 0.0
        dense_active = query_dense is not None and any(score > 0.0 for score in raw_dense)
        hits: list[RetrievalHit] = []
        for idx, lex, vec, dense in zip(candidate_indices, raw_lexical, raw_vector, raw_dense):
            norm_lex = (lex / max_lex) if max_lex > 0.0 else 0.0
            status = self.chunks[idx].provenance.verification_status
            base_score = self.lexical_weight * norm_lex + self.vector_weight * vec
            if dense_active:
                combined = (
                    (1.0 - self.dense_weight) * base_score
                    + self.dense_weight * dense
                    + _VERIFICATION_BOOST.get(status, 0.0)
                )
            else:
                combined = base_score + _VERIFICATION_BOOST.get(status, 0.0)
            if combined < min_score:
                continue
            hits.append(
                RetrievalHit(
                    chunk=self.chunks[idx],
                    score=round(combined, 6),
                    lexical_score=round(norm_lex, 6),
                    vector_score=round(vec, 6),
                    dense_score=round(dense, 6),
                )
            )

        hits.sort(
            key=lambda hit: (
                -round(hit.score, 9),
                -_VERIFICATION_RANK.get(hit.chunk.provenance.verification_status, 0),
                hit.chunk.provenance.source_id,
                hit.chunk.provenance.chunk_index,
                hit.chunk.chunk_id,
            )
        )
        return tuple(hits[:top_k])


def build_vitanusa_knowledge_index(
    articles_dir: str | Path | None = None,
    *,
    extra_chunks: Sequence[KnowledgeChunk] = (),
) -> HybridKnowledgeIndex:
    """Build unified hybrid index from static articles, trusted evidence, and curated KB."""
    repo_root = Path(__file__).resolve().parents[3]
    resolved_articles = Path(articles_dir) if articles_dir is not None else (repo_root / "articles")

    collected: list[KnowledgeChunk] = list(ingest_vitanusa_articles(resolved_articles))

    try:
        from app.trusted_sources import EVIDENCE_REFERENCES, SOURCE_MAP
    except ImportError:
        EVIDENCE_REFERENCES = ()
        SOURCE_MAP = {}

    for ref in EVIDENCE_REFERENCES:
        src_obj = SOURCE_MAP.get(ref.source_key)
        src_name = src_obj.name if src_obj else ref.source_key.upper()
        body = f"{ref.topic}: {ref.supports} (Rujukan: {src_name} — {ref.title})"
        meta = SourceMetadata(
            source_id=_normalize_id(f"evidence.{ref.key}", prefix="evidence"),
            title=ref.title,
            author_or_org=src_name,
            category="health_education",
            language="id",
            source_url=ref.url,
            verification_status="verified",
            verified_by="Kurasi Bukti VitaNusa AI",
            content_sha256=compute_content_sha256(body),
            tags=("evidence", ref.source_key, *tuple(_tokenize_words(ref.topic))),
        )
        collected.append(
            build_knowledge_chunk(
                meta,
                body,
                section_path=(ref.topic,),
                tags=meta.tags,
            )
        )

    try:
        from app.knowledge_base import KNOWLEDGE_BASE
    except ImportError:
        KNOWLEDGE_BASE = ()

    for entry in KNOWLEDGE_BASE:
        meta = SourceMetadata(
            source_id=_normalize_id(f"kb.{entry.entry_id}", prefix="kb"),
            title=f"Catatan Terverifikasi VitaNusa: {entry.entry_id.replace('_', ' ').title()}",
            author_or_org="Tim Kurasi VitaNusa AI",
            category="health_education",
            language="id",
            verification_status="verified",
            verified_by="Tim Kurasi VitaNusa AI",
            content_sha256=compute_content_sha256(entry.verified_text),
            tags=("curated_kb", *entry.tags, *entry.intents),
        )
        collected.append(
            build_knowledge_chunk(
                meta,
                entry.verified_text,
                section_path=entry.intents,
                tags=meta.tags,
            )
        )

    if extra_chunks:
        collected.extend(extra_chunks)

    if not collected:
        return HybridKnowledgeIndex(())

    deduped = deduplicate_chunks(collected)
    return HybridKnowledgeIndex(deduped.kept)


@lru_cache(maxsize=1)
def get_default_vitanusa_index() -> HybridKnowledgeIndex:
    """Return cached process-wide HybridKnowledgeIndex over VitaNusa verified sources."""
    return build_vitanusa_knowledge_index()


__all__ = [
    "HybridKnowledgeIndex",
    "RetrievalHit",
    "build_vitanusa_knowledge_index",
    "get_default_vitanusa_index",
]
