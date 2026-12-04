"""Tests for Arabic tokenization, offsets, and waqf/stop-mark handling (T052)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import ArabicToken, normalize_arabic_script, tokenize_arabic  # noqa: E402
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class ArabicTokenizerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_tokenizes_basmalah_and_preserves_exact_nfc_spans(self) -> None:
        verse = self.corpus.get_verse(1, 1)
        assert verse is not None
        tokens = tokenize_arabic(verse.text_uthmani)
        self.assertEqual(len(tokens), 4)
        nfc = normalize_arabic_script(verse.text_uthmani).nfc
        for idx, tok in enumerate(tokens):
            self.assertIsInstance(tok, ArabicToken)
            self.assertEqual(tok.index, idx)
            self.assertEqual(nfc[tok.char_start : tok.char_end], tok.surface)
            self.assertTrue(tok.has_diacritics)
            self.assertFalse(tok.is_quran_stop_mark)
        self.assertEqual([t.normalized for t in tokens], ["بسم", "الله", "الرحمن", "الرحيم"])

    def test_strips_outer_punctuation_and_isolates_quran_stop_marks(self) -> None:
        sample = "«ذَٰلِكَ ٱلْكِتَٰبُ لَا رَيْبَ ۛ فِيهِ»، ۝١"
        tokens = tokenize_arabic(sample)
        surfaces = [t.surface for t in tokens]
        self.assertEqual(surfaces[0], "ذَٰلِكَ")
        self.assertEqual(surfaces[3], "رَيْبَ")
        self.assertTrue(tokens[4].is_quran_stop_mark)
        self.assertTrue(tokens[-1].is_quran_stop_mark)
        self.assertEqual(tokenize_arabic("   "), ())


if __name__ == "__main__":
    unittest.main()
