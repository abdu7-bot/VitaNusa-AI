"""Governance tests for Islamic corpus backup & recovery drill script (T074)."""

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.test_backup_recovery import run_backup_recovery_drill  # noqa: E402


class BackupRecoveryDrillTests(unittest.TestCase):
    @unittest.skipUnless(
        (REPO_ROOT / "backend" / "data" / "islamic" / "islamic_core.sqlite").is_file(),
        "Local built Islamic SQLite corpus is not present in clean CI checkout.",
    )
    def test_snapshot_online_backup_and_tamper_rejection_pass(self) -> None:
        report = run_backup_recovery_drill()
        self.assertEqual(report["status"], "passed")
        self.assertTrue(report["snapshotVerified"])
        self.assertEqual(report["onlineBackupQuickCheck"], "ok")
        self.assertEqual(report["rowCounts"]["surahs"], 114)
        self.assertEqual(report["rowCounts"]["quran_verses"], 6236)
        self.assertEqual(report["rowCounts"]["quran_word_morphology"], 77429)
        self.assertGreaterEqual(report["rowCounts"]["hadiths"], 29000)
        self.assertTrue(report["tamperRejected"])


if __name__ == "__main__":
    unittest.main()
