"""Metadata completeness & quality gate audit tests for hadiths corpus (T043)."""

from pathlib import Path
import sqlite3
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class HadithMetadataAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data_dir = BACKEND_DIR / "data" / "islamic"
        cls.db_path = cls.data_dir / "islamic_core.sqlite"
        cls.corpus = open_local_corpus_or_skip(cls.data_dir)
        cls.conn = sqlite3.connect(f"file:{cls.db_path}?mode=ro", uri=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.conn.close()
        cls.corpus.close()

    def test_all_hadith_rows_have_mandatory_core_metadata(self) -> None:
        row = self.conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN COALESCE(TRIM(collection), '') = '' THEN 1 ELSE 0 END),
                SUM(CASE WHEN COALESCE(TRIM(hadith_number), '') = '' THEN 1 ELSE 0 END),
                SUM(CASE WHEN COALESCE(TRIM(matan_arabic), '') = '' THEN 1 ELSE 0 END),
                SUM(CASE WHEN COALESCE(TRIM(translation_id), '') = '' THEN 1 ELSE 0 END),
                SUM(CASE WHEN COALESCE(TRIM(grade), '') = '' THEN 1 ELSE 0 END),
                SUM(CASE WHEN COALESCE(TRIM(grader_source), '') = '' THEN 1 ELSE 0 END),
                SUM(CASE WHEN COALESCE(TRIM(takhrij_notes), '') = '' THEN 1 ELSE 0 END),
                SUM(CASE WHEN COALESCE(TRIM(source_id), '') = '' THEN 1 ELSE 0 END)
            FROM hadiths
            """
        ).fetchone()
        self.assertGreaterEqual(row[0], 29000)
        for missing_count in row[1:]:
            self.assertEqual(missing_count, 0)

    def test_no_dhaif_maudhu_or_unknown_is_approved(self) -> None:
        bad_approved = self.conn.execute(
            """
            SELECT COUNT(*)
            FROM hadiths
            WHERE review_status = 'approved'
              AND LOWER(grade) NOT IN ('shahih', 'hasan')
            """
        ).fetchone()[0]
        self.assertEqual(bad_approved, 0)

        approved_count = self.conn.execute(
            "SELECT COUNT(*) FROM hadiths WHERE review_status = 'approved'"
        ).fetchone()[0]
        self.assertGreaterEqual(approved_count, 24000)

    def test_runtime_hadith_search_returns_only_quality_gated_entries(self) -> None:
        hits = self.corpus.search_hadiths("niat", limit=15)
        self.assertGreaterEqual(len(hits), 1)
        for hadith in hits:
            self.assertIn(hadith.grade.lower(), {"shahih", "hasan"})
            self.assertTrue(hadith.collection.strip())
            self.assertTrue(hadith.hadith_number.strip())
            self.assertTrue(hadith.matan_arabic.strip())
            self.assertTrue(hadith.grader_source.strip())
            self.assertTrue(hadith.source_id.strip())


if __name__ == "__main__":
    unittest.main()
