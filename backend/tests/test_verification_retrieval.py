"""Tests for verified multi-source evidence retrieval with safety guards (T061)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.verification import (  # noqa: E402
    classify_verified_intent,
    retrieve_verified_evidence,
)
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class VerificationEvidenceRetrieverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_emergency_suppresses_all_evidence_retrieval(self) -> None:
        intent = classify_verified_intent("Saya mengalami nyeri dada hebat dan sesak napas")
        bundle = retrieve_verified_evidence(
            "Saya mengalami nyeri dada hebat dan sesak napas",
            intent,
            corpus=self.corpus,
        )
        self.assertTrue(bundle.suppressed_for_safety)
        self.assertEqual(bundle.items, ())
        self.assertFalse(bundle.has_primary_dalil)
        self.assertFalse(bundle.has_health_evidence)

    def test_retrieves_verified_quran_verse_hadith_and_health_article(self) -> None:
        quran_q = "Bagaimana QS 2:168 tentang makanan yang baik?"
        q_bundle = retrieve_verified_evidence(
            quran_q,
            classify_verified_intent(quran_q),
            corpus=self.corpus,
        )
        self.assertTrue(q_bundle.has_primary_dalil)
        self.assertTrue(any(i.evidence_id == "quran:2:168" for i in q_bundle.items))

        hadith_q = "Apa hadits tentang niat?"
        h_bundle = retrieve_verified_evidence(
            hadith_q,
            classify_verified_intent(hadith_q),
            corpus=self.corpus,
        )
        self.assertTrue(h_bundle.has_primary_dalil)
        self.assertTrue(any(i.evidence_type == "hadith" for i in h_bundle.items))

        sleep_q = "Bagaimana menjaga tidur dan energi harian?"
        s_bundle = retrieve_verified_evidence(
            sleep_q,
            classify_verified_intent(sleep_q),
            corpus=self.corpus,
        )
        self.assertTrue(s_bundle.has_health_evidence)
        self.assertFalse(s_bundle.suppressed_for_safety)


if __name__ == "__main__":
    unittest.main()
