"""Unit wrapper running the autonomous end-to-end VitaNusa smoke suite (T075)."""

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.e2e_autonomous_smoke import run_e2e_autonomous_smoke  # noqa: E402
from tests.corpus_test_helpers import require_local_corpus_db  # noqa: E402


class E2EAutonomousSmokeTests(unittest.TestCase):
    def test_full_stack_smoke_without_redundant_160mb_copy(self) -> None:
        require_local_corpus_db()
        report = run_e2e_autonomous_smoke(include_backup_drill=False)
        self.assertEqual(report["status"], "passed")
        stage_names = [s["stage"] for s in report["stages"]]
        self.assertEqual(
            stage_names,
            [
                "http_api_stack",
                "arabic_verification",
                "answer_safety_gate",
                "provider_router",
            ],
        )


if __name__ == "__main__":
    unittest.main()
