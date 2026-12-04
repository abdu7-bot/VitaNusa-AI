"""Tests for Arabic morphology (ilmu sharf) verification backed by Quranic corpus (T054)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import verify_verse_sharf, verify_word_sharf_claim  # noqa: E402
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class ArabicMorphologySharfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_verify_verse_sharf_and_claim_validation(self) -> None:
        items = verify_verse_sharf(self.corpus, 1, 1)
        self.assertEqual(len(items), 4)
        first = items[0]
        self.assertEqual(first.word_position, 1)
        self.assertEqual(first.prefixes, ("بِ",))
        self.assertEqual(first.stem, "سْمِ")
        self.assertEqual(first.root_arabic, "سمو")
        self.assertEqual(first.pos_tag, "N")
        self.assertTrue(first.verified_against_corpus)

        ok_claim = verify_word_sharf_claim(
            self.corpus,
            1,
            1,
            1,
            claimed_root="سمو",
            claimed_pos="N",
        )
        self.assertTrue(ok_claim.supported)
        self.assertEqual(ok_claim.mismatch_reasons, ())

        bad_claim = verify_word_sharf_claim(
            self.corpus,
            1,
            1,
            1,
            claimed_root="رحم",
            claimed_pos="V",
        )
        self.assertFalse(bad_claim.supported)
        self.assertEqual(len(bad_claim.mismatch_reasons), 2)


if __name__ == "__main__":
    unittest.main()
