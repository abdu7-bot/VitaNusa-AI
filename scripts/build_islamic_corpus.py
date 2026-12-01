#!/usr/bin/env python3
"""Deterministic fail-closed builder for the verified M1 Islamic SQLite corpus."""

from __future__ import annotations

import argparse
import json
import os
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

REQUIRED_SURAH_COUNT = 114
REQUIRED_AYAH_COUNT = 6236
DEFAULT_OUTPUT_DIR = REPO_ROOT / "backend" / "data" / "islamic"

SOURCE_FILENAMES = {
    "uthmani": "quran-uthmani.txt",
    "simple_clean": "quran-simple-clean.txt",
    "id_trans": "id.indonesian.txt",
    "metadata": "quran-data.xml",
}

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

    upper_head = xml_text[:4096].upper()
    if "<!DOCTYPE" in upper_head or "<!ENTITY" in upper_head:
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
        if not surah_str.strip().isdigit() or not ayah_str.strip().isdigit():
            raise CorpusBuildError(f"{label}:{line_no} non-numeric surah/ayah key")
        key = (int(surah_str.strip()), int(ayah_str.strip()))
        if key in verses:
            raise CorpusBuildError(f"{label}:{line_no} duplicate verse key {key[0]}:{key[1]}")
        cleaned = _reject_forbidden_controls(body.strip(), context=f"{label} {key[0]}:{key[1]}")
        if not cleaned:
            raise CorpusBuildError(f"{label}:{line_no} empty text for {key[0]}:{key[1]}")
        verses[key] = cleaned

    if not verses:
        raise CorpusBuildError(f"{label} contains zero verse entries")
    return verses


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
    verified_by: str,
    allow_partial: bool = False,
) -> dict[str, object]:
    """Build and self-verify the M1 SQLite corpus atomically."""

    if not verified_by.strip():
        raise CorpusBuildError("verified_by must be a non-empty string")

    raw_bytes = {key: path.read_bytes() for key, path in source_paths.items()}
    source_hashes = {key: compute_file_sha256(path) for key, path in source_paths.items()}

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

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with tempfile.TemporaryDirectory(prefix="vitanusa-islamic-build-") as tmp_str:
        staging_dir = Path(tmp_str)
        staging_db = staging_dir / "islamic_core.sqlite"
        conn = sqlite3.connect(staging_db)
        try:
            conn.executescript(SCHEMA_SQL)
            conn.executemany(
                "INSERT INTO sources_manifest VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        "tanzil-uthmani",
                        "quran_text",
                        "Tanzil Quran Text (Uthmani)",
                        "Tanzil Project (tanzil.net)",
                        "uthmani-txt-2",
                        "Tanzil Verbatim License",
                        "Verbatim copy only; text modification prohibited; attribution required.",
                        TANZIL_UTHMANI_URL,
                        source_hashes["uthmani"],
                        verified_by,
                        now_iso,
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
                        verified_by,
                        now_iso,
                        "active",
                    ),
                ],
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
            conn.commit()
        finally:
            conn.close()

        sqlite_sha256 = compute_file_sha256(staging_db)
        manifest_payload = {
            "schema_version": "m1-v1",
            "sqlite_filename": "islamic_core.sqlite",
            "sqlite_sha256": sqlite_sha256,
            "created_at": now_iso,
            "verified_by": verified_by,
            "surah_count": len(surahs),
            "verse_count": len(verified_rows),
            "sources": {
                "tanzil_uthmani_sha256": source_hashes["uthmani"],
                "tanzil_simple_clean_sha256": source_hashes["simple_clean"],
                "tanzil_id_indonesian_sha256": source_hashes["id_trans"],
                "tanzil_metadata_sha256": source_hashes["metadata"],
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
        except CorpusError as exc:
            raise CorpusBuildError(f"post-build IslamicCorpus self-check failed: {exc}") from exc

        output_dir.mkdir(parents=True, exist_ok=True)
        dest_db = output_dir / "islamic_core.sqlite"
        dest_manifest = output_dir / "manifest.json"
        tmp_dest_db = output_dir / ".tmp-islamic_core.sqlite"
        tmp_dest_manifest = output_dir / ".tmp-manifest.json"
        shutil.copyfile(staging_db, tmp_dest_db)
        shutil.copyfile(staging_manifest, tmp_dest_manifest)
        os.replace(tmp_dest_db, dest_db)
        os.replace(tmp_dest_manifest, dest_manifest)

    return manifest_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the verified read-only M1 Islamic SQLite corpus."
    )
    parser.add_argument("--source-dir", type=Path, default=None)
    parser.add_argument("--fetch-tanzil", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--verified-by", default="tanzil-upstream-sha256-builder")
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args(argv)

    if not args.fetch_tanzil and args.source_dir is None:
        parser.error("either --source-dir or --fetch-tanzil is required")

    try:
        if args.fetch_tanzil:
            if args.source_dir is not None:
                source_paths = fetch_tanzil_sources(args.source_dir)
                manifest = build_corpus(
                    source_paths=source_paths,
                    output_dir=args.output_dir,
                    verified_by=args.verified_by,
                    allow_partial=args.allow_partial,
                )
            else:
                with tempfile.TemporaryDirectory(prefix="vitanusa-tanzil-src-") as src_tmp:
                    source_paths = fetch_tanzil_sources(Path(src_tmp))
                    manifest = build_corpus(
                        source_paths=source_paths,
                        output_dir=args.output_dir,
                        verified_by=args.verified_by,
                        allow_partial=args.allow_partial,
                    )
        else:
            assert args.source_dir is not None
            source_paths = _load_source_paths(args.source_dir)
            manifest = build_corpus(
                source_paths=source_paths,
                output_dir=args.output_dir,
                verified_by=args.verified_by,
                allow_partial=args.allow_partial,
            )
    except Exception as exc:
        print(f"Corpus build failed: {exc}", file=sys.stderr)
        return 1

    print(
        "Islamic corpus build passed: "
        f"surahs={manifest['surah_count']} verses={manifest['verse_count']} "
        f"sqlite_sha256={manifest['sqlite_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
