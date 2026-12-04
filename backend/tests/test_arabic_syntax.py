"""Tests for Arabic syntax (ilmu nahwu) & i'rab claim verification (T055)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import verify_case_claim, verify_verse_nahwu  # noqa: E402
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class ArabicSyntaxNahwuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_verify_verse_nahwu_and_case_claims(self) -> None:
        roles_1_1 = verify_verse_nahwu(self.corpus, 1, 1)
        self.assertEqual(len(roles_1_1), 4)
        for role in roles_1_1:
            self.assertEqual(role.case_role, "GEN")
            self.assertEqual(role.case_label_id, "majrur (jar)")

        roles_1_2 = verify_verse_nahwu(self.corpus, 1, 2)
        self.assertGreaterEqual(len(roles_1_2), 2)
        self.assertEqual(roles_1_2[0].case_role, "NOM")
        self.assertEqual(roles_1_2[0].case_label_id, "marfu' (rafa')")

        ok_alias = verify_case_claim(self.corpus, 1, 1, 1, "majrur")
        self.assertTrue(ok_alias.supported)

        ok_nom = verify_case_claim(self.corpus, 1, 2, 1, "rafa'")
        self.assertTrue(ok_nom.supported)

        bad_claim = verify_case_claim(self.corpus, 1, 2, 1, "manshub")
        self.assertFalse(bad_claim.supported)
        self.assertEqual(bad_claim.expected_case, "NOM")


if __name__ == "__main__":
    unittest.main()
