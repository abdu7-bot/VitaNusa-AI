"""Tests for strict Arabic vs translation separation (T042)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.islamic import (  # noqa: E402
    TextSeparationError,
    TranslationLayer,
    assert_strict_script_separation,
    format_separated_verse_markdown,
    separate_hadith_layers,
    separate_verse_layers,
)
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class IslamicTextSeparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_real_verse_and_hadith_separation_with_markdown(self) -> None:
        verse = self.corpus.get_verse(1, 1)
        assert verse is not None
        separated_verse = separate_verse_layers(verse)
        self.assertEqual(separated_verse.reference_key, "1:1")
        self.assertTrue(separated_verse.primary_arabic.arabic_text.startswith("\u0628"))
        self.assertGreaterEqual(len(separated_verse.translations), 1)
        for tr in separated_verse.translations:
            self.assertFalse(tr.is_primary_revelation)

        md = format_separated_verse_markdown(separated_verse)
        self.assertIn("Teks Arab (Sumber Primer)", md)
        self.assertIn("Terjemahan (Bukan Teks Wahyu Asli)", md)
        self.assertIn(separated_verse.primary_arabic.arabic_text, md)

        hadith = self.corpus.get_hadith("bukhari", "1")
        assert hadith is not None
        separated_hadith = separate_hadith_layers(hadith)
        self.assertEqual(separated_hadith.collection, "bukhari")
        self.assertFalse(separated_hadith.translation.is_primary_revelation)

    def test_rejects_mixed_scripts_and_invalid_translation_flags(self) -> None:
        with self.assertRaises(TextSeparationError):
            assert_strict_script_separation(
                "بِسْمِ اللَّهِ Bismillah",
                "Dengan nama Allah Yang Maha Pengasih.",
            )

        with self.assertRaises(TextSeparationError):
            assert_strict_script_separation(
                "بِسْمِ اللَّهِ",
                "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
            )

        with self.assertRaises(TextSeparationError):
            TranslationLayer(
                lang="id",
                translator_id="kemenag-ri",
                translation_text="Terjemahan sah.",
                source_id="tanzil-kemenag-id",
                is_primary_revelation=True,
            )


if __name__ == "__main__":
    unittest.main()
