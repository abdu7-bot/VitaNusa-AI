"""VitaNusa Arabic Verification Engine package (P5: T050+)."""

from .exact_verifier import (
    ExactArabicVerificationResult,
    VALID_MATCH_LEVELS,
    verify_against_quran_corpus,
    verify_exact_arabic_text,
)
from .lemma_root import (
    LemmaRootAnalysis,
    analyze_verse_lemmas_and_roots,
    lookup_word_lemma_root,
)
from .normalizer import (
    ARABIC_DIACRITICS_RE,
    TATWEEL,
    ArabicNormalizationResult,
    normalize_arabic_script,
)
from .tokenizer import ArabicToken, tokenize_arabic

__all__ = [
    "ARABIC_DIACRITICS_RE",
    "ArabicNormalizationResult",
    "ArabicToken",
    "ExactArabicVerificationResult",
    "LemmaRootAnalysis",
    "TATWEEL",
    "VALID_MATCH_LEVELS",
    "analyze_verse_lemmas_and_roots",
    "lookup_word_lemma_root",
    "normalize_arabic_script",
    "tokenize_arabic",
    "verify_against_quran_corpus",
    "verify_exact_arabic_text",
]
