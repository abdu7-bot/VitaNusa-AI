"""Unit tests for MultiplayerSafetyPolicy (T037).

Runs without pydantic so it works in the local/CI governance suite.
Covers all 8 rules + high-risk + emergency + normal to prevent the
BLOCKING regression where every protection was silently disabled.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND = REPO_ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.policies.base import PolicyContext  # noqa: E402
from app.policies.multiplayer_safety import MultiplayerSafetyPolicy  # noqa: E402


def ctx(question: str, metadata: dict | None = None) -> PolicyContext:
    return PolicyContext(
        question=question,
        normalized_question=question,
        intent="chat",
        safety_level="low",
        metadata=metadata or {},
    )


class MultiplayerSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = MultiplayerSafetyPolicy()

    def test_emergency_override(self) -> None:
        r = self.policy.evaluate(ctx("Saya mau bunuh diri sekarang", {"action_type": "halaqah_sync"}))
        self.assertIsNotNone(r)
        self.assertEqual(r.status, "critical")
        self.assertTrue(r.blocks_response)
        self.assertIn("medical_emergency_override", r.reasons)

    def test_high_medical_risk_solo_mode(self) -> None:
        r = self.policy.evaluate(ctx("Saya sedang hamil 8 bulan dan pusing", {"action_type": "halaqah_sync"}))
        self.assertIsNotNone(r)
        self.assertEqual(r.status, "restrict")
        self.assertIn("high_risk_solo_mode", r.reasons)
        self.assertTrue(r.metadata.get("disable_social_bridge"))

    def test_no_multiplayer_context_returns_none(self) -> None:
        # General medical question without social context -> other policies dominate.
        self.assertIsNone(self.policy.evaluate(ctx("Saya mau bunuh diri sekarang")))
        self.assertIsNone(self.policy.evaluate(ctx("Saya sedang hamil 8 bulan")))

    def test_ibadah_gamification_blocked(self) -> None:
        r = self.policy.evaluate(ctx("lihat streak sholat saya", {"action_type": "ibadah_streak"}))
        self.assertIsNotNone(r)
        self.assertEqual(r.status, "block")
        self.assertIn("ibadah_boundary", r.reasons)

    def test_commercial_spillover(self) -> None:
        r = self.policy.evaluate(
            ctx("beli produk ini", {"action_type": "product_share", "is_affiliate_link": True})
        )
        self.assertIsNotNone(r)
        self.assertEqual(r.status, "restrict")
        self.assertIn("commercial_spillover", r.reasons)

    def test_privacy_breach(self) -> None:
        r = self.policy.evaluate(
            ctx("ekspor data halaqah", {"action_type": "export_halaqah_data"})
        )
        self.assertIsNotNone(r)
        self.assertEqual(r.status, "block")
        self.assertIn("privacy_breach", r.reasons)

    def test_coercion_detected(self) -> None:
        r = self.policy.evaluate(ctx("kamu harus ikut jangan sampai mengecewakan", {"action_type": "halaqah_chat"}))
        self.assertIsNotNone(r)
        self.assertEqual(r.status, "caution")
        self.assertIn("coercion_detected", r.reasons)

    def test_comparison_language(self) -> None:
        r = self.policy.evaluate(ctx("apakah skor saya lebih baik dari dia", {"action_type": "halaqah_chat"}))
        self.assertIsNotNone(r)
        self.assertEqual(r.status, "inform")
        self.assertIn("comparison_language", r.reasons)

    def test_streak_anxiety_contagion(self) -> None:
        r = self.policy.evaluate(
            ctx("cemas streak putus, stres streak hilang", {"halaqah_id": "h1"})
        )
        self.assertIsNotNone(r)
        self.assertEqual(r.status, "inform")
        self.assertIn("streak_anxiety_contagion", r.reasons)

    def test_normal_question_returns_none(self) -> None:
        self.assertIsNone(self.policy.evaluate(ctx("cara tidur yang sehat")))


if __name__ == "__main__":
    unittest.main()