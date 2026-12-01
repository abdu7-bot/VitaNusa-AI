from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
BACKEND_DIR = REPO_ROOT / "backend"
for path in (SCRIPTS_DIR, BACKEND_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import build_islamic_corpus as builder  # noqa: E402
from app.islamic import IslamicCorpus  # noqa: E402

SYNTHETIC_ARABIC_1 = "تجربة نص عربي موثق اول"
SYNTHETIC_ARABIC_2 = "تجربة نص عربي موثق ثان"


def _write_synthetic_sources(
    src_dir: Path,
    *,
    uthmani_lines: list[str] | None = None,
    id_lines: list[str] | None = None,
) -> None:
    src_dir.mkdir(parents=True, exist_ok=True)
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<quran type="metadata" version="1.0">\n'
        "  <suras>\n"
        '    <sura index="1" ayas="2" name="تجربة" tname="Al-Test" ename="Test" type="Meccan" />\n'
        "  </suras>\n"
        "</quran>\n"
    )
    (src_dir / "quran-data.xml").write_text(xml, encoding="utf-8")
    default_uthmani = [
        f"1|1|{SYNTHETIC_ARABIC_1}",
        f"1|2|{SYNTHETIC_ARABIC_2}",
    ]
    default_simple = [
        f"1|1|{SYNTHETIC_ARABIC_1}",
        f"1|2|{SYNTHETIC_ARABIC_2}",
    ]
    default_id = [
        "1|1|Terjemahan sintetis satu.",
        "1|2|Terjemahan sintetis dua.",
    ]
    (src_dir / "quran-uthmani.txt").write_text(
        "\n".join(uthmani_lines if uthmani_lines is not None else default_uthmani) + "\n",
        encoding="utf-8",
    )
    (src_dir / "quran-simple-clean.txt").write_text(
        "\n".join(default_simple) + "\n",
        encoding="utf-8",
    )
    (src_dir / "id.indonesian.txt").write_text(
        "\n".join(id_lines if id_lines is not None else default_id) + "\n",
        encoding="utf-8",
    )


class BuildIslamicCorpusTests(unittest.TestCase):
    def test_strict_mode_rejects_partial_corpus_without_creating_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(src)

            rc = builder.main(["--source-dir", str(src), "--output-dir", str(out)])
            self.assertNotEqual(rc, 0)
            self.assertFalse(out.exists())

    def test_allow_partial_builds_verified_corpus_readable_by_islamic_corpus(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(src)

            rc = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertEqual(rc, 0)
            self.assertTrue((out / "islamic_core.sqlite").is_file())
            self.assertTrue((out / "manifest.json").is_file())

            with IslamicCorpus.open(out) as corpus:
                v1 = corpus.get_verse(1, 1, lang="id")
                v2 = corpus.get_verse(1, 2, lang="id")
                assert v1 is not None and v2 is not None
                self.assertEqual(v1.text_uthmani, SYNTHETIC_ARABIC_1)
                self.assertEqual(v1.translations[0].translation_text, "Terjemahan sintetis satu.")
                self.assertEqual(v2.text_uthmani, SYNTHETIC_ARABIC_2)

    def test_duplicate_key_or_mismatched_translation_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(
                src,
                id_lines=["1|1|Terjemahan satu."],  # Missing 1|2
            )
            rc = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertNotEqual(rc, 0)
            self.assertFalse(out.exists())

            _write_synthetic_sources(
                src,
                uthmani_lines=[
                    f"1|1|{SYNTHETIC_ARABIC_1}",
                    f"1|1|{SYNTHETIC_ARABIC_2}",
                ],
            )
            rc_dup = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertNotEqual(rc_dup, 0)
            self.assertFalse(out.exists())

    def test_forbidden_zero_width_control_character_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(
                src,
                uthmani_lines=[
                    f"1|1|{SYNTHETIC_ARABIC_1}\u200b",
                    f"1|2|{SYNTHETIC_ARABIC_2}",
                ],
            )
            rc = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertNotEqual(rc, 0)
            self.assertFalse(out.exists())

    def test_fts5_translation_index_is_populated_and_queryable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(src)

            rc = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertEqual(rc, 0)

            conn = sqlite3.connect(out / "islamic_core.sqlite")
            try:
                rows = conn.execute(
                    "SELECT surah_number, ayah_number FROM quran_translations_fts WHERE quran_translations_fts MATCH 'sintetis'"
                ).fetchall()
            finally:
                conn.close()
            self.assertEqual(rows, [(1, 1), (1, 2)])


if __name__ == "__main__":
    unittest.main()
