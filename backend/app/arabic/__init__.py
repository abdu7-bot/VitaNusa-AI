"""VitaNusa Arabic Verification Engine package (P5: T050+)."""

from .dictionary import (
    LEXICON_SOURCE_ID,
    ArabicLexiconEntry,
    lookup_arabic_dictionary,
)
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
from .morphology import (
    SharfClaimCheck,
    SharfVerificationResult,
    verify_verse_sharf,
    verify_word_sharf_claim,
)
from .normalizer import (
    ARABIC_DIACRITICS_RE,
    TATWEEL,
    ArabicNormalizationResult,
    normalize_arabic_script,
)
from .pipeline import (
    ArabicVerificationPipelineResult,
    run_arabic_verification_pipeline,
)
from .semantics import (
    SemanticVerificationResult,
    verify_contextual_semantics,
)
from .syntax import (
    CASE_ROLE_LABELS_ID,
    NahwuClaimCheck,
    NahwuWordRole,
    normalize_nahwu_case,
    verify_case_claim,
    verify_verse_nahwu,
)
from .tokenizer import ArabicToken, tokenize_arabic

__all__ = [
    "ARABIC_DIACRITICS_RE",
    "ArabicLexiconEntry",
    "ArabicNormalizationResult",
    "ArabicToken",
    "ArabicVerificationPipelineResult",
    "CASE_ROLE_LABELS_ID",
    "ExactArabicVerificationResult",
    "LEXICON_SOURCE_ID",
    "LemmaRootAnalysis",
    "NahwuClaimCheck",
    "NahwuWordRole",
    "SemanticVerificationResult",
    "SharfClaimCheck",
    "SharfVerificationResult",
    "TATWEEL",
    "VALID_MATCH_LEVELS",
    "analyze_verse_lemmas_and_roots",
    "lookup_arabic_dictionary",
    "lookup_word_lemma_root",
    "normalize_arabic_script",
    "normalize_nahwu_case",
    "run_arabic_verification_pipeline",
    "tokenize_arabic",
    "verify_against_quran_corpus",
    "verify_case_claim",
    "verify_contextual_semantics",
    "verify_exact_arabic_text",
    "verify_verse_nahwu",
    "verify_verse_sharf",
    "verify_word_sharf_claim",
]
