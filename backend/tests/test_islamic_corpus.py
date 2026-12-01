from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.islamic import (
    CorpusIntegrityError,
    CorpusUnavailableError,
    IslamicCorpus,
    compute_file_sha256,
    compute_verse_sha256,
)

# Synthetic Arabic placeholders (never real scripture fabricated in tests).
SYNTHETIC_ARABIC_168 = "تجربة نص عربي موثق للاية الاولى"
SYNTHETIC_ARABIC_172 = "تجربة نص عربي موثق للاية الثانية"

DDL_M1 = """
CREATE TABLE sources_manifest (
    source_id       TEXT PRIMARY KEY,
    category        TEXT NOT NULL,
    title           TEXT NOT NULL,
    author_or_org   TEXT NOT NULL,
    edition_version TEXT NOT NULL,
    license         TEXT NOT NULL,
    license_notes   TEXT NOT NULL,
    source_url      TEXT NOT NULL,
    sha256          TEXT NOT NULL,
    verified_by     TEXT NOT NULL,
    verified_at     TEXT NOT NULL,
    status          TEXT NOT NULL
);

CREATE TABLE surahs (
    surah_number     INTEGER PRIMARY KEY,
    name_arabic      TEXT NOT NULL,
    name_latin       TEXT NOT NULL,
    name_id          TEXT NOT NULL,
    revelation_place TEXT NOT NULL,
    ayah_count       INTEGER NOT NULL
);

CREATE TABLE quran_verses (
    surah_number           INTEGER NOT NULL,
    ayah_number            INTEGER NOT NULL,
    text_uthmani           TEXT NOT NULL,
    text_imlaei_normalized TEXT NOT NULL,
    source_id              TEXT NOT NULL,
    verse_sha256           TEXT NOT NULL,
    PRIMARY KEY (surah_number, ayah_number)
);

CREATE TABLE quran_translations (
    surah_number     INTEGER NOT NULL,
    ayah_number      INTEGER NOT NULL,
    lang             TEXT NOT NULL,
    translator_id    TEXT NOT NULL,
    translation_text TEXT NOT NULL,
    footnote         TEXT,
    source_id        TEXT NOT NULL,
    PRIMARY KEY (surah_number, ayah_number, lang, translator_id)
);
"""


def _build_fixture_corpus(
    root: Path,
    *,
    db_name: str = "islamic_core.sqlite",
    verse_source_status: str = "active",
    drop_table: str | None = None,
) -> Path:
    db_path = root / db_name
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(DDL_M1)
        conn.execute(
            """
            INSERT INTO sources_manifest VALUES (
                'src-ar-test', 'quran_text', 'Synthetic Arabic Corpus',
                'Test Fixture', 'v1', 'Verbatim', 'Test only',
                'https://example.invalid/ar', '0000', 'reviewer-test',
                '2026-12-01T00:00:00Z', ?
            )
            """,
            (verse_source_status,),
        )
        conn.execute(
            """
            INSERT INTO sources_manifest VALUES (
                'src-id-test', 'quran_translation', 'Synthetic ID Translation',
                'Test Fixture', 'v1', 'Attribution', 'Test only',
                'https://example.invalid/id', '1111', 'reviewer-test',
                '2026-12-01T00:00:00Z', 'active'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO surahs VALUES (
                2, 'تجربة اسم السورة', 'Al-Baqarah', 'Sapi Betina', 'madaniyah', 286
            )
            """
        )
        for ayah, text, tr_text in (
            (168, SYNTHETIC_ARABIC_168, "Terjemahan sintetis 168."),
            (172, SYNTHETIC_ARABIC_172, "Terjemahan sintetis 172."),
        ):
            digest = compute_verse_sha256(2, ayah, text)
            conn.execute(
                "INSERT INTO quran_verses VALUES (2, ?, ?, ?, 'src-ar-test', ?)",
                (ayah, text, text, digest),
            )
            conn.execute(
                "INSERT INTO quran_translations VALUES (2, ?, 'id', 'kemenag-test', ?, NULL, 'src-id-test')",
                (ayah, tr_text),
            )
        if drop_table is not None:
            conn.execute(f"DROP TABLE {drop_table}")
        conn.commit()
    finally:
        conn.close()

    manifest = {
        "schema_version": "m1-v1",
        "sqlite_filename": db_name,
        "sqlite_sha256": compute_file_sha256(db_path),
        "created_at": "2026-12-01T00:00:00Z",
        "verified_by": "reviewer-test",
    }
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return db_path


class IslamicCorpusTests(unittest.TestCase):
    def test_open_and_get_verse_returns_separated_arabic_and_translation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _build_fixture_corpus(root)

            with IslamicCorpus.open(root) as corpus:
                verse = corpus.get_verse(2, 168)
                self.assertIsNotNone(verse)
                assert verse is not None
                self.assertEqual(verse.surah_number, 2)
                self.assertEqual(verse.ayah_number, 168)
                self.assertEqual(verse.text_uthmani, SYNTHETIC_ARABIC_168)
                self.assertEqual(verse.verse_source_id, "src-ar-test")
                self.assertEqual(len(verse.translations), 1)
                self.assertEqual(
                    verse.translations[0].translation_text,
                    "Terjemahan sintetis 168.",
                )
                self.assertEqual(verse.translations[0].source_id, "src-id-test")

    def test_missing_verse_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _build_fixture_corpus(root)

            with IslamicCorpus.open(root) as corpus:
                self.assertIsNone(corpus.get_verse(2, 255))

    def test_missing_manifest_or_sqlite_raises_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(CorpusUnavailableError):
                IslamicCorpus.open(root)

            db_path = _build_fixture_corpus(root)
            db_path.unlink()
            with self.assertRaises(CorpusUnavailableError):
                IslamicCorpus.open(root)

    def test_modified_sqlite_file_fails_checksum(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = _build_fixture_corpus(root)
            raw = bytearray(db_path.read_bytes())
            raw[-1] ^= 0x01
            db_path.write_bytes(bytes(raw))

            with self.assertRaises(CorpusIntegrityError):
                IslamicCorpus.open(root)

    def test_tampered_verse_text_inside_sqlite_fails_on_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = _build_fixture_corpus(root)

            # Mutate verse text without updating verse_sha256, then re-sign file manifest.
            conn = sqlite3.connect(db_path)
            try:
                conn.execute(
                    "UPDATE quran_verses SET text_uthmani = ? WHERE surah_number = 2 AND ayah_number = 168",
                    (SYNTHETIC_ARABIC_172,),
                )
                conn.commit()
            finally:
                conn.close()

            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["sqlite_sha256"] = compute_file_sha256(db_path)
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            with IslamicCorpus.open(root) as corpus:
                with self.assertRaises(CorpusIntegrityError):
                    corpus.get_verse(2, 168)

    def test_blocked_verse_source_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _build_fixture_corpus(root, verse_source_status="blocked")

            with IslamicCorpus.open(root) as corpus:
                with self.assertRaises(CorpusIntegrityError):
                    corpus.get_verse(2, 168)

    def test_manifest_path_traversal_fails_integrity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _build_fixture_corpus(root)
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["sqlite_filename"] = "../evil.sqlite"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            with self.assertRaises(CorpusIntegrityError):
                IslamicCorpus.open(root)

    def test_readonly_sqlite_connection_rejects_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _build_fixture_corpus(root)

            with IslamicCorpus.open(root) as corpus:
                with self.assertRaises(sqlite3.OperationalError):
                    corpus._conn.execute(
                        "INSERT INTO surahs VALUES (3, 'x', 'y', 'z', 'madaniyah', 200)"
                    )

    def test_get_verses_distinct_returns_separate_entries_without_merging(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _build_fixture_corpus(root)

            with IslamicCorpus.open(root) as corpus:
                result = corpus.get_verses_distinct([(2, 168), (2, 172)])
                self.assertEqual(list(result.keys()), [(2, 168), (2, 172)])
                v168 = result[(2, 168)]
                v172 = result[(2, 172)]
                assert v168 is not None and v172 is not None
                self.assertEqual(v168.text_uthmani, SYNTHETIC_ARABIC_168)
                self.assertEqual(v172.text_uthmani, SYNTHETIC_ARABIC_172)

    def test_sqlite_missing_required_table_raises_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _build_fixture_corpus(root, drop_table="quran_translations")

            with self.assertRaises(CorpusUnavailableError):
                IslamicCorpus.open(root)

    def test_list_surahs_sources_morphology_root_and_translation_search(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = _build_fixture_corpus(root)
            conn = sqlite3.connect(db_path)
            try:
                conn.executescript(
                    """
                    CREATE TABLE quran_word_morphology (
                        surah_number    INTEGER NOT NULL,
                        ayah_number     INTEGER NOT NULL,
                        word_position   INTEGER NOT NULL,
                        surface_arabic  TEXT NOT NULL,
                        lemma           TEXT,
                        root_arabic     TEXT,
                        pos_tag         TEXT NOT NULL,
                        morphology_json TEXT NOT NULL,
                        syntax_role     TEXT,
                        gloss_id        TEXT,
                        gloss_en        TEXT,
                        source_id       TEXT NOT NULL,
                        PRIMARY KEY (surah_number, ayah_number, word_position)
                    );
                    """
                )
                conn.execute(
                    """
                    INSERT INTO sources_manifest VALUES (
                        'qac-test', 'morphology', 'Synthetic Morphology',
                        'Test Fixture', '0.4', 'GNU GPL', 'Test only',
                        'http://corpus.quran.com', '2222', 'reviewer-test',
                        '2026-12-01T00:00:00Z', 'active'
                    )
                    """
                )
                conn.execute(
                    """
                    INSERT INTO quran_word_morphology VALUES (
                        2, 168, 1, 'تجربة', 'تجربة', 'جرب', 'N',
                        '{"segments": [{"segment": 1, "form_arabic": "تجربة", "tag": "N", "features": ["STEM", "GEN"]}]}',
                        'GEN', NULL, NULL, 'qac-test'
                    )
                    """
                )
                conn.commit()
            finally:
                conn.close()

            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            manifest["sqlite_sha256"] = compute_file_sha256(db_path)
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

            with IslamicCorpus.open(root) as corpus:
                surahs = corpus.list_surahs()
                self.assertEqual(len(surahs), 1)
                self.assertEqual(surahs[0]["surah_number"], 2)

                sources = corpus.get_sources_manifest()
                self.assertEqual(len(sources), 3)

                words = corpus.get_verse_morphology(2, 168)
                self.assertEqual(len(words), 1)
                self.assertEqual(words[0].root_arabic, "جرب")
                self.assertEqual(words[0].syntax_role, "GEN")

                root_hits = corpus.find_by_root("جَـرَب")
                self.assertEqual(len(root_hits), 1)
                self.assertEqual(root_hits[0].ayah_number, 168)

                search_hits = corpus.search_translations("sintetis 168", lang="id")
                self.assertEqual(len(search_hits), 1)
                self.assertEqual(search_hits[0].ayah_number, 168)


if __name__ == "__main__":
    unittest.main()
