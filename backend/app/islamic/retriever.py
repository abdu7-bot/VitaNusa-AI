"""Deterministic verified Islamic evidence retriever for `/ask` (M1)."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from ..llm.guard import AllowedDalilBundle
from ..policy_engine import PolicyDecision
from ..schemas import (
    IslamicEvidence,
    IslamicHadithEvidence,
    IslamicScholarlyNote,
    IslamicVerseEvidence,
)
from .corpus import (
    CorpusIntegrityError,
    CorpusUnavailableError,
    IslamicCorpus,
    VerifiedHadith,
    VerifiedTafsirEntry,
    VerifiedVerse,
)
from .verifier import (
    MERGED_REFERENCE_PATTERN,
    VerseAtomicityError,
    validate_verse_key,
)

DEFAULT_CORPUS_DIR = Path(__file__).resolve().parents[2] / "data" / "islamic"

HADITH_COLLECTION_ALIASES: dict[str, str] = {
    "bukhari": "bukhari",
    "al-bukhari": "bukhari",
    "muslim": "muslim",
    "abudawud": "abudawud",
    "abu dawud": "abudawud",
    "abi dawud": "abudawud",
    "abu daud": "abudawud",
    "abi daud": "abudawud",
    "tirmidhi": "tirmidhi",
    "tirmidzi": "tirmidhi",
    "at-tirmidzi": "tirmidhi",
    "at-tirmidhi": "tirmidhi",
    "turmudzi": "tirmidhi",
    "nasai": "nasai",
    "nasa'i": "nasai",
    "an-nasai": "nasai",
    "an-nasa'i": "nasai",
    "ibnmajah": "ibnmajah",
    "ibn majah": "ibnmajah",
    "ibnu majah": "ibnmajah",
}

HADITH_DISPLAY_ALIASES: dict[str, tuple[str, ...]] = {
    "bukhari": ("hr. bukhari", "hr bukhari", "shahih bukhari", "sahih bukhari", "bukhari"),
    "muslim": ("hr. muslim", "hr muslim", "shahih muslim", "sahih muslim", "muslim"),
    "abudawud": (
        "hr. abu dawud",
        "hr abu dawud",
        "hr. abi dawud",
        "sunan abu dawud",
        "sunan abi dawud",
        "hr. abudawud",
        "abudawud",
        "abu dawud",
    ),
    "tirmidhi": (
        "hr. tirmidzi",
        "hr tirmidzi",
        "hr. at-tirmidzi",
        "hr. tirmidhi",
        "jami at-tirmidzi",
        "tirmidzi",
        "tirmidhi",
    ),
    "nasai": (
        "hr. nasai",
        "hr. nasa'i",
        "hr. an-nasa'i",
        "hr. an-nasai",
        "sunan an-nasa'i",
        "sunan an-nasai",
        "sunan nasai",
        "nasai",
    ),
    "ibnmajah": (
        "hr. ibnu majah",
        "hr ibnu majah",
        "hr. ibn majah",
        "sunan ibnu majah",
        "sunan ibn majah",
        "hr. ibnmajah",
        "ibnmajah",
        "ibnu majah",
    ),
}


def normalize_hadith_collection(raw: str | None) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = re.sub(r"\s+", " ", raw.strip().lower())
    if not cleaned:
        return None
    return HADITH_COLLECTION_ALIASES.get(cleaned, cleaned)


_HADITH_COL_GROUP = (
    r"(?:"
    r"(?:al-?)?bukhari|muslim|"
    r"(?:abu|abi)\s+da[uw]ud|abudawud|"
    r"(?:at-?)?tirmid[hz]i|turmudzi|"
    r"(?:an-?)?nasa'?i|"
    r"ibn[u]?\s+majah|ibnmajah"
    r")"
)

_EXPLICIT_QURAN_REF_PATTERN = re.compile(
    r"\b(?:q\.?\s*s\.?|surah|surat)\s*(?:[a-z][a-z'\-\s]{0,30}?)?\(?\s*(\d{1,3})\s*\)?\s*:\s*(\d{1,3})\b",
    re.IGNORECASE,
)
_EXPLICIT_HADITH_REF_PATTERN = re.compile(
    rf"\b(?:h\.?\s*r\.?\s*|sha?hih\s+|sahih\s+|sunan\s+|jami'?\s+|hadit?s\s+)({_HADITH_COL_GROUP})\b\s*(?:no\.?|nomor|#|:)?\s*(\d{{1,5}})\b",
    re.IGNORECASE,
)
_QURAN_HINT_PATTERN = re.compile(
    r"\b(?:q\.?\s*s\.?|surah|surat|ayat|al-?qur'?an|quran)\b",
    re.IGNORECASE,
)
_BARE_VERSE_REF_PATTERN = re.compile(r"\b(\d{1,3})\s*:\s*(\d{1,3})\b")
_HADITH_TOPIC_QUERY_PATTERN = re.compile(
    r"\bhadit?s\s+tentang\s+([^\n?!.]+)",
    re.IGNORECASE,
)
_QURAN_TOPIC_QUERY_PATTERN = re.compile(
    r"\b(?:ayat|dalil\s+(?:al-?)?qur'?an)\s+tentang\s+([^\n?!.]+)",
    re.IGNORECASE,
)
_EXPLICIT_DALIL_REQUEST_PATTERN = re.compile(
    rf"\b(?:"
    r"tunjukkan\s+ayat|tampilkan\s+ayat|isi\s+qs|bunyi\s+ayat|"
    r"hadits\s+tentang|hadis\s+tentang|"
    r"ayat\s+tentang|dalil\s+(?:al-?)?qur'?an\s+tentang|"
    r"dalil\s+al-?qur'?an|dalil\s+quran|dalil\s+hadits|"
    r"(?:q\.?\s*s\.?|surah|surat)\s*(?:[a-z][a-z'\-\s]{0,30}?)?\d{1,3}\s*:\s*\d{1,3}|"
    rf"(?:h\.?\s*r\.?\s*|sha?hih\s+|sahih\s+|sunan\s+|jami'?\s+|hadit?s\s+){_HADITH_COL_GROUP}\b\s*(?:no\.?|nomor|#|:)?\s*\d{{1,5}}"
    r")\b",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class IslamicRetrievalResult:
    evidence: IslamicEvidence | None
    allowed_bundle: AllowedDalilBundle
    replace_answer: bool = False


def get_islamic_corpus_dir() -> Path:
    configured = os.getenv("VITANUSA_ISLAMIC_CORPUS_DIR", "").strip()
    if configured:
        return Path(configured)
    return DEFAULT_CORPUS_DIR


def extract_verse_references(question: str) -> tuple[tuple[int, int], ...]:
    """Extract distinct validated (surah, ayah) references from a question."""

    if not isinstance(question, str) or not question.strip():
        return ()

    candidates: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()

    def _add_candidate(raw_surah: str, raw_ayah: str) -> None:
        try:
            key = validate_verse_key(int(raw_surah), int(raw_ayah))
        except (ValueError, VerseAtomicityError):
            return
        if key not in seen:
            seen.add(key)
            candidates.append(key)

    for match in _EXPLICIT_QURAN_REF_PATTERN.finditer(question):
        _add_candidate(match.group(1), match.group(2))

    if _QURAN_HINT_PATTERN.search(question):
        for match in _BARE_VERSE_REF_PATTERN.finditer(question):
            _add_candidate(match.group(1), match.group(2))

    return tuple(candidates)


def extract_hadith_references(question: str) -> tuple[tuple[str, str], ...]:
    """Extract distinct (collection, hadith_number) references from a question."""

    if not isinstance(question, str) or not question.strip():
        return ()

    results: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for match in _EXPLICIT_HADITH_REF_PATTERN.finditer(question):
        col = normalize_hadith_collection(match.group(1))
        if not col:
            continue
        num = str(int(match.group(2)))
        key = (col, num)
        if key not in seen:
            seen.add(key)
            results.append(key)
    return tuple(results)


def is_explicit_dalil_query(question: str) -> bool:
    """Return whether the question explicitly asks for a Qur'anic verse or Hadith dalil."""

    if not isinstance(question, str) or not question.strip():
        return False
    if extract_verse_references(question) or extract_hadith_references(question):
        return True
    return bool(_EXPLICIT_DALIL_REQUEST_PATTERN.search(question))


def _verse_to_schema(verse: VerifiedVerse) -> IslamicVerseEvidence:
    translation_id: str | None = None
    source_parts = [verse.verse_source_id]
    if verse.translations:
        primary = verse.translations[0]
        translation_id = primary.translation_text
        if primary.source_id not in source_parts:
            source_parts.append(primary.source_id)

    return IslamicVerseEvidence(
        surahNumber=verse.surah_number,
        ayahNumber=verse.ayah_number,
        surahNameArabic=verse.surah_name_arabic,
        surahNameLatin=verse.surah_name_latin,
        surahNameId=verse.surah_name_id,
        textUthmani=verse.text_uthmani,
        translationId=translation_id,
        sourceRef=" + ".join(source_parts),
    )


def _hadith_to_schema(hadith: VerifiedHadith) -> IslamicHadithEvidence:
    return IslamicHadithEvidence(
        hadithId=hadith.hadith_id,
        collection=hadith.collection,
        hadithNumber=hadith.hadith_number,
        matanArabic=hadith.matan_arabic,
        translationId=hadith.translation_id,
        grade=hadith.grade,
        graderSource=hadith.grader_source,
        sourceRef=hadith.source_id,
    )


def _tafsir_to_schema(entry: VerifiedTafsirEntry) -> IslamicScholarlyNote:
    return IslamicScholarlyNote(
        entryType=entry.entry_type,
        title=f"{entry.book_title} ({entry.surah_number}:{entry.ayah_start})",
        scholarName=entry.scholar_name,
        summary=entry.content_text,
        sourceRef=entry.source_id,
    )


def _hadith_allowed_refs(hadith: VerifiedHadith) -> list[str]:
    col = hadith.collection.lower()
    num = hadith.hadith_number.lower()
    prefixes = HADITH_DISPLAY_ALIASES.get(col, (f"hr. {col}", f"hr {col}", col))
    return [f"{prefix} {num}" for prefix in prefixes]


def retrieve_islamic_evidence(
    question: str,
    *,
    intent: str,
    safety_level: str,
    decision: PolicyDecision | None,
    corpus_dir: Path | None = None,
) -> IslamicRetrievalResult:
    """Retrieve verified Islamic evidence deterministically while respecting policies."""

    if safety_level == "emergency" or intent == "danger_sign":
        return IslamicRetrievalResult(
            evidence=None,
            allowed_bundle=AllowedDalilBundle(),
            replace_answer=False,
        )

    verse_keys = extract_verse_references(question)
    hadith_refs = extract_hadith_references(question)
    explicit_dalil = is_explicit_dalil_query(question)

    if decision and decision.response_blocked:
        if decision.get_policy("islamic_boundary") and (
            explicit_dalil or intent == "quranic_reflection"
        ):
            return IslamicRetrievalResult(
                evidence=IslamicEvidence(
                    status="boundary_restricted",
                    uncertaintyNote=(
                        "Pertanyaan meminta keputusan hukum atau fatwa final yang berada "
                        "di luar kewenangan aplikasi."
                    ),
                ),
                allowed_bundle=AllowedDalilBundle(),
                replace_answer=False,
            )
        return IslamicRetrievalResult(
            evidence=None,
            allowed_bundle=AllowedDalilBundle(),
            replace_answer=False,
        )

    if not verse_keys and not hadith_refs and not explicit_dalil:
        return IslamicRetrievalResult(
            evidence=None,
            allowed_bundle=AllowedDalilBundle(),
            replace_answer=False,
        )

    target_dir = corpus_dir or get_islamic_corpus_dir()
    found_verses: list[IslamicVerseEvidence] = []
    found_hadiths: list[IslamicHadithEvidence] = []
    found_notes: list[IslamicScholarlyNote] = []
    missing_refs: list[str] = []
    allowed_verse_refs: list[str] = []
    allowed_hadith_tokens: list[str] = []
    allowed_arabic: list[str] = []

    try:
        with IslamicCorpus.open(target_dir) as corpus:
            if verse_keys:
                fetched = corpus.get_verses_distinct(verse_keys, lang="id")
                for key in verse_keys:
                    verse = fetched.get(key)
                    ref = f"{key[0]}:{key[1]}"
                    if verse is None:
                        missing_refs.append(f"QS {ref}")
                        continue
                    found_verses.append(_verse_to_schema(verse))
                    allowed_verse_refs.append(ref)
                    allowed_arabic.append(verse.text_uthmani)
                    for tafsir in corpus.get_tafsir(key[0], key[1]):
                        found_notes.append(_tafsir_to_schema(tafsir))

            if hadith_refs:
                for col, num in hadith_refs:
                    hadith = corpus.get_hadith(col, num)
                    if hadith is None:
                        missing_refs.append(f"HR. {col.title()} {num}")
                        continue
                    found_hadiths.append(_hadith_to_schema(hadith))
                    allowed_hadith_tokens.extend(_hadith_allowed_refs(hadith))
                    allowed_arabic.append(hadith.matan_arabic)

            if not verse_keys and not hadith_refs:
                hadith_topic_match = _HADITH_TOPIC_QUERY_PATTERN.search(question)
                quran_topic_match = _QURAN_TOPIC_QUERY_PATTERN.search(question)
                if hadith_topic_match:
                    for hadith in corpus.search_hadiths(hadith_topic_match.group(1), limit=3):
                        found_hadiths.append(_hadith_to_schema(hadith))
                        allowed_hadith_tokens.extend(_hadith_allowed_refs(hadith))
                        allowed_arabic.append(hadith.matan_arabic)
                if quran_topic_match:
                    for verse in corpus.search_translations(quran_topic_match.group(1), lang="id", limit=3):
                        found_verses.append(_verse_to_schema(verse))
                        allowed_verse_refs.append(f"{verse.surah_number}:{verse.ayah_number}")
                        allowed_arabic.append(verse.text_uthmani)
                        for tafsir in corpus.get_tafsir(verse.surah_number, verse.ayah_number):
                            found_notes.append(_tafsir_to_schema(tafsir))
    except (CorpusUnavailableError, CorpusIntegrityError):
        return IslamicRetrievalResult(
            evidence=IslamicEvidence(
                status="corpus_unavailable",
                uncertaintyNote=(
                    "Korpus Al-Qur'an dan Hadits terverifikasi lokal belum tersedia "
                    "atau gagal pemeriksaan integritas. Sistem menolak mengarang dalil."
                ),
            ),
            allowed_bundle=AllowedDalilBundle(),
            replace_answer=bool(verse_keys or hadith_refs or explicit_dalil),
        )

    notes: list[str] = []
    if MERGED_REFERENCE_PATTERN.search(question):
        notes.append(
            "Ayat ditampilkan secara atomik satu per satu dan tidak pernah digabungkan."
        )
    if missing_refs:
        notes.append(
            "Rujukan berikut belum tersedia pada korpus terverifikasi: "
            + ", ".join(missing_refs)
            + "."
        )

    if found_verses or found_hadiths:
        return IslamicRetrievalResult(
            evidence=IslamicEvidence(
                status="verified_match",
                verses=found_verses,
                hadiths=found_hadiths,
                scholarlyNotes=found_notes,
                uncertaintyNote=" ".join(notes) if notes else None,
            ),
            allowed_bundle=AllowedDalilBundle(
                verse_refs=allowed_verse_refs,
                hadith_refs=list(dict.fromkeys(allowed_hadith_tokens)),
                arabic_texts=list(dict.fromkeys(allowed_arabic)),
            ),
            replace_answer=True,
        )

    if not verse_keys and not hadith_refs:
        return IslamicRetrievalResult(
            evidence=IslamicEvidence(
                status="not_in_verified_corpus",
                uncertaintyNote=(
                    "Rujukan spesifik yang diminta belum tersedia pada korpus "
                    "terverifikasi VitaNusa AI. Sebutkan nomor surah:ayat atau "
                    "periksa rujukan ulama yang kompeten."
                ),
            ),
            allowed_bundle=AllowedDalilBundle(),
            replace_answer=True,
        )

    return IslamicRetrievalResult(
        evidence=IslamicEvidence(
            status="not_in_verified_corpus",
            uncertaintyNote=(
                "Ayat atau rujukan yang diminta belum tersedia pada korpus terverifikasi "
                "VitaNusa AI. Sistem tidak mengarang dalil."
            ),
        ),
        allowed_bundle=AllowedDalilBundle(),
        replace_answer=True,
    )
