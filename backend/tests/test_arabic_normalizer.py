"""Tests for Arabic Unicode & script normalization engine (T050)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import ArabicNormalizationResult, normalize_arabic_script  # noqa: E402


class ArabicNormalizerTests(unittest.TestCase):
    def test_normalization_strips_tatweel_diacritics_and_unifies_variants(self) -> None:
        raw = "بِسْمِ\u0640 \u0671\u0644\u0644\u0651\u064e\u0647\u0650   \u0623\u064e\u062d\u0652\u0645\u064e\u062f \u0639\u0644\u0649 \u0631\u062d\u0645\u0629"
        res = normalize_arabic_script(
            raw,
            normalize_alef=True,
            normalize_yaa=True,
            normalize_taa_marbuta=True,
        )
        self.assertIsInstance(res, ArabicNormalizationResult)
        self.assertNotIn("\u0640", res.without_tatweel)
        self.assertGreater(res.removed_diacritics_count, 5)
        self.assertIn("الله", res.search_key)
        self.assertIn("احمد", res.search_key)
        self.assertIn("علي", res.search_key)
        self.assertIn("رحمه", res.search_key)

    def test_strip_diacritics_flag_and_control_codepoint_rejection(self) -> None:
        stripped = normalize_arabic_script("ٱلْحَمْدُ لِلَّهِ", strip_diacritics=True)
        self.assertEqual(stripped.without_tatweel, stripped.without_diacritics)

        with self.assertRaises(ValueError):
            normalize_arabic_script("بِسْمِ\u200b اللَّهِ")

        with self.assertRaises(ValueError):
            normalize_arabic_script("\ufeffاللَّهِ")


if __name__ == "__main__":
    unittest.main()
