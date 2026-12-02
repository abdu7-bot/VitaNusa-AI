#!/usr/bin/env python3
"""Deterministic fail-closed builder for the verified M1 Islamic SQLite corpus."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.islamic import (  # noqa: E402
    FORBIDDEN_CONTROL_CODEPOINTS,
    CorpusError,
    IslamicCorpus,
    IslamicVerificationError,
    compute_file_sha256,
    compute_verse_sha256,
    verify_atomic_verse_text,
)

TANZIL_UTHMANI_URL = (
    "https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=txt-2&agree=true"
)
TANZIL_SIMPLE_CLEAN_URL = (
    "https://tanzil.net/pub/download/index.php?quranType=simple-clean&outType=txt-2&agree=true"
)
TANZIL_ID_TRANS_URL = "https://tanzil.net/trans/id.indonesian"
TANZIL_METADATA_URL = "https://tanzil.net/res/text/metadata/quran-data.xml"
QURANIC_CORPUS_COMMIT = "b5abd4d8fadd775f3329f34cbe10531fac71e391"
QURANIC_CORPUS_MORPHOLOGY_URL = (
    "https://raw.githubusercontent.com/cltk/arabic_morphology_quranic-corpus/"
    f"{QURANIC_CORPUS_COMMIT}/quranic-corpus-morphology-0.4.txt"
)
HADITH_API_COMMIT = "df57907be35291c91ad6a6691180e22ca9920784"
HADITH_CDN_BASE = (
    f"https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@{HADITH_API_COMMIT}/editions"
)
HADITH_COLLECTIONS = {
    "bukhari": {
        "ara": "ara-bukhari.min.json",
        "ind": "ind-bukhari.min.json",
        "title": "Shahih al-Bukhari (Arab & Terjemahan Indonesia)",
    },
    "muslim": {
        "ara": "ara-muslim.min.json",
        "ind": "ind-muslim.min.json",
        "title": "Shahih Muslim (Arab & Terjemahan Indonesia)",
    },
    "abudawud": {
        "ara": "ara-abudawud.min.json",
        "ind": "ind-abudawud.min.json",
        "title": "Sunan Abi Dawud (Arab & Terjemahan Indonesia)",
    },
    "tirmidhi": {
        "ara": "ara-tirmidhi.min.json",
        "ind": "ind-tirmidhi.min.json",
        "title": "Jami' at-Tirmidzi (Arab & Terjemahan Indonesia)",
    },
    "nasai": {
        "ara": "ara-nasai.min.json",
        "ind": "ind-nasai.min.json",
        "title": "Sunan an-Nasa'i (Arab & Terjemahan Indonesia)",
    },
    "ibnmajah": {
        "ara": "ara-ibnmajah.min.json",
        "ind": "ind-ibnmajah.min.json",
        "title": "Sunan Ibnu Majah (Arab & Terjemahan Indonesia)",
    },
}

REQUIRED_SURAH_COUNT = 114
REQUIRED_AYAH_COUNT = 6236
DEFAULT_OUTPUT_DIR = REPO_ROOT / "backend" / "data" / "islamic"

SOURCE_FILENAMES = {
    "uthmani": "quran-uthmani.txt",
    "simple_clean": "quran-simple-clean.txt",
    "id_trans": "id.indonesian.txt",
    "metadata": "quran-data.xml",
}
MORPHOLOGY_FILENAME = "quranic-corpus-morphology-0.4.txt"

_BUCKWALTER_TO_ARABIC: dict[str, str] = {
    "'": "\u0621",
    "|": "\u0622",
    ">": "\u0623",
    "&": "\u0624",
    "<": "\u0625",
    "}": "\u0626",
    "A": "\u0627",
    "b": "\u0628",
    "p": "\u0629",
    "t": "\u062a",
    "v": "\u062b",
    "j": "\u062c",
    "H": "\u062d",
    "x": "\u062e",
    "d": "\u062f",
    "*": "\u0630",
    "r": "\u0631",
    "z": "\u0632",
    "s": "\u0633",
    "$": "\u0634",
    "S": "\u0635",
    "D": "\u0636",
    "T": "\u0637",
    "Z": "\u0638",
    "E": "\u0639",
    "g": "\u063a",
    "_": "\u0640",
    "f": "\u0641",
    "q": "\u0642",
    "k": "\u0643",
    "l": "\u0644",
    "m": "\u0645",
    "n": "\u0646",
    "h": "\u0647",
    "w": "\u0648",
    "Y": "\u0649",
    "y": "\u064a",
    "F": "\u064b",
    "N": "\u064c",
    "K": "\u064d",
    "a": "\u064e",
    "u": "\u064f",
    "i": "\u0650",
    "~": "\u0651",
    "o": "\u0652",
    "^": "\u0653",
    "#": "\u0654",
    "`": "\u0670",
    "{": "\u0671",
    ":": "\u06dc",
    "@": "\u06df",
    '"': "\u06e0",
    "[": "\u06e2",
    ";": "\u06e3",
    ",": "\u06e5",
    ".": "\u06e6",
    "!": "\u06e8",
    "-": "\u06ea",
    "+": "\u06eb",
    "%": "\u06ec",
    "]": "\u06ed",
}
_MORPHOLOGY_LOCATION_RE = re.compile(r"^\((\d+):(\d+):(\d+):(\d+)\)$")
_SYNTAX_ROLE_TOKENS = frozenset({"NOM", "ACC", "GEN", "JUSS", "SUBJ", "IND"})

SCHEMA_SQL = """
CREATE TABLE sources_manifest (
    source_id       TEXT PRIMARY KEY,
    category        TEXT NOT NULL CHECK (category IN (
                        'quran_text', 'quran_translation', 'morphology',
                        'tafsir', 'asbabun_nuzul', 'hadith', 'scholarly_position'
                    )),
    title           TEXT NOT NULL,
    author_or_org   TEXT NOT NULL,
    edition_version TEXT NOT NULL,
    license         TEXT NOT NULL,
    license_notes   TEXT NOT NULL,
    source_url      TEXT NOT NULL,
    sha256          TEXT NOT NULL,
    verified_by     TEXT NOT NULL,
    verified_at     TEXT NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('active', 'deprecated', 'blocked'))
);

CREATE TABLE surahs (
    surah_number     INTEGER PRIMARY KEY CHECK (surah_number BETWEEN 1 AND 114),
    name_arabic      TEXT NOT NULL,
    name_latin       TEXT NOT NULL,
    name_id          TEXT NOT NULL,
    revelation_place TEXT NOT NULL CHECK (revelation_place IN ('makkiyah', 'madaniyah')),
    ayah_count       INTEGER NOT NULL CHECK (ayah_count > 0)
);

CREATE TABLE quran_verses (
    surah_number           INTEGER NOT NULL,
    ayah_number            INTEGER NOT NULL,
    text_uthmani           TEXT NOT NULL,
    text_imlaei_normalized TEXT NOT NULL,
    source_id              TEXT NOT NULL REFERENCES sources_manifest(source_id),
    verse_sha256           TEXT NOT NULL,
    PRIMARY KEY (surah_number, ayah_number),
    FOREIGN KEY (surah_number) REFERENCES surahs(surah_number)
);

CREATE TABLE quran_translations (
    surah_number     INTEGER NOT NULL,
    ayah_number      INTEGER NOT NULL,
    lang             TEXT NOT NULL,
    translator_id    TEXT NOT NULL,
    translation_text TEXT NOT NULL,
    footnote         TEXT,
    source_id        TEXT NOT NULL REFERENCES sources_manifest(source_id),
    PRIMARY KEY (surah_number, ayah_number, lang, translator_id),
    FOREIGN KEY (surah_number, ayah_number) REFERENCES quran_verses(surah_number, ayah_number)
);

CREATE TABLE quran_word_morphology (
    surah_number    INTEGER NOT NULL,
    ayah_number     INTEGER NOT NULL,
    word_position   INTEGER NOT NULL CHECK (word_position > 0),
    surface_arabic  TEXT NOT NULL,
    lemma           TEXT,
    root_arabic     TEXT,
    pos_tag         TEXT NOT NULL,
    morphology_json TEXT NOT NULL,
    syntax_role     TEXT,
    gloss_id        TEXT,
    gloss_en        TEXT,
    source_id       TEXT NOT NULL REFERENCES sources_manifest(source_id),
    PRIMARY KEY (surah_number, ayah_number, word_position),
    FOREIGN KEY (surah_number, ayah_number) REFERENCES quran_verses(surah_number, ayah_number)
);

CREATE INDEX idx_morphology_root ON quran_word_morphology(root_arabic);
CREATE INDEX idx_morphology_lemma ON quran_word_morphology(lemma);

CREATE TABLE tafsir_entries (
    entry_id      TEXT PRIMARY KEY,
    surah_number  INTEGER NOT NULL,
    ayah_start    INTEGER NOT NULL,
    ayah_end      INTEGER NOT NULL,
    book_title    TEXT NOT NULL,
    scholar_name  TEXT NOT NULL,
    entry_type    TEXT NOT NULL CHECK (entry_type IN ('tafsir', 'asbabun_nuzul', 'fawaid')),
    content_text  TEXT NOT NULL,
    lang          TEXT NOT NULL,
    source_id     TEXT NOT NULL REFERENCES sources_manifest(source_id),
    review_status TEXT NOT NULL CHECK (review_status IN ('draft', 'approved', 'rejected')),
    verified_by   TEXT,
    verified_at   TEXT,
    CHECK (ayah_end >= ayah_start),
    FOREIGN KEY (surah_number, ayah_start) REFERENCES quran_verses(surah_number, ayah_number),
    FOREIGN KEY (surah_number, ayah_end) REFERENCES quran_verses(surah_number, ayah_number)
);

CREATE TABLE hadiths (
    hadith_id      TEXT PRIMARY KEY,
    collection     TEXT NOT NULL,
    book_name      TEXT,
    hadith_number  TEXT NOT NULL,
    matan_arabic   TEXT NOT NULL,
    sanad_summary  TEXT,
    translation_id TEXT NOT NULL,
    grade          TEXT NOT NULL CHECK (grade IN ('shahih', 'hasan', 'dhaif', 'maudhu', 'unknown')),
    grader_source  TEXT NOT NULL,
    takhrij_notes  TEXT,
    source_id      TEXT NOT NULL REFERENCES sources_manifest(source_id),
    review_status  TEXT NOT NULL CHECK (review_status IN ('draft', 'approved', 'rejected')),
    verified_by    TEXT,
    verified_at    TEXT
);

CREATE TABLE scholarly_positions (
    position_id        TEXT PRIMARY KEY,
    topic_slug         TEXT NOT NULL,
    classification     TEXT NOT NULL CHECK (classification IN (
                           'ijma_documented', 'ikhtilaf', 'majority_opinion', 'single_scholar'
                       )),
    summary            TEXT NOT NULL,
    scholar_or_madhhab TEXT NOT NULL,
    citation_ref       TEXT NOT NULL,
    review_status      TEXT NOT NULL CHECK (review_status IN ('draft', 'approved', 'rejected')),
    verified_by        TEXT,
    verified_at        TEXT
);

CREATE TABLE topic_dalil_map (
    topic_slug     TEXT NOT NULL,
    target_type    TEXT NOT NULL CHECK (target_type IN ('quran', 'hadith', 'tafsir', 'scholarly_position')),
    target_ref     TEXT NOT NULL,
    relevance_note TEXT NOT NULL,
    review_status  TEXT NOT NULL CHECK (review_status IN ('draft', 'approved', 'rejected')),
    verified_by    TEXT,
    verified_at    TEXT,
    PRIMARY KEY (topic_slug, target_type, target_ref)
);

CREATE VIRTUAL TABLE quran_translations_fts USING fts5(
    surah_number UNINDEXED,
    ayah_number UNINDEXED,
    lang UNINDEXED,
    translator_id UNINDEXED,
    translation_text
);

CREATE VIRTUAL TABLE hadiths_fts USING fts5(
    hadith_id UNINDEXED,
    collection UNINDEXED,
    hadith_number UNINDEXED,
    translation_id
);
"""


class CorpusBuildError(RuntimeError):
    """Raised when source inputs or post-build verification fail."""


@dataclass(frozen=True, slots=True)
class SurahMetadata:
    surah_number: int
    name_arabic: str
    name_latin: str
    name_id: str
    revelation_place: str
    ayah_count: int


def _reject_forbidden_controls(text: str, *, context: str) -> str:
    for ch in text:
        code_point = ord(ch)
        if code_point in FORBIDDEN_CONTROL_CODEPOINTS:
            raise CorpusBuildError(
                f"forbidden control code point U+{code_point:04X} in {context}"
            )
    return text


def parse_surah_metadata(xml_bytes: bytes, *, allow_partial: bool = False) -> list[SurahMetadata]:
    """Parse Tanzil quran-data.xml metadata safely and enforce strict surah/ayah counts."""

    try:
        xml_text = xml_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CorpusBuildError("metadata XML must be valid UTF-8") from exc

    upper_xml = xml_text.upper()
    if "<!DOCTYPE" in upper_xml or "<!ENTITY" in upper_xml:
        raise CorpusBuildError("metadata XML must not declare DOCTYPE or ENTITY")

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise CorpusBuildError("failed to parse metadata XML") from exc

    suras_elem = root.find("suras")
    if suras_elem is None:
        raise CorpusBuildError("metadata XML is missing <suras> element")

    surahs: list[SurahMetadata] = []
    seen_numbers: set[int] = set()
    for elem in suras_elem.findall("sura"):
        try:
            surah_number = int(elem.attrib["index"])
            ayah_count = int(elem.attrib["ayas"])
        except (KeyError, ValueError) as exc:
            raise CorpusBuildError("invalid <sura> index or ayas attribute") from exc

        if not 1 <= surah_number <= REQUIRED_SURAH_COUNT or ayah_count <= 0:
            raise CorpusBuildError(
                f"out-of-range surah metadata ({surah_number}, ayas={ayah_count})"
            )
        if surah_number in seen_numbers:
            raise CorpusBuildError(f"duplicate surah index in metadata: {surah_number}")
        seen_numbers.add(surah_number)

        raw_type = elem.attrib.get("type", "").strip().lower()
        if raw_type in {"meccan", "makkiyah"}:
            revelation_place = "makkiyah"
        elif raw_type in {"medinan", "madaniyah"}:
            revelation_place = "madaniyah"
        else:
            raise CorpusBuildError(f"unsupported revelation type for surah {surah_number}: {raw_type!r}")

        name_arabic = _reject_forbidden_controls(
            elem.attrib.get("name", "").strip(),
            context=f"surah {surah_number} name",
        )
        name_latin = _reject_forbidden_controls(
            elem.attrib.get("tname", "").strip(),
            context=f"surah {surah_number} tname",
        )
        name_id = _reject_forbidden_controls(
            (elem.attrib.get("idname") or elem.attrib.get("ename") or name_latin).strip(),
            context=f"surah {surah_number} name_id",
        )
        if not name_arabic or not name_latin or not name_id:
            raise CorpusBuildError(f"missing surah names for surah {surah_number}")

        surahs.append(
            SurahMetadata(
                surah_number=surah_number,
                name_arabic=name_arabic,
                name_latin=name_latin,
                name_id=name_id,
                revelation_place=revelation_place,
                ayah_count=ayah_count,
            )
        )

    surahs.sort(key=lambda item: item.surah_number)
    total_ayahs = sum(item.ayah_count for item in surahs)
    if not allow_partial:
        if len(surahs) != REQUIRED_SURAH_COUNT:
            raise CorpusBuildError(
                f"strict mode requires {REQUIRED_SURAH_COUNT} surahs, found {len(surahs)}"
            )
        if total_ayahs != REQUIRED_AYAH_COUNT:
            raise CorpusBuildError(
                f"strict mode requires {REQUIRED_AYAH_COUNT} ayahs, found {total_ayahs}"
            )
    elif not surahs:
        raise CorpusBuildError("metadata XML contains zero surahs")

    return surahs


def parse_pipe_verses(raw_bytes: bytes, *, label: str) -> dict[tuple[int, int], str]:
    """Parse Tanzil pipe-delimited `surah|ayah|text` files fail-closed."""

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CorpusBuildError(f"{label} must be valid UTF-8") from exc

    verses: dict[tuple[int, int], str] = {}
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = raw_line.split("|", 2)
        if len(parts) != 3:
            raise CorpusBuildError(f"{label}:{line_no} malformed line (expected 3 pipe fields)")
        surah_str, ayah_str, body = parts
        surah_clean = surah_str.strip()
        ayah_clean = ayah_str.strip()
        if not (surah_clean.isascii() and surah_clean.isdigit() and ayah_clean.isascii() and ayah_clean.isdigit()):
            raise CorpusBuildError(f"{label}:{line_no} non-numeric surah/ayah key")
        key = (int(surah_clean), int(ayah_clean))
        if key in verses:
            raise CorpusBuildError(f"{label}:{line_no} duplicate verse key {key[0]}:{key[1]}")
        cleaned = _reject_forbidden_controls(body.strip(), context=f"{label} {key[0]}:{key[1]}")
        if not cleaned:
            raise CorpusBuildError(f"{label}:{line_no} empty text for {key[0]}:{key[1]}")
        verses[key] = cleaned

    if not verses:
        raise CorpusBuildError(f"{label} contains zero verse entries")
    return verses


def buckwalter_to_arabic(text: str) -> str:
    """Decode Quranic Arabic Corpus Buckwalter transliteration into Arabic Unicode."""

    return "".join(_BUCKWALTER_TO_ARABIC.get(ch, ch) for ch in text)


def parse_morphology_file(
    raw_bytes: bytes,
    *,
    valid_verse_keys: set[tuple[int, int]] | None = None,
) -> list[tuple[int, int, int, str, str | None, str | None, str, str, str | None]]:
    """Parse Quranic Arabic Corpus v0.4 morphology TSV aggregated by word."""

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CorpusBuildError("morphology file must be valid UTF-8") from exc

    grouped: dict[tuple[int, int, int], list[tuple[int, str, str, list[str]]]] = {}
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("LOCATION\t"):
            continue
        parts = raw_line.rstrip("\r\n").split("\t")
        if len(parts) < 4:
            raise CorpusBuildError(
                f"morphology:{line_no} malformed row (expected 4 tab-separated columns)"
            )
        loc_raw, form_bw, tag, features_raw = parts[0].strip(), parts[1].strip(), parts[2].strip(), parts[3].strip()
        loc_match = _MORPHOLOGY_LOCATION_RE.match(loc_raw)
        if loc_match is None:
            raise CorpusBuildError(f"morphology:{line_no} invalid LOCATION {loc_raw!r}")
        surah = int(loc_match.group(1))
        ayah = int(loc_match.group(2))
        word_pos = int(loc_match.group(3))
        seg_num = int(loc_match.group(4))
        if valid_verse_keys is not None and (surah, ayah) not in valid_verse_keys:
            continue
        features = [feat for feat in features_raw.split("|") if feat]
        grouped.setdefault((surah, ayah, word_pos), []).append(
            (seg_num, form_bw, tag, features)
        )

    rows: list[tuple[int, int, int, str, str | None, str | None, str, str, str | None]] = []
    for (surah, ayah, word_pos) in sorted(grouped):
        segments = sorted(grouped[(surah, ayah, word_pos)], key=lambda item: item[0])
        surface_bw = "".join(seg[1] for seg in segments)
        surface_arabic = _reject_forbidden_controls(
            buckwalter_to_arabic(surface_bw),
            context=f"morphology {surah}:{ayah}:{word_pos}",
        )
        root_bw: str | None = None
        lemma_bw: str | None = None
        stem_pos: str | None = None
        syntax_tokens: list[str] = []
        seg_records: list[dict[str, object]] = []

        for seg_num, form_bw, seg_tag, features in segments:
            is_stem = "STEM" in features
            if is_stem and stem_pos is None:
                stem_pos = seg_tag
            for feat in features:
                if feat.startswith("POS:") and (is_stem or stem_pos is None):
                    stem_pos = feat[4:]
                elif feat.startswith("LEM:") and (is_stem or lemma_bw is None):
                    lemma_bw = feat[4:]
                elif feat.startswith("ROOT:") and (is_stem or root_bw is None):
                    root_bw = feat[5:]
                elif feat in _SYNTAX_ROLE_TOKENS and feat not in syntax_tokens:
                    syntax_tokens.append(feat)
            seg_records.append(
                {
                    "segment": seg_num,
                    "form_buckwalter": form_bw,
                    "form_arabic": buckwalter_to_arabic(form_bw),
                    "tag": seg_tag,
                    "features": features,
                }
            )

        pos_tag = stem_pos or segments[0][2]
        lemma_arabic = (
            _reject_forbidden_controls(
                buckwalter_to_arabic(lemma_bw),
                context=f"morphology lemma {surah}:{ayah}:{word_pos}",
            )
            if lemma_bw
            else None
        )
        root_arabic = (
            _reject_forbidden_controls(
                buckwalter_to_arabic(root_bw),
                context=f"morphology root {surah}:{ayah}:{word_pos}",
            )
            if root_bw
            else None
        )
        syntax_role = "/".join(syntax_tokens) if syntax_tokens else None
        morphology_json = json.dumps(
            {
                "segments": seg_records,
                "root_buckwalter": root_bw,
                "lemma_buckwalter": lemma_bw,
            },
            ensure_ascii=False,
        )
        rows.append(
            (
                surah,
                ayah,
                word_pos,
                surface_arabic,
                lemma_arabic,
                root_arabic,
                pos_tag,
                morphology_json,
                syntax_role,
            )
        )

    if not rows:
        raise CorpusBuildError("morphology file produced zero matching word rows")
    return rows


def fetch_url_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "VitaNusa-AI-CorpusBuilder/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        if getattr(resp, "status", 200) != 200:
            raise CorpusBuildError(f"HTTP {resp.status} fetching {url}")
        data = resp.read()
    if not data:
        raise CorpusBuildError(f"empty payload fetching {url}")
    return data


def fetch_morphology_source(target_dir: Path) -> Path:
    """Download official Quranic Arabic Corpus v0.4 morphology file into target_dir."""

    target_dir.mkdir(parents=True, exist_ok=True)
    dest = target_dir / MORPHOLOGY_FILENAME
    dest.write_bytes(fetch_url_bytes(QURANIC_CORPUS_MORPHOLOGY_URL))
    return dest


def fetch_hadith_sources(target_dir: Path) -> Path:
    """Download paired Arabic and Indonesian Kutubus Sittah JSON files into target_dir."""

    target_dir.mkdir(parents=True, exist_ok=True)
    for spec in HADITH_COLLECTIONS.values():
        for lang_key in ("ara", "ind"):
            filename = spec[lang_key]
            dest = target_dir / filename
            dest.write_bytes(fetch_url_bytes(f"{HADITH_CDN_BASE}/{filename}"))
    return target_dir


_AUTOMATED_REVIEWER_SUBSTRINGS = (
    "pipeline",
    "render-build",
    "github-actions",
    "actions-user",
    "automated",
    "builder",
    "workflow",
    "dependabot",
    "renovate",
    "noreply",
    "localhost",
)
_AUTOMATED_REVIEWER_WORD_RE = re.compile(
    r"(?:^|[^a-z0-9])(?:bot|ci|cd|auto|cron|script|runner|system|agent|llm|ai)(?:$|[^a-z0-9])",
    re.IGNORECASE,
)


def _validate_human_reviewer(reviewer: object, *, context: str) -> str:
    if not isinstance(reviewer, str):
        raise CorpusBuildError(f"{context} reviewed_by must be a non-empty string")
    value = reviewer.strip()
    if not value:
        raise CorpusBuildError(f"{context} must record a non-empty human reviewed_by identity")
    lowered = value.lower()
    if any(token in lowered for token in _AUTOMATED_REVIEWER_SUBSTRINGS) or _AUTOMATED_REVIEWER_WORD_RE.search(
        lowered
    ):
        raise CorpusBuildError(
            f"{context} reviewed_by cannot be an automated or bot identity: {value}"
        )
    return value


def _validate_min_graders(curation_entry: dict[str, object] | None, *, collection: str) -> int:
    if not isinstance(curation_entry, dict) or "min_graders" not in curation_entry:
        raise CorpusBuildError(
            f"curation manifest for '{collection}' (per_entry_grades_conservative) must specify integer min_graders >= 2"
        )
    raw = curation_entry["min_graders"]
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise CorpusBuildError(
            f"curation manifest for '{collection}' min_graders must be an integer >= 2, got {raw!r}"
        )
    if raw < 2:
        raise CorpusBuildError(
            f"curation manifest for '{collection}' min_graders must be >= 2, got {raw}"
        )
    return raw


def load_source_pins(pins_path: Path) -> tuple[dict[str, object], str]:
    """Load and validate immutable upstream revisions and SHA-256 reference pins."""

    if not pins_path.exists() or not pins_path.is_file():
        raise CorpusBuildError(f"missing source pins manifest: {pins_path}")
    try:
        payload = json.loads(pins_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CorpusBuildError(f"invalid source pins JSON: {pins_path}") from exc
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise CorpusBuildError("source pins manifest must have schema_version=1")
    _validate_human_reviewer(payload.get("reviewed_by"), context="source pins manifest")
    if not str(payload.get("reviewed_at") or "").strip():
        raise CorpusBuildError("source pins manifest must record reviewed_at")
    files = payload.get("files")
    if not isinstance(files, dict) or not files:
        raise CorpusBuildError("source pins manifest must declare files SHA-256 map")

    revisions = payload.get("upstream_revisions")
    if isinstance(revisions, dict):
        pinned_qac = str(revisions.get("quranic_arabic_corpus_commit") or "").strip()
        if pinned_qac and not hmac.compare_digest(pinned_qac, QURANIC_CORPUS_COMMIT):
            raise CorpusBuildError(
                f"source pins quranic_arabic_corpus_commit mismatch: {pinned_qac}"
            )
        pinned_hadith = str(revisions.get("hadith_api_commit") or "").strip()
        if pinned_hadith and not hmac.compare_digest(pinned_hadith, HADITH_API_COMMIT):
            raise CorpusBuildError(
                f"source pins hadith_api_commit mismatch: {pinned_hadith}"
            )
    return payload, compute_file_sha256(pins_path)


def _verify_pinned_sha256(
    pin_key: str,
    actual_sha256: str,
    source_pins: dict[str, object] | None,
) -> None:
    if source_pins is None:
        return
    files = source_pins.get("files")
    if not isinstance(files, dict):
        raise CorpusBuildError("source pins manifest missing files mapping")
    expected = str(files.get(pin_key) or "").strip().lower()
    if len(expected) != 64:
        raise CorpusBuildError(f"missing pinned SHA-256 reference for '{pin_key}'")
    if not hmac.compare_digest(actual_sha256.lower(), expected):
        raise CorpusBuildError(
            f"SHA-256 mismatch for '{pin_key}' against pinned edition "
            f"(expected {expected[:12]}..., got {actual_sha256[:12]}...)"
        )


def load_hadith_curation_manifest(manifest_path: Path) -> tuple[dict[str, object], str]:
    """Load and validate an explicit human curation manifest JSON file."""

    if not manifest_path.exists() or not manifest_path.is_file():
        raise CorpusBuildError(f"missing hadith curation manifest: {manifest_path}")
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CorpusBuildError(f"invalid hadith curation manifest JSON: {manifest_path}") from exc
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise CorpusBuildError("hadith curation manifest must have schema_version=1")
    _validate_human_reviewer(payload.get("reviewed_by"), context="hadith curation manifest")
    if not str(payload.get("reviewed_at") or "").strip():
        raise CorpusBuildError("hadith curation manifest must record reviewed_at")
    collections = payload.get("collections")
    if not isinstance(collections, dict):
        raise CorpusBuildError("hadith curation manifest must declare collections")
    for collection_name, entry in collections.items():
        if not isinstance(entry, dict):
            raise CorpusBuildError(f"curation entry for '{collection_name}' must be an object")
        if str(entry.get("policy") or "").strip() == "per_entry_grades_conservative":
            _validate_min_graders(entry, collection=str(collection_name))
    return payload, compute_file_sha256(manifest_path)


def _normalize_hadith_number(raw_num: object) -> str:
    if isinstance(raw_num, bool) or raw_num is None:
        return ""
    if isinstance(raw_num, int):
        return str(raw_num)
    if isinstance(raw_num, float):
        return str(int(raw_num)) if raw_num.is_integer() else str(raw_num).strip()
    return str(raw_num).strip()


def _sanitize_external_hadith_text(text: object) -> str | None:
    if not isinstance(text, str):
        return None
    for ch in text:
        cp = ord(ch)
        if cp == 0x0000 or 0x202A <= cp <= 0x202E or 0x2066 <= cp <= 0x206A:
            return None
    stripped = "".join(
        ch
        for ch in text
        if ord(ch) not in {0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF}
    ).strip()
    return stripped or None


def _classify_hadith_grade_bucket(raw_grade: str) -> str:
    lowered = re.sub(r"[\s'`-]+", " ", raw_grade.strip().lower())
    if not lowered:
        return "unknown"
    if any(tok in lowered for tok in ("maudu", "mawdu", "mawdhu", "fabricated", "palsu")):
        return "maudhu"
    if any(
        tok in lowered
        for tok in ("daif", "dhaif", "da if", "daeef", "weak", "munkar", "matruk", "batil", "shadh", "shaz")
    ):
        return "dhaif"
    if "hasan" in lowered:
        return "hasan"
    if "sahih" in lowered or "shahih" in lowered:
        return "shahih"
    return "unknown"


def _classify_hadith_entry(
    collection: str,
    raw_grades: object,
    curation_entry: dict[str, object] | None,
    *,
    collection_title: str,
) -> tuple[str, str, str, str]:
    """Conservatively classify hadith grade & review_status without auto-approving unverified data."""

    parsed_grades: list[tuple[str, str]] = []
    if isinstance(raw_grades, list):
        for entry in raw_grades:
            if not isinstance(entry, dict):
                continue
            scholar = _sanitize_external_hadith_text(entry.get("name")) or ""
            grade_text = _sanitize_external_hadith_text(entry.get("grade")) or ""
            if grade_text:
                parsed_grades.append((scholar, grade_text))

    policy = str((curation_entry or {}).get("policy") or "").strip()

    if parsed_grades:
        buckets = {_classify_hadith_grade_bucket(grade_text) for _, grade_text in parsed_grades}
        takhrij_notes = "; ".join(
            f"{scholar}: {grade_text}" if scholar else grade_text
            for scholar, grade_text in parsed_grades
        )
        scholar_names = ", ".join(
            dict.fromkeys(scholar for scholar, _ in parsed_grades if scholar)
        ) or "upstream-scholarly-grades"

        if "maudhu" in buckets:
            return "maudhu", scholar_names, "rejected", takhrij_notes
        if "dhaif" in buckets:
            return "dhaif", scholar_names, "draft", takhrij_notes
        if "unknown" in buckets:
            return "unknown", scholar_names, "draft", takhrij_notes

        final_grade = "hasan" if "hasan" in buckets else "shahih"
        distinct_graders = {
            re.sub(r"\s+", " ", scholar.strip().lower())
            for scholar, _ in parsed_grades
            if scholar.strip()
        }
        if policy == "per_entry_grades_conservative":
            min_graders = _validate_min_graders(curation_entry, collection=collection)
            if len(distinct_graders) < min_graders:
                return (
                    final_grade,
                    scholar_names,
                    "draft",
                    f"{takhrij_notes} [held: {len(distinct_graders)} recorded grader(s) < min_graders={min_graders}]",
                )
            return final_grade, scholar_names, "approved", takhrij_notes
        if policy == "collection_shahihayn_curated":
            return final_grade, scholar_names, "approved", takhrij_notes
        return final_grade, scholar_names, "draft", takhrij_notes

    if policy == "collection_shahihayn_curated" and collection in {"bukhari", "muslim"}:
        grader_source = str(
            (curation_entry or {}).get("grader_source") or collection_title
        ).strip()
        evidence_basis = str(
            (curation_entry or {}).get("evidence_basis")
            or "Approved via explicit human curation manifest."
        ).strip()
        return "shahih", grader_source, "approved", evidence_basis

    return (
        "unknown",
        "unverified-no-per-entry-grade",
        "draft",
        "No verifiable per-entry grade metadata and no curation manifest approval.",
    )


def parse_hadith_directory(
    hadith_dir: Path,
    *,
    source_reviewed_by: str,
    source_reviewed_at: str,
    allow_partial: bool = False,
    curation_manifest: dict[str, object] | None = None,
    source_pins: dict[str, object] | None = None,
) -> tuple[list[tuple[object, ...]], list[tuple[object, ...]], dict[str, str]]:
    """Parse paired Arabic + Indonesian Kutubus Sittah JSON files with conservative grading."""

    hadith_rows: list[tuple[object, ...]] = []
    manifest_sources: list[tuple[object, ...]] = []
    file_hashes: dict[str, str] = {}
    curation_collections = (
        curation_manifest.get("collections", {})
        if isinstance(curation_manifest, dict)
        and isinstance(curation_manifest.get("collections"), dict)
        else {}
    )
    curation_reviewed_by = (
        str(curation_manifest.get("reviewed_by") or "").strip()
        if isinstance(curation_manifest, dict)
        else ""
    ) or None
    curation_reviewed_at = (
        str(curation_manifest.get("reviewed_at") or "").strip()
        if isinstance(curation_manifest, dict)
        else ""
    ) or None

    for collection, spec in HADITH_COLLECTIONS.items():
        ara_path = hadith_dir / spec["ara"]
        ind_path = hadith_dir / spec["ind"]
        if not ara_path.is_file() or not ind_path.is_file():
            if allow_partial:
                continue
            raise CorpusBuildError(
                f"missing required hadith files for {collection}: {ara_path.name}, {ind_path.name}"
            )

        ara_sha = compute_file_sha256(ara_path)
        ind_sha = compute_file_sha256(ind_path)
        _verify_pinned_sha256(f"{collection}_ara", ara_sha, source_pins)
        _verify_pinned_sha256(f"{collection}_ind", ind_sha, source_pins)
        file_hashes[f"{collection}_ara_sha256"] = ara_sha
        file_hashes[f"{collection}_ind_sha256"] = ind_sha
        pair_sha = hashlib.sha256(f"{ara_sha}:{ind_sha}".encode("ascii")).hexdigest()
        source_id = f"hadith-{collection}"
        raw_curation = curation_collections.get(collection)
        curation_entry = raw_curation if isinstance(raw_curation, dict) else None
        policy_label = str((curation_entry or {}).get("policy") or "unverified_no_manifest")
        manifest_ver_by = curation_reviewed_by or source_reviewed_by
        manifest_ver_at = curation_reviewed_at or source_reviewed_at

        manifest_sources.append(
            (
                source_id,
                "hadith",
                spec["title"],
                "fawazahmed0/hadith-api (Unlicense wrapper; collection provenance recorded)",
                HADITH_API_COMMIT,
                "Public Domain / Attribution",
                f"Paired {spec['ara']} and {spec['ind']}; curation policy={policy_label}.",
                f"{HADITH_CDN_BASE}/{spec['ind']}",
                pair_sha,
                manifest_ver_by,
                manifest_ver_at,
                "active",
            )
        )

        try:
            ara_payload = json.loads(ara_path.read_text(encoding="utf-8"))
            ind_payload = json.loads(ind_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CorpusBuildError(f"failed to parse hadith JSON for {collection}") from exc

        sections = ind_payload.get("metadata", {}).get("sections", {})
        if not isinstance(sections, dict):
            sections = {}

        ara_map: dict[str, str] = {}
        ara_grades_map: dict[str, object] = {}
        for item in ara_payload.get("hadiths", []):
            if not isinstance(item, dict):
                continue
            num = _normalize_hadith_number(item.get("hadithnumber"))
            cleaned = _sanitize_external_hadith_text(item.get("text"))
            if num and cleaned and num not in ara_map:
                ara_map[num] = cleaned
                if item.get("grades"):
                    ara_grades_map[num] = item.get("grades")

        seen_nums: set[str] = set()
        for item in ind_payload.get("hadiths", []):
            if not isinstance(item, dict):
                continue
            num = _normalize_hadith_number(item.get("hadithnumber"))
            if not num or num in seen_nums:
                continue
            matan = ara_map.get(num)
            translation = _sanitize_external_hadith_text(item.get("text"))
            if not matan or not translation:
                continue
            seen_nums.add(num)

            ref = item.get("reference")
            book_name: str | None = None
            if isinstance(ref, dict) and ref.get("book") is not None:
                raw_book_name = sections.get(str(ref.get("book")))
                if isinstance(raw_book_name, str) and raw_book_name.strip():
                    book_name = raw_book_name.strip()

            raw_grades = item.get("grades") or ara_grades_map.get(num)
            grade, grader_source, review_status, takhrij_notes = _classify_hadith_entry(
                collection,
                raw_grades,
                curation_entry,
                collection_title=spec["title"],
            )

            hadith_rows.append(
                (
                    f"{collection}:{num}",
                    collection,
                    book_name,
                    num,
                    matan,
                    None,
                    translation,
                    grade,
                    grader_source,
                    takhrij_notes,
                    source_id,
                    review_status,
                    curation_reviewed_by if review_status == "approved" else None,
                    curation_reviewed_at if review_status == "approved" else None,
                )
            )

    if not hadith_rows:
        raise CorpusBuildError("hadith directory produced zero valid paired entries")
    return hadith_rows, manifest_sources, file_hashes


def fetch_tanzil_sources(target_dir: Path) -> dict[str, Path]:
    """Download the four official Tanzil upstream files into target_dir."""

    target_dir.mkdir(parents=True, exist_ok=True)
    url_map = {
        "uthmani": TANZIL_UTHMANI_URL,
        "simple_clean": TANZIL_SIMPLE_CLEAN_URL,
        "id_trans": TANZIL_ID_TRANS_URL,
        "metadata": TANZIL_METADATA_URL,
    }
    paths: dict[str, Path] = {}
    for key, url in url_map.items():
        dest = target_dir / SOURCE_FILENAMES[key]
        req = urllib.request.Request(url, headers={"User-Agent": "VitaNusa-AI-CorpusBuilder/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            if getattr(resp, "status", 200) != 200:
                raise CorpusBuildError(f"HTTP {resp.status} fetching {url}")
            data = resp.read()
        if not data:
            raise CorpusBuildError(f"empty payload fetching {url}")
        dest.write_bytes(data)
        paths[key] = dest
    return paths


def _load_source_paths(source_dir: Path) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for key, filename in SOURCE_FILENAMES.items():
        candidate = source_dir / filename
        if not candidate.exists() or not candidate.is_file():
            raise CorpusBuildError(f"missing required source file: {candidate}")
        paths[key] = candidate
    return paths


def build_corpus(
    *,
    source_paths: dict[str, Path],
    output_dir: Path,
    built_by: str = "local-corpus-builder",
    verified_by: str | None = None,
    allow_partial: bool = False,
    morphology_path: Path | None = None,
    hadith_dir: Path | None = None,
    hadith_curation_manifest_path: Path | None = None,
    source_pins_path: Path | None = None,
) -> dict[str, object]:
    """Build and self-verify the M1/M2/M3 SQLite corpus atomically."""

    effective_built_by = (verified_by or built_by).strip()
    if not effective_built_by:
        raise CorpusBuildError("built_by must be a non-empty string")

    if not allow_partial and source_pins_path is None:
        raise CorpusBuildError(
            "strict corpus build requires --source-pins with human-reviewed SHA-256 digests"
        )

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    source_pins: dict[str, object] | None = None
    source_pins_sha256: str | None = None
    if source_pins_path is not None:
        source_pins, source_pins_sha256 = load_source_pins(source_pins_path)

    pins_reviewed_by = (
        str(source_pins["reviewed_by"]).strip()
        if source_pins is not None
        else "unreviewed-local-build"
    )
    pins_reviewed_at = (
        str(source_pins["reviewed_at"]).strip()
        if source_pins is not None
        else now_iso
    )

    source_hashes = {key: compute_file_sha256(path) for key, path in source_paths.items()}
    pin_key_map = {
        "uthmani": "tanzil_uthmani",
        "simple_clean": "tanzil_simple_clean",
        "id_trans": "tanzil_id_indonesian",
        "metadata": "tanzil_metadata",
    }
    for key, pin_key in pin_key_map.items():
        _verify_pinned_sha256(pin_key, source_hashes[key], source_pins)

    raw_bytes = {key: path.read_bytes() for key, path in source_paths.items()}

    surahs = parse_surah_metadata(raw_bytes["metadata"], allow_partial=allow_partial)
    uthmani = parse_pipe_verses(raw_bytes["uthmani"], label="quran-uthmani")
    simple_clean = parse_pipe_verses(raw_bytes["simple_clean"], label="quran-simple-clean")
    id_trans = parse_pipe_verses(raw_bytes["id_trans"], label="id.indonesian")

    expected_keys = {
        (s.surah_number, ayah)
        for s in surahs
        for ayah in range(1, s.ayah_count + 1)
    }

    for label, mapping in (
        ("quran-uthmani", uthmani),
        ("quran-simple-clean", simple_clean),
        ("id.indonesian", id_trans),
    ):
        if set(mapping.keys()) != expected_keys:
            missing = len(expected_keys.difference(mapping.keys()))
            extra = len(set(mapping.keys()).difference(expected_keys))
            raise CorpusBuildError(
                f"{label} key mismatch against metadata (missing={missing}, extra={extra})"
            )

    verified_rows: list[tuple[int, int, str, str, str, str]] = []
    for surah, ayah in sorted(expected_keys):
        try:
            normalized_uthmani = verify_atomic_verse_text(
                surah,
                ayah,
                uthmani[(surah, ayah)],
            )
            verse_sha256 = compute_verse_sha256(surah, ayah, normalized_uthmani)
        except IslamicVerificationError as exc:
            raise CorpusBuildError(
                f"verse verification failed at {surah}:{ayah}: {exc}"
            ) from exc

        verified_rows.append(
            (
                surah,
                ayah,
                normalized_uthmani,
                simple_clean[(surah, ayah)],
                id_trans[(surah, ayah)],
                verse_sha256,
            )
        )

    morphology_rows: list[
        tuple[int, int, int, str, str | None, str | None, str, str, str | None]
    ] = []
    morphology_sha256: str | None = None
    if morphology_path is not None:
        if not morphology_path.exists() or not morphology_path.is_file():
            raise CorpusBuildError(f"missing morphology source file: {morphology_path}")
        morphology_sha256 = compute_file_sha256(morphology_path)
        _verify_pinned_sha256("quranic_arabic_corpus", morphology_sha256, source_pins)
        morphology_rows = parse_morphology_file(
            morphology_path.read_bytes(),
            valid_verse_keys=expected_keys,
        )

    hadith_rows: list[tuple[object, ...]] = []
    hadith_manifest_sources: list[tuple[object, ...]] = []
    hadith_file_hashes: dict[str, str] = {}
    curation_manifest_sha256: str | None = None
    curation_manifest: dict[str, object] | None = None
    curation_reviewed_by: str | None = None
    if hadith_curation_manifest_path is not None:
        curation_manifest, curation_manifest_sha256 = load_hadith_curation_manifest(
            hadith_curation_manifest_path
        )
        curation_reviewed_by = str(curation_manifest["reviewed_by"]).strip()
    if hadith_dir is not None:
        hadith_rows, hadith_manifest_sources, hadith_file_hashes = parse_hadith_directory(
            hadith_dir,
            source_reviewed_by=pins_reviewed_by,
            source_reviewed_at=pins_reviewed_at,
            allow_partial=allow_partial,
            curation_manifest=curation_manifest,
            source_pins=source_pins,
        )
    approved_hadith_rows = [
        row
        for row in hadith_rows
        if row[7] in ("shahih", "hasan") and row[11] == "approved"
    ]

    with tempfile.TemporaryDirectory(prefix="vitanusa-islamic-build-") as tmp_str:
        staging_dir = Path(tmp_str)
        staging_db = staging_dir / "islamic_core.sqlite"
        conn = sqlite3.connect(staging_db)
        try:
            conn.executescript(SCHEMA_SQL)
            manifest_sources = [
                (
                    "tanzil-uthmani",
                    "quran_text",
                    "Tanzil Quran Text (Uthmani)",
                    "Tanzil Project (tanzil.net)",
                    "uthmani-txt-2",
                    "Tanzil Verbatim License (CC-BY-ND 3.0)",
                    "Verbatim copy only; text modification prohibited; attribution required.",
                    TANZIL_UTHMANI_URL,
                    source_hashes["uthmani"],
                    pins_reviewed_by,
                    pins_reviewed_at,
                    "active",
                ),
                (
                    "tanzil-kemenag-id",
                    "quran_translation",
                    "Al-Qur'an dan Terjemahannya (Indonesian)",
                    "Kementerian Agama RI via Tanzil Project",
                    "id.indonesian",
                    "Attribution",
                    "Indonesian translation kept strictly separate from Arabic text.",
                    TANZIL_ID_TRANS_URL,
                    source_hashes["id_trans"],
                    pins_reviewed_by,
                    pins_reviewed_at,
                    "active",
                ),
            ]
            if morphology_sha256 is not None:
                manifest_sources.append(
                    (
                        "quranic-arabic-corpus-v0.4",
                        "morphology",
                        "Quranic Arabic Corpus (Morphology v0.4)",
                        "Kais Dukes, University of Leeds",
                        QURANIC_CORPUS_COMMIT,
                        "GNU GPL + Verbatim Terms",
                        "Copyright (C) 2011 Kais Dukes; verbatim annotations; link http://corpus.quran.com.",
                        "http://corpus.quran.com",
                        morphology_sha256,
                        pins_reviewed_by,
                        pins_reviewed_at,
                        "active",
                    )
                )
            if hadith_manifest_sources:
                manifest_sources.extend(hadith_manifest_sources)
            conn.executemany(
                "INSERT INTO sources_manifest VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                manifest_sources,
            )
            conn.executemany(
                "INSERT INTO surahs VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (
                        s.surah_number,
                        s.name_arabic,
                        s.name_latin,
                        s.name_id,
                        s.revelation_place,
                        s.ayah_count,
                    )
                    for s in surahs
                ],
            )
            conn.executemany(
                "INSERT INTO quran_verses VALUES (?, ?, ?, ?, 'tanzil-uthmani', ?)",
                [
                    (surah, ayah, text_uthmani, text_simple, verse_sha256)
                    for surah, ayah, text_uthmani, text_simple, _tr, verse_sha256 in verified_rows
                ],
            )
            conn.executemany(
                "INSERT INTO quran_translations VALUES (?, ?, 'id', 'kemenag-ri', ?, NULL, 'tanzil-kemenag-id')",
                [
                    (surah, ayah, tr_text)
                    for surah, ayah, _u, _s, tr_text, _sha in verified_rows
                ],
            )
            conn.executemany(
                "INSERT INTO quran_translations_fts VALUES (?, ?, 'id', 'kemenag-ri', ?)",
                [
                    (surah, ayah, tr_text)
                    for surah, ayah, _u, _s, tr_text, _sha in verified_rows
                ],
            )
            if morphology_rows:
                conn.executemany(
                    "INSERT INTO quran_word_morphology VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, 'quranic-arabic-corpus-v0.4')",
                    morphology_rows,
                )
            if hadith_rows:
                conn.executemany(
                    "INSERT INTO hadiths VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    hadith_rows,
                )
                if approved_hadith_rows:
                    conn.executemany(
                        "INSERT INTO hadiths_fts VALUES (?, ?, ?, ?)",
                        [
                            (row[0], row[1], row[3], row[6])
                            for row in approved_hadith_rows
                        ],
                    )
            conn.commit()
        finally:
            conn.close()

        sqlite_sha256 = compute_file_sha256(staging_db)
        schema_ver = "m3-v1" if hadith_rows else ("m2-v1" if morphology_rows else "m1-v1")
        manifest_payload = {
            "schema_version": schema_ver,
            "sqlite_filename": "islamic_core.sqlite",
            "sqlite_sha256": sqlite_sha256,
            "created_at": now_iso,
            "verified_by": curation_reviewed_by or pins_reviewed_by,
            "built_at": now_iso,
            "built_by": effective_built_by,
            "source_pins_reviewed_by": pins_reviewed_by,
            "hadith_curation_reviewed_by": curation_reviewed_by,
            "upstream_revisions": {
                "quranic_arabic_corpus_commit": QURANIC_CORPUS_COMMIT,
                "hadith_api_commit": HADITH_API_COMMIT,
            },
            "surah_count": len(surahs),
            "verse_count": len(verified_rows),
            "morphology_word_count": len(morphology_rows),
            "hadith_count": len(approved_hadith_rows),
            "hadith_total_count": len(hadith_rows),
            "sources": {
                "tanzil_uthmani_sha256": source_hashes["uthmani"],
                "tanzil_simple_clean_sha256": source_hashes["simple_clean"],
                "tanzil_id_indonesian_sha256": source_hashes["id_trans"],
                "tanzil_metadata_sha256": source_hashes["metadata"],
                **({"quranic_arabic_corpus_sha256": morphology_sha256} if morphology_sha256 else {}),
                **({"source_pins_sha256": source_pins_sha256} if source_pins_sha256 else {}),
                **(
                    {"hadith_curation_manifest_sha256": curation_manifest_sha256}
                    if curation_manifest_sha256
                    else {}
                ),
                **hadith_file_hashes,
            },
        }
        staging_manifest = staging_dir / "manifest.json"
        staging_manifest.write_text(
            json.dumps(manifest_payload, indent=2, ensure_ascii=True) + "\n",
            encoding="utf-8",
        )

        # Fail-closed self-check before touching output_dir.
        sample_keys = (
            [(1, 1), (2, 168), (2, 172), (114, 6)]
            if not allow_partial
            else [sorted(expected_keys)[0]]
        )
        try:
            with IslamicCorpus.open(staging_dir) as corpus:
                for surah, ayah in sample_keys:
                    verse = corpus.get_verse(surah, ayah, lang="id")
                    if verse is None or not verse.translations:
                        raise CorpusBuildError(
                            f"post-build self-check missing verse or translation for {surah}:{ayah}"
                        )
                corpus.audit_content_and_licenses(strict_human_reviewer=not allow_partial)
        except CorpusError as exc:
            raise CorpusBuildError(f"post-build IslamicCorpus self-check failed: {exc}") from exc

        output_dir.mkdir(parents=True, exist_ok=True)
        dest_db = output_dir / "islamic_core.sqlite"
        dest_manifest = output_dir / "manifest.json"
        tmp_dest_db = output_dir / ".tmp-islamic_core.sqlite"
        tmp_dest_manifest = output_dir / ".tmp-manifest.json"
        try:
            shutil.copyfile(staging_db, tmp_dest_db)
            shutil.copyfile(staging_manifest, tmp_dest_manifest)
            os.replace(tmp_dest_db, dest_db)
            os.replace(tmp_dest_manifest, dest_manifest)
        finally:
            for leftover in (tmp_dest_db, tmp_dest_manifest):
                if leftover.exists():
                    leftover.unlink(missing_ok=True)

    return manifest_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the verified read-only M1/M2 Islamic SQLite corpus."
    )
    parser.add_argument("--source-dir", type=Path, default=None)
    parser.add_argument("--fetch-tanzil", action="store_true")
    parser.add_argument("--morphology-file", type=Path, default=None)
    parser.add_argument("--fetch-morphology", action="store_true")
    parser.add_argument("--hadith-dir", type=Path, default=None)
    parser.add_argument("--fetch-hadith", action="store_true")
    parser.add_argument("--source-pins", type=Path, default=None)
    parser.add_argument("--hadith-curation-manifest", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--built-by", default="local-corpus-builder")
    parser.add_argument("--verified-by", default=None, help="Deprecated alias for --built-by")
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args(argv)

    if not args.fetch_tanzil and args.source_dir is None:
        parser.error("either --source-dir or --fetch-tanzil is required")

    try:
        with tempfile.TemporaryDirectory(prefix="vitanusa-tanzil-src-") as src_tmp:
            tmp_dir = Path(src_tmp)
            if args.fetch_tanzil:
                source_paths = fetch_tanzil_sources(args.source_dir or tmp_dir)
            else:
                assert args.source_dir is not None
                source_paths = _load_source_paths(args.source_dir)

            morph_path = args.morphology_file
            if morph_path is None and args.fetch_morphology:
                morph_path = fetch_morphology_source(args.source_dir or tmp_dir)

            hadith_dir = args.hadith_dir
            if hadith_dir is None and args.fetch_hadith:
                hadith_dir = fetch_hadith_sources((args.source_dir or tmp_dir) / "hadith")

            manifest = build_corpus(
                source_paths=source_paths,
                output_dir=args.output_dir,
                built_by=args.built_by,
                verified_by=args.verified_by,
                allow_partial=args.allow_partial,
                morphology_path=morph_path,
                hadith_dir=hadith_dir,
                hadith_curation_manifest_path=args.hadith_curation_manifest,
                source_pins_path=args.source_pins,
            )
    except Exception as exc:
        print(f"Corpus build failed: {exc}", file=sys.stderr)
        return 1

    print(
        "Islamic corpus build passed: "
        f"surahs={manifest['surah_count']} verses={manifest['verse_count']} "
        f"words={manifest['morphology_word_count']} hadiths={manifest['hadith_count']} "
        f"hadiths_total={manifest['hadith_total_count']} "
        f"sqlite_sha256={manifest['sqlite_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
