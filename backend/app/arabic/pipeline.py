"""Unified Arabic verification pipeline combining T050-T057 with confidence & provenance (T058)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .dictionary import ArabicLexiconEntry, lookup_arabic_dictionary
from .exact_verifier import ExactArabicVerificationResult, verify_against_quran_corpus
from .lemma_root import (
    LemmaRootAnalysis,
    analyze_verse_lemmas_and_roots,
    lookup_word_lemma_root,
)
from .morphology import SharfVerificationResult, verify_verse_sharf
from .semantics import SemanticVerificationResult, verify_contextual_semantics
from .syntax import NahwuWordRole, verify_verse_nahwu
from .tokenizer import ArabicToken, tokenize_arabic

if TYPE_CHECKING:
    from app.islamic.corpus import IslamicCorpus


def _confidence_level(score: float) -> str:
    if score >= 0.85:
        return "high"
    if score >= 0.50:
        return "medium"
    return "low"


@dataclass(frozen=True, slots=True)
class ArabicVerificationPipelineResult:
    """Comprehensive verification result across script, morph, syntax, lexicon, and semantics."""

    input_text: str
    verse_key: str | None
    exact_verification: ExactArabicVerificationResult | None
    tokens: tuple[ArabicToken, ...]
    lemma_roots: tuple[LemmaRootAnalysis, ...]
    sharf: tuple[SharfVerificationResult, ...]
    nahwu: tuple[NahwuWordRole, ...]
    lexicon_hits: tuple[ArabicLexiconEntry, ...]
    semantic_checks: tuple[SemanticVerificationResult, ...]
    confidence_score: float
    confidence_level: str
    provenance_sources: tuple[str, ...]
    warnings: tuple[str, ...]
    verified: bool


def run_arabic_verification_pipeline(
    corpus: IslamicCorpus,
    *,
    text_arabic: str,
    surah_number: int | None = None,
    ayah_number: int | None = None,
    focus_term_arabic: str | None = None,
    claimed_meaning_id: str | None = None,
) -> ArabicVerificationPipelineResult:
    """Run end-to-end deterministic Arabic verification and compute confidence & provenance."""
    warnings: list[str] = []
    provenance: list[str] = []

    def _add_source(src: str | None) -> None:
        if src and src.strip() and src not in provenance:
            provenance.append(src)

    tokens = tokenize_arabic(text_arabic)
    has_verse_coords = surah_number is not None and ayah_number is not None
    verse_key = f"{surah_number}:{ayah_number}" if has_verse_coords else None

    score = 0.0
    exact_res: ExactArabicVerificationResult | None = None
    lemma_roots: tuple[LemmaRootAnalysis, ...] = ()
    sharf: tuple[SharfVerificationResult, ...] = ()
    nahwu: tuple[NahwuWordRole, ...] = ()
    semantic_checks: list[SemanticVerificationResult] = []

    if has_verse_coords:
        assert surah_number is not None and ayah_number is not None
        exact_res = verify_against_quran_corpus(corpus, surah_number, ayah_number, text_arabic)
        _add_source(exact_res.source_id)
        if exact_res.match_level == "exact_uthmani":
            score += 0.40
        elif exact_res.match_level == "diacritic_insensitive_match":
            score += 0.25
            warnings.append(
                f"Text matched verse {verse_key} only after diacritic normalization"
            )
        else:
            warnings.append(
                f"Text does not canonically match verse {verse_key} at index {exact_res.first_diff_index}"
            )

        lemma_roots = analyze_verse_lemmas_and_roots(corpus, surah_number, ayah_number)
        sharf = verify_verse_sharf(corpus, surah_number, ayah_number)
        nahwu = verify_verse_nahwu(corpus, surah_number, ayah_number)
        for item in sharf:
            _add_source(item.source_id)
        if lemma_roots and sharf and nahwu:
            score += 0.30
    else:
        word_analyses = [
            lookup_word_lemma_root(corpus, tok.surface)
            for tok in tokens
            if not tok.is_quran_stop_mark
        ]
        lemma_roots = tuple(word_analyses)
        for item in lemma_roots:
            _add_source(item.provenance_source)
        if any(item.confidence.startswith("corpus") for item in lemma_roots):
            score += 0.35
        elif lemma_roots:
            score += 0.15
            warnings.append(
                "Standalone text fell back to heuristic morphological estimation outside Quran corpus"
            )

    seen_lex_roots: set[str] = set()
    lexicon_hits: list[ArabicLexiconEntry] = []
    for item in lemma_roots:
        query_key = item.root_arabic or item.surface
        entry = lookup_arabic_dictionary(query_key, corpus=corpus)
        if entry is not None and entry.root_arabic not in seen_lex_roots:
            seen_lex_roots.add(entry.root_arabic)
            lexicon_hits.append(entry)
            _add_source(entry.source_id)

    if lexicon_hits:
        score += 0.15 if has_verse_coords else 0.25

    semantic_failed = False
    if has_verse_coords and focus_term_arabic and claimed_meaning_id:
        assert surah_number is not None and ayah_number is not None
        sem_res = verify_contextual_semantics(
            corpus,
            surah_number=surah_number,
            ayah_number=ayah_number,
            term_arabic=focus_term_arabic,
            claimed_meaning_id=claimed_meaning_id,
        )
        semantic_checks.append(sem_res)
        for src in sem_res.provenance:
            _add_source(src)
        warnings.extend(sem_res.warnings)
        if sem_res.contextual_supported:
            score += 0.15
        else:
            score -= 0.25
            semantic_failed = True
    elif exact_res is not None and exact_res.exact_match and sharf and lexicon_hits:
        score += 0.15
    elif exact_res is not None and exact_res.normalized_match and lexicon_hits:
        score += 0.10

    confidence_score = round(max(0.0, min(1.0, score)), 4)
    level = _confidence_level(confidence_score)
    verified = (
        not semantic_failed
        and (exact_res is None or exact_res.normalized_match)
        and (confidence_score >= 0.85 if has_verse_coords else confidence_score >= 0.50)
    )

    return ArabicVerificationPipelineResult(
        input_text=text_arabic,
        verse_key=verse_key,
        exact_verification=exact_res,
        tokens=tokens,
        lemma_roots=lemma_roots,
        sharf=sharf,
        nahwu=nahwu,
        lexicon_hits=tuple(lexicon_hits),
        semantic_checks=tuple(semantic_checks),
        confidence_score=confidence_score,
        confidence_level=level,
        provenance_sources=tuple(provenance),
        warnings=tuple(dict.fromkeys(warnings)),
        verified=verified,
    )


__all__ = [
    "ArabicVerificationPipelineResult",
    "run_arabic_verification_pipeline",
]
