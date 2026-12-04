"""Contextual semantic verification of Arabic terms against Quranic verse & lexicon (T057)."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TYPE_CHECKING

from .dictionary import lookup_arabic_dictionary
from .lemma_root import lookup_word_lemma_root
from .normalizer import normalize_arabic_script

if TYPE_CHECKING:
    from app.islamic.corpus import IslamicCorpus

_WORD_RE = re.compile(r"[a-z0-9]{3,}")
_STOPWORDS_ID = frozenset(
    {
        "yang",
        "dan",
        "atau",
        "dengan",
        "untuk",
        "dari",
        "pada",
        "dalam",
        "adalah",
        "sebagai",
        "itu",
        "ini",
        "bagi",
        "oleh",
        "secara",
        "maha",
    }
)


def _meaningful_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in _WORD_RE.findall(text.lower())
        if tok not in _STOPWORDS_ID
    }


@dataclass(frozen=True, slots=True)
class SemanticVerificationResult:
    """Contextual semantic verification report for an Arabic term within an ayah."""

    term_arabic: str
    root_arabic: str | None
    verse_key: str
    contextual_supported: bool
    matched_translation_excerpt: str
    lexicon_meanings: tuple[str, ...]
    warnings: tuple[str, ...]
    provenance: tuple[str, ...]


def verify_contextual_semantics(
    corpus: IslamicCorpus,
    *,
    surah_number: int,
    ayah_number: int,
    term_arabic: str,
    claimed_meaning_id: str,
) -> SemanticVerificationResult:
    """Verify whether claimed Indonesian meaning matches verse translation & root lexicon."""
    verse_key = f"{surah_number}:{ayah_number}"
    warnings: list[str] = []
    provenance: list[str] = []

    term_norm = normalize_arabic_script(term_arabic).search_key.replace(" ", "")
    verse_morph = corpus.get_verse_morphology(surah_number, ayah_number)
    matched_word = next(
        (
            w
            for w in verse_morph
            if normalize_arabic_script(w.surface_arabic).search_key.replace(" ", "") == term_norm
            or (w.lemma and normalize_arabic_script(w.lemma).search_key.replace(" ", "") == term_norm)
        ),
        None,
    )

    root_arabic: str | None = None
    if matched_word is not None:
        root_arabic = matched_word.root_arabic
        if matched_word.source_id not in provenance:
            provenance.append(matched_word.source_id)
    else:
        warnings.append(
            f"Term '{term_arabic}' not explicitly found in morphology of verse {verse_key}; falling back to general root lookup"
        )
        fallback = lookup_word_lemma_root(corpus, term_arabic)
        root_arabic = fallback.root_arabic
        if fallback.provenance_source not in provenance:
            provenance.append(fallback.provenance_source)

    lex_entry = None
    if root_arabic:
        lex_entry = lookup_arabic_dictionary(root_arabic, corpus=corpus)
    if lex_entry is None:
        lex_entry = lookup_arabic_dictionary(term_arabic, corpus=corpus)

    lexicon_meanings: tuple[str, ...] = ()
    if lex_entry is not None:
        lexicon_meanings = lex_entry.primary_meanings_id
        if lex_entry.source_id not in provenance:
            provenance.append(lex_entry.source_id)

    verse = corpus.get_verse(surah_number, ayah_number)
    translation_text = ""
    if verse is not None and verse.translations:
        translation_text = " ".join(t.translation_text for t in verse.translations).strip()
        for tr in verse.translations:
            if tr.source_id not in provenance:
                provenance.append(tr.source_id)
    else:
        warnings.append(f"Verse {verse_key} translation not found in corpus")

    claim_tokens = _meaningful_tokens(claimed_meaning_id)
    if not claim_tokens:
        warnings.append("claimed_meaning_id contains no substantive Indonesian keywords")
        return SemanticVerificationResult(
            term_arabic=normalize_arabic_script(term_arabic).nfc,
            root_arabic=root_arabic,
            verse_key=verse_key,
            contextual_supported=False,
            matched_translation_excerpt=translation_text[:200],
            lexicon_meanings=lexicon_meanings,
            warnings=tuple(warnings),
            provenance=tuple(provenance),
        )

    lex_tokens = _meaningful_tokens(" ".join(lexicon_meanings))
    trans_tokens = _meaningful_tokens(translation_text)
    supported_tokens = claim_tokens & (lex_tokens | trans_tokens)
    lex_phrase_match = any(
        meaning.lower() in claimed_meaning_id.lower() or claimed_meaning_id.lower() in meaning.lower()
        for meaning in lexicon_meanings
    )

    contextual_supported = bool(supported_tokens) or lex_phrase_match
    if not contextual_supported:
        warnings.append(
            f"Claimed meaning '{claimed_meaning_id}' for '{term_arabic}' is not supported by verse {verse_key} translation or root lexicon"
        )

    return SemanticVerificationResult(
        term_arabic=normalize_arabic_script(term_arabic).nfc,
        root_arabic=root_arabic,
        verse_key=verse_key,
        contextual_supported=contextual_supported,
        matched_translation_excerpt=translation_text[:200],
        lexicon_meanings=lexicon_meanings,
        warnings=tuple(warnings),
        provenance=tuple(provenance),
    )


__all__ = [
    "SemanticVerificationResult",
    "verify_contextual_semantics",
]
