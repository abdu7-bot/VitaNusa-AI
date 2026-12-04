"""Strict separation between primary Arabic script and translated text layers (T042)."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
import unicodedata

from .corpus import VerifiedHadith, VerifiedVerse
from .verifier import ARABIC_SCRIPT_PATTERN, FORBIDDEN_CONTROL_CODEPOINTS

_LATIN_LETTER_RE = re.compile(r"[A-Za-z\u00C0-\u024F\u1E00-\u1EFF]")
_HTML_TAG_RE = re.compile(r"<[a-zA-Z!/][^>]*>")


class TextSeparationError(ValueError):
    """Raised when Arabic primary text and translation layers are mixed or mislabeled."""


@dataclass(frozen=True, slots=True)
class ArabicPrimaryLayer:
    """Immutable primary Arabic text (Quran ayah or Hadith matan)."""

    script_type: str
    arabic_text: str
    source_id: str
    sha256: str
    reference_key: str


@dataclass(frozen=True, slots=True)
class TranslationLayer:
    """Immutable explanatory translation layer; never equivalent to primary revelation."""

    lang: str
    translator_id: str
    translation_text: str
    source_id: str
    footnote: str | None = None
    is_primary_revelation: bool = False

    def __post_init__(self) -> None:
        if self.is_primary_revelation:
            raise TextSeparationError(
                "TranslationLayer must keep is_primary_revelation=False"
            )
        if not self.translation_text or not self.translation_text.strip():
            raise TextSeparationError("TranslationLayer translation_text cannot be empty")


@dataclass(frozen=True, slots=True)
class SeparatedVersePayload:
    """Strict two-layer payload separating primary Quranic Arabic from translations."""

    reference_key: str
    surah_name_arabic: str
    surah_name_latin: str
    primary_arabic: ArabicPrimaryLayer
    translations: tuple[TranslationLayer, ...]


@dataclass(frozen=True, slots=True)
class SeparatedHadithPayload:
    """Strict two-layer payload separating primary Hadith matan from Indonesian translation."""

    hadith_id: str
    collection: str
    hadith_number: str
    grade: str
    grader_source: str
    primary_arabic: ArabicPrimaryLayer
    translation: TranslationLayer
    sanad_summary: str | None = None


def _reject_control_chars(text: str, label: str) -> str:
    if not isinstance(text, str):
        raise TextSeparationError(f"{label} must be a string")
    for ch in text:
        if ord(ch) in FORBIDDEN_CONTROL_CODEPOINTS:
            raise TextSeparationError(
                f"forbidden control code point U+{ord(ch):04X} in {label}"
            )
    cleaned = unicodedata.normalize("NFC", text).strip()
    if not cleaned:
        raise TextSeparationError(f"{label} must not be empty")
    return cleaned


def assert_strict_script_separation(arabic_text: str, translation_text: str) -> None:
    """Verify Arabic primary text and non-Arabic translation remain strictly separated."""
    arabic_clean = _reject_control_chars(arabic_text, "arabic_text")
    translation_clean = _reject_control_chars(translation_text, "translation_text")

    if not ARABIC_SCRIPT_PATTERN.search(arabic_clean):
        raise TextSeparationError("arabic_text must contain Arabic script characters")
    if _LATIN_LETTER_RE.search(arabic_clean):
        raise TextSeparationError(
            "arabic_text must not mix Latin letters, transliteration, or translations"
        )
    if _HTML_TAG_RE.search(arabic_clean):
        raise TextSeparationError("arabic_text must not contain HTML tags")

    if not _LATIN_LETTER_RE.search(translation_clean):
        raise TextSeparationError(
            "translation_text must contain translated Latin text rather than raw Arabic alone"
        )


def separate_verse_layers(verse: VerifiedVerse) -> SeparatedVersePayload:
    """Build strictly separated primary Arabic and translation layers from VerifiedVerse."""
    if not verse.translations:
        raise TextSeparationError(
            f"Verse {verse.surah_number}:{verse.ayah_number} has no translation to separate"
        )

    arabic_clean = _reject_control_chars(verse.text_uthmani, "verse.text_uthmani")
    ref_key = f"{verse.surah_number}:{verse.ayah_number}"
    translations: list[TranslationLayer] = []
    for item in verse.translations:
        assert_strict_script_separation(arabic_clean, item.translation_text)
        translations.append(
            TranslationLayer(
                lang=item.lang,
                translator_id=item.translator_id,
                translation_text=item.translation_text.strip(),
                source_id=item.source_id,
                footnote=item.footnote,
                is_primary_revelation=False,
            )
        )

    return SeparatedVersePayload(
        reference_key=ref_key,
        surah_name_arabic=verse.surah_name_arabic,
        surah_name_latin=verse.surah_name_latin,
        primary_arabic=ArabicPrimaryLayer(
            script_type="uthmani",
            arabic_text=arabic_clean,
            source_id=verse.verse_source_id,
            sha256=verse.verse_sha256,
            reference_key=ref_key,
        ),
        translations=tuple(translations),
    )


def separate_hadith_layers(hadith: VerifiedHadith) -> SeparatedHadithPayload:
    """Build strictly separated Arabic matan and Indonesian translation from VerifiedHadith."""
    assert_strict_script_separation(hadith.matan_arabic, hadith.translation_id)
    arabic_clean = _reject_control_chars(hadith.matan_arabic, "hadith.matan_arabic")
    digest = hashlib.sha256(arabic_clean.encode("utf-8")).hexdigest()
    ref_key = f"{hadith.collection}:{hadith.hadith_number}"
    return SeparatedHadithPayload(
        hadith_id=hadith.hadith_id,
        collection=hadith.collection,
        hadith_number=hadith.hadith_number,
        grade=hadith.grade,
        grader_source=hadith.grader_source,
        primary_arabic=ArabicPrimaryLayer(
            script_type="hadith_matan",
            arabic_text=arabic_clean,
            source_id=hadith.source_id,
            sha256=digest,
            reference_key=ref_key,
        ),
        translation=TranslationLayer(
            lang="id",
            translator_id=hadith.source_id,
            translation_text=hadith.translation_id.strip(),
            source_id=hadith.source_id,
            is_primary_revelation=False,
        ),
        sanad_summary=hadith.sanad_summary,
    )


def format_separated_verse_markdown(payload: SeparatedVersePayload) -> str:
    """Render separated Arabic primary text and translation with explicit non-revelation framing."""
    lines = [
        f"### QS. {payload.surah_name_latin} ({payload.reference_key})",
        "",
        "**Teks Arab (Sumber Primer)**",
        f"> {payload.primary_arabic.arabic_text}",
        "",
        "**Terjemahan (Bukan Teks Wahyu Asli)**",
    ]
    for item in payload.translations:
        lines.append(
            f"- [{item.lang} | {item.translator_id}] {item.translation_text}"
        )
    return "\n".join(lines)


__all__ = [
    "ArabicPrimaryLayer",
    "SeparatedHadithPayload",
    "SeparatedVersePayload",
    "TextSeparationError",
    "TranslationLayer",
    "assert_strict_script_separation",
    "format_separated_verse_markdown",
    "separate_hadith_layers",
    "separate_verse_layers",
]
