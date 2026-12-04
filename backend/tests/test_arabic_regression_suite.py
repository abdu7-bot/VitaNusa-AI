"""End-to-end Arabic verification regression suite covering T050-T058 & P4 validators (T071)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import (  # noqa: E402
    normalize_arabic_script,
    run_arabic_verification_pipeline,
    verify_case_claim,
    verify_word_sharf_claim,
)
from app.islamic import validate_arabic_quran_text  # noqa: E402
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class ArabicVerificationRegressionSuiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_canonical_key_verses_achieve_high_confidence_across_full_pipeline(self) -> None:
        for surah, ayah in ((1, 1), (1, 2), (2, 168), (2, 255), (112, 1)):
            verse = self.corpus.get_verse(surah, ayah)
            assert verse is not None
            report = validate_arabic_quran_text(
                surah,
                ayah,
                verse.text_uthmani,
                expected_sha256=verse.verse_sha256,
                corpus=self.corpus,
            )
            self.assertTrue(report.valid, f"Validator failed on {surah}:{ayah}: {report.issues}")
            self.assertTrue(report.canonical_match)

            res = run_arabic_verification_pipeline(
                self.corpus,
                text_arabic=verse.text_uthmani,
                surah_number=surah,
                ayah_number=ayah,
            )
            self.assertTrue(res.verified, f"Pipeline failed on {surah}:{ayah}: {res}")
            self.assertEqual(res.confidence_level, "high")
            self.assertGreaterEqual(res.confidence_score, 0.85)
            self.assertIn("tanzil-uthmani", res.provenance_sources)
            self.assertIn("quranic-arabic-corpus-v0.4", res.provenance_sources)

    def test_adversarial_scripts_tampering_and_false_linguistic_claims_fail_safely(self) -> None:
        verse = self.corpus.get_verse(2, 168)
        assert verse is not None

        for payload in (
            f"{verse.text_uthmani}\u200b",
            f"\u202e{verse.text_uthmani}",
        ):
            with self.assertRaises(ValueError):
                normalize_arabic_script(payload)
            q_rep = validate_arabic_quran_text(2, 168, payload, corpus=self.corpus)
            self.assertFalse(q_rep.valid)

        html_rep = validate_arabic_quran_text(
            2, 168, f"<b>{verse.text_uthmani}</b>", corpus=self.corpus
        )
        self.assertFalse(html_rep.valid)

        tampered = run_arabic_verification_pipeline(
            self.corpus,
            text_arabic=verse.text_uthmani[:-2] + "ل",
            surah_number=2,
            ayah_number=168,
        )
        self.assertFalse(tampered.verified)
        self.assertLess(tampered.confidence_score, 0.85)

        bad_sharf = verify_word_sharf_claim(
            self.corpus, 1, 1, 1, claimed_root="علم", claimed_pos="V"
        )
        self.assertFalse(bad_sharf.supported)

        bad_nahwu = verify_case_claim(self.corpus, 1, 2, 1, "ACC")
        self.assertFalse(bad_nahwu.supported)

        bad_sem = run_arabic_verification_pipeline(
            self.corpus,
            text_arabic=verse.text_uthmani,
            surah_number=2,
            ayah_number=168,
            focus_term_arabic="طَيِّبًا",
            claimed_meaning_id="racun berbahaya",
        )
        self.assertFalse(bad_sem.verified)
        self.assertGreaterEqual(len(bad_sem.warnings), 1)


if __name__ == "__main__":
    unittest.main()
