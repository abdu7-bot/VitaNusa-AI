"""Tests for Arabic Quranic text & canonical quote validation (T041)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.islamic import (  # noqa: E402
    audit_quran_verses,
    validate_arabic_quran_text,
    verify_exact_quran_quote,
)
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class QuranArabicValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_canonical_verses_pass_validation(self) -> None:
        reports = audit_quran_verses(self.corpus, [(1, 1), (2, 168), (2, 255)])
        self.assertEqual(len(reports), 3)
        for report in reports:
            self.assertTrue(report.valid, f"Expected {report.surah_number}:{report.ayah_number} valid: {report.issues}")
            self.assertTrue(report.canonical_match)
            self.assertEqual(report.issues, ())

    def test_one_character_tamper_fails_canonical_match(self) -> None:
        verse = self.corpus.get_verse(1, 1)
        self.assertIsNotNone(verse)
        # Replace final letter/character or append extra Arabic harakat to simulate 1-char alteration
        tampered = verse.text_uthmani[:-1] + "\u0644"
        report = verify_exact_quran_quote(self.corpus, 1, 1, tampered)
        self.assertFalse(report.valid)
        self.assertFalse(report.canonical_match)
        codes = {issue.code for issue in report.issues}
        self.assertIn("canonical_mismatch", codes)

    def test_rejects_latin_html_digits_zero_width_and_multiline(self) -> None:
        verse = self.corpus.get_verse(1, 1)
        assert verse is not None

        latin_report = validate_arabic_quran_text(1, 1, f"{verse.text_uthmani} Bismillah")
        self.assertFalse(latin_report.valid)
        self.assertIn("latin_contamination", {i.code for i in latin_report.issues})

        html_report = validate_arabic_quran_text(1, 1, f"<span>{verse.text_uthmani}</span>")
        self.assertFalse(html_report.valid)
        self.assertIn("html_markup", {i.code for i in html_report.issues})

        digit_report = validate_arabic_quran_text(1, 1, f"1 {verse.text_uthmani}")
        self.assertFalse(digit_report.valid)
        self.assertIn("disallowed_digit", {i.code for i in digit_report.issues})

        zw_report = validate_arabic_quran_text(1, 1, f"{verse.text_uthmani}\u200b")
        self.assertFalse(zw_report.valid)
        self.assertIn("verse_integrity_error", {i.code for i in zw_report.issues})

        multiline_report = validate_arabic_quran_text(1, 1, f"{verse.text_uthmani}\n{verse.text_uthmani}")
        self.assertFalse(multiline_report.valid)
        self.assertIn("atomicity_violation", {i.code for i in multiline_report.issues})


if __name__ == "__main__":
    unittest.main()
