"""Deterministic verified Islamic evidence retriever for `/ask` (M1)."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from ..llm.guard import AllowedDalilBundle
from ..policy_engine import PolicyDecision
from ..schemas import IslamicEvidence, IslamicVerseEvidence
from .corpus import (
    CorpusIntegrityError,
    CorpusUnavailableError,
    IslamicCorpus,
    VerifiedVerse,
)
from .verifier import (
    MERGED_REFERENCE_PATTERN,
    VerseAtomicityError,
    validate_verse_key,
)

DEFAULT_CORPUS_DIR = Path(__file__).resolve().parents[2] / "data" / "islamic"

_EXPLICIT_QURAN_REF_PATTERN = re.compile(
    r"\b(?:q\.?\s*s\.?|surah|surat)\s*(?:[a-z][a-z'\-\s]{0,30}?)?(\d{1,3})\s*:\s*(\d{1,3})\b",
    re.IGNORECASE,
)
_QURAN_HINT_PATTERN = re.compile(
    r"\b(?:q\.?\s*s\.?|surah|surat|ayat|al-?qur'?an|quran)\b",
    re.IGNORECASE,
)
_BARE_VERSE_REF_PATTERN = re.compile(r"\b(\d{1,3})\s*:\s*(\d{1,3})\b")
_EXPLICIT_DALIL_REQUEST_PATTERN = re.compile(
    r"\b(?:"
    r"tunjukkan\s+ayat|tampilkan\s+ayat|isi\s+qs|bunyi\s+ayat|"
    r"hadits\s+tentang|hadis\s+tentang|"
    r"dalil\s+al-?qur'?an|dalil\s+quran|dalil\s+hadits|"
    r"(?:q\.?\s*s\.?|surah|surat)\s*(?:[a-z][a-z'\-\s]{0,30}?)?\d{1,3}\s*:\s*\d{1,3}"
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


def is_explicit_dalil_query(question: str) -> bool:
    """Return whether the question explicitly asks for a Qur'anic verse or Hadith dalil."""

    if not isinstance(question, str) or not question.strip():
        return False
    if extract_verse_references(question):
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

    if not verse_keys and not explicit_dalil:
        return IslamicRetrievalResult(
            evidence=None,
            allowed_bundle=AllowedDalilBundle(),
            replace_answer=False,
        )

    target_dir = corpus_dir or get_islamic_corpus_dir()
    try:
        with IslamicCorpus.open(target_dir) as corpus:
            if not verse_keys:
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

            fetched = corpus.get_verses_distinct(verse_keys, lang="id")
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
            replace_answer=bool(verse_keys or explicit_dalil),
        )

    found_verses: list[IslamicVerseEvidence] = []
    missing_refs: list[str] = []
    allowed_refs: list[str] = []
    allowed_arabic: list[str] = []

    for key in verse_keys:
        verse = fetched.get(key)
        ref = f"{key[0]}:{key[1]}"
        if verse is None:
            missing_refs.append(ref)
            continue
        found_verses.append(_verse_to_schema(verse))
        allowed_refs.append(ref)
        allowed_arabic.append(verse.text_uthmani)

    notes: list[str] = []
    if MERGED_REFERENCE_PATTERN.search(question):
        notes.append(
            "Ayat ditampilkan secara atomik satu per satu dan tidak pernah digabungkan."
        )
    if missing_refs:
        notes.append(
            "Rujukan berikut belum tersedia pada korpus terverifikasi: "
            + ", ".join(f"QS {ref}" for ref in missing_refs)
            + "."
        )

    if found_verses:
        return IslamicRetrievalResult(
            evidence=IslamicEvidence(
                status="verified_match",
                verses=found_verses,
                uncertaintyNote=" ".join(notes) if notes else None,
            ),
            allowed_bundle=AllowedDalilBundle(
                verse_refs=allowed_refs,
                arabic_texts=allowed_arabic,
            ),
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
