"""VitaNusa Arabic Verification Engine package (P5: T050+)."""

from .exact_verifier import (
    ExactArabicVerificationResult,
    VALID_MATCH_LEVELS,
    verify_against_quran_corpus,
    verify_exact_arabic_text,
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
    "TATWEEL",
    "VALID_MATCH_LEVELS",
    "normalize_arabic_script",
    "tokenize_arabic",
    "verify_against_quran_corpus",
    "verify_exact_arabic_text",
]
