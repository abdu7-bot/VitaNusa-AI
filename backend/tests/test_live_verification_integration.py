"""Integration tests for live P5 Arabic verification & P6 safety gate in FastAPI (T083)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app
from tests.corpus_test_helpers import require_local_corpus_db


class LiveVerificationIntegrationTests(unittest.TestCase):
    """Verify P5 + P6 are wired into /ask and POST /arabic/verify."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_ask_returns_verification_summary_and_preserves_rule_based_safety(self) -> None:
        with patch.dict(os.environ, {"LOCAL_LLM_MODE": "disabled", "LOCAL_LLM_ASK_ENABLED": "false"}, clear=False):
            response = self.client.post(
                "/ask",
                json={"question": "Bagaimana cara menjaga kualitas tidur yang sehat?"},
            )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        summary = payload.get("verificationSummary")
        self.assertIsNotNone(summary)
        self.assertIn(summary["action"], {"release", "qualify", "block_and_replace"})
        self.assertIn("uncertaintyLevel", summary)
        self.assertGreaterEqual(summary["evidenceCount"], 0)

    def test_ask_replaces_unsafe_llm_hallucination_with_p6_gate(self) -> None:
        unsafe_llm_answer = (
            "Beli produk herbal ajaib sekarang atau checkout promo Rp 150.000, lalu minum dosis 500 mg untuk diagnosis pasti nyeri dada."
        )
        with patch("app.main._generate_llm_answer", new=AsyncMock(return_value=(unsafe_llm_answer, "ollama"))):
            response = self.client.post(
                "/ask",
                json={"question": "Saya mengalami nyeri dada hebat dan sesak napas mendadak, tolong!"},
            )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        summary = payload.get("verificationSummary")
        self.assertIsNotNone(summary)
        self.assertFalse(summary["approved"])
        self.assertEqual(summary["action"], "block_and_replace")
        self.assertNotIn("herbal ajaib", payload["answer"].lower())
        self.assertNotIn("150.000", payload["answer"])
        self.assertTrue(len(summary["blockingReasons"]) > 0)

    def test_arabic_verify_endpoint_success_and_validation_errors(self) -> None:
        require_local_corpus_db()
        ok_response = self.client.post(
            "/arabic/verify",
            json={
                "textArabic": "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ",
                "surahNumber": 1,
                "ayahNumber": 1,
                "focusTermArabic": "ٱلرَّحِيمِ",
                "claimedMeaningId": "Maha Penyayang",
            },
        )
        self.assertEqual(ok_response.status_code, 200)
        data = ok_response.json()
        self.assertTrue(data["verified"])
        self.assertEqual(data["verseKey"], "1:1")
        self.assertEqual(data["confidenceLevel"], "high")
        self.assertEqual(data["exactMatchLevel"], "exact_uthmani")
        self.assertIn("رحم", data["roots"])
        self.assertGreater(len(data["provenanceSources"]), 0)

        partial_verse = self.client.post(
            "/arabic/verify",
            json={"textArabic": "بِسْمِ ٱللَّهِ", "surahNumber": 1},
        )
        self.assertEqual(partial_verse.status_code, 400)

        blank_arabic = self.client.post(
            "/arabic/verify",
            json={"textArabic": "   "},
        )
        self.assertEqual(blank_arabic.status_code, 400)


if __name__ == "__main__":
    unittest.main()
