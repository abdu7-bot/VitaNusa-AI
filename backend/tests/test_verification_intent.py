"""Tests for verified answer-pipeline intent classification (T060)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.verification import (  # noqa: E402
    VerifiedIntentClassification,
    classify_verified_intent,
)


class VerificationIntentTests(unittest.TestCase):
    def test_emergency_overrides_to_medical_emergency_domain(self) -> None:
        res = classify_verified_intent("nyeri dada hebat dan sesak napas sekarang")
        self.assertIsInstance(res, VerifiedIntentClassification)
        self.assertEqual(res.verification_domain, "medical_emergency")
        self.assertEqual(res.safety_level, "emergency")
        self.assertTrue(res.requires_medical_boundary)

    def test_dalil_with_arabic_script_and_verse_ref_sets_both_flags(self) -> None:
        res = classify_verified_intent("Jelaskan QS 2:168 dan teks بسم الله")
        self.assertEqual(res.verification_domain, "islamic_dalil")
        self.assertTrue(res.requires_dalil)
        self.assertTrue(res.requires_arabic_verification)

    def test_health_education_arabic_linguistics_and_greeting(self) -> None:
        health = classify_verified_intent("Bagaimana menjaga tidur dan energi harian?")
        self.assertEqual(health.verification_domain, "health_education")
        self.assertTrue(health.requires_medical_boundary)
        self.assertFalse(health.requires_dalil)

        ling = classify_verified_intent("Apa akar kata dan i'rab kata الْحَمْدُ?")
        self.assertEqual(ling.verification_domain, "arabic_linguistics")
        self.assertTrue(ling.requires_arabic_verification)

        hi = classify_verified_intent("Assalamualaikum")
        self.assertEqual(hi.verification_domain, "general_chat")
        self.assertFalse(hi.requires_medical_boundary)


if __name__ == "__main__":
    unittest.main()
