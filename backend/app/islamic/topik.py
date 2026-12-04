"""Pusat topik ilmu pengetahuan Islam di backend (M1).

Mengelompokkan ayat Al-Qur'an dan hadits shahih/hasan terverifikasi per topik,
agar frontend dapat menampilkan pusat ilmu tanpa mengarang konten. Semua data
diambil dari korpus SQLite terverifikasi melalui IslamicCorpus.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .corpus import CorpusError, IslamicCorpus, VerifiedHadith, VerifiedVerse
from .verifier import validate_verse_key


@dataclass(frozen=True, slots=True)
class TopicDefinition:
    slug: str
    title: str
    emoji: str
    summary: str
    verse_refs: tuple[str, ...]
    hadith_query: str | None


TOPIC_REGISTRY: tuple[TopicDefinition, ...] = (
    TopicDefinition(
        slug="kesehatan",
        title="Kesehatan &amp; Tubuh",
        emoji="🩺",
        summary="Menjaga tubuh dan jiwa sebagai amanat; hindari yang merusak kesehatan.",
        verse_refs=("5:32", "2:195"),
        hadith_query="jaga kesehatan tubuh",
    ),
    TopicDefinition(
        slug="keluarga",
        title="Keluarga &amp; Nikah",
        emoji="👪",
        summary="Kasih sayang, kewajiban pasangan, dan keterikatan silaturahmi dalam keluarga.",
        verse_refs=("30:21", "4:1"),
        hadith_query="baik kepada istri keluarga",
    ),
    TopicDefinition(
        slug="lingkungan",
        title="Lingkungan &amp; Bumi",
        emoji="🌱",
        summary="Jaga bumi, hindari kerusakan di darat dan laut, manfaatkan alam secara bijak.",
        verse_refs=("30:41", "2:60"),
        hadith_query="menanam pohon lingkungan",
    ),
    TopicDefinition(
        slug="akhlak",
        title="Etika &amp; Akhlak",
        emoji="🤲",
        summary="Akhlak karimah, jujur, sabar, dan sikap terbaik dalam berinteraksi.",
        verse_refs=("49:13", "68:4"),
        hadith_query="akhlak terbaik rasulullah",
    ),
    TopicDefinition(
        slug="ibadah",
        title="Ibadah &amp; Spiritual",
        emoji="🕌",
        summary="Kekhushukan dalam ibadah, ketenangan hati dengan zikir, dan dekatnya doa.",
        verse_refs=("2:186", "13:28"),
        hadith_query="sholat ketaatan hamba",
    ),
    TopicDefinition(
        slug="muamalah",
        title="Muamalah &amp; Jual Beli",
        emoji="💰",
        summary="Transaksi jujur, jangan riba, jangan memakan harta orang lain dengan bathil.",
        verse_refs=("2:275", "4:29"),
        hadith_query="jujur berjual beli muamalah",
    ),
    TopicDefinition(
        slug="ilmu",
        title="Ilmu &amp; Pengetahuan",
        emoji="📚",
        summary="Mencari ilmu adalah fardhu, muliakan yang tahu, dan baca dalam nama Tuhan.",
        verse_refs=("96:1", "39:9"),
        hadith_query="mencari ilmu wajib setiap muslim",
    ),
    TopicDefinition(
        slug="kedamaian",
        title="Kedamaian &amp; Toleransi",
        emoji="☮️",
        summary="Kebersamaan, salam, berbuat baik, dan menjaga harmoni antar umat.",
        verse_refs=("109:6", "60:8"),
        hadith_query="salam kedamaian toleransi",
    ),
)


def list_topics() -> tuple[TopicDefinition, ...]:
    """Return all registered topic definitions in fixed order."""
    return TOPIC_REGISTRY


def find_topic(slug: str) -> TopicDefinition | None:
    """Return topic definition by slug, or None if not found."""
    for topic in TOPIC_REGISTRY:
        if topic.slug == slug:
            return topic
    return None


def _parse_verse_ref(ref: str) -> tuple[int, int] | None:
    """Parse a 'surah:ayah' string into validated integers, or None if invalid."""
    try:
        surah_str, ayah_str = str(ref).strip().split(":", 1)
        return validate_verse_key(int(surah_str), int(ayah_str))
    except (ValueError, AttributeError):
        return None


def fetch_topic_detail(
    topic: TopicDefinition,
    corpus: IslamicCorpus,
) -> dict[str, object]:
    """Fetch verified verses and hadiths for one topic from the corpus.

    Errors on individual verse/hadith items are isolated so one missing ref
    does not fail the whole topic.
    """

    verses: list[dict[str, object]] = []
    for ref in topic.verse_refs:
        parsed = _parse_verse_ref(ref)
        if parsed is None:
            continue
        try:
            verse = corpus.get_verse(parsed[0], parsed[1], lang="id")
        except CorpusError:
            continue
        if verse is None:
            continue
        translation_id = None
        if verse.translations:
            translation_id = verse.translations[0].translation_text
        verses.append(
            {
                "surahNumber": verse.surah_number,
                "ayahNumber": verse.ayah_number,
                "surahNameLatin": verse.surah_name_latin,
                "textUthmani": verse.text_uthmani,
                "translationId": translation_id,
            }
        )

    hadiths: list[dict[str, object]] = []
    if topic.hadith_query:
        try:
            found = corpus.search_hadiths(topic.hadith_query, limit=2)
        except CorpusError:
            found = ()
        for h in found:
            hadiths.append(
                {
                    "collection": h.collection,
                    "hadithNumber": h.hadith_number,
                    "matanArabic": h.matan_arabic,
                    "translationId": h.translation_id,
                    "grade": h.grade,
                    "graderSource": h.grader_source,
                }
            )

    return {"verses": verses, "hadiths": hadiths}
