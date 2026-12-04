"""Tests for exact & diacritic-insensitive Arabic text verification (T051)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import (  # noqa: E402
    verify_against_quran_corpus,
    verify_exact_arabic_text,
)
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class ExactArabicVerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_exact_uthmani_diacritic_insensitive_and_mismatch(self) -> None:
        verse = self.corpus.get_verse(1, 1)
        assert verse is not None

        exact = verify_against_quran_corpus(self.corpus, 1, 1, verse.text_uthmani)
        self.assertEqual(exact.match_level, "exact_uthmani")
        self.assertTrue(exact.exact_match)
        self.assertTrue(exact.normalized_match)
        self.assertIsNone(exact.first_diff_index)
        self.assertEqual(exact.reference_key, "1:1")

        plain_skeleton = verify_against_quran_corpus(
            self.corpus,
            1,
            1,
            "بسم الله الرحمن الرحيم",
        )
        self.assertEqual(plain_skeleton.match_level, "diacritic_insensitive_match")
        self.assertFalse(plain_skeleton.exact_match)
        self.assertTrue(plain_skeleton.normalized_match)
        self.assertIsNotNone(plain_skeleton.first_diff_index)

        wrong = verify_exact_arabic_text("بسم الرحمن الرحيم", "بسم الله الرحمن الرحيم")
        self.assertEqual(wrong.match_level, "mismatch")
        self.assertFalse(wrong.exact_match)
        self.assertFalse(wrong.normalized_match)
        self.assertEqual(wrong.first_diff_index, 6)


if __name__ == "__main__":
    unittest.main()
