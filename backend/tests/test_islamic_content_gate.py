from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.islamic import (
    CorpusIntegrityError,
    IslamicCorpus,
    compute_file_sha256,
    compute_verse_sha256,
)
from app.main import app, validate_islamic_corpus_on_startup

from tests.test_islamic_m2_m3_api import DDL_M1_M2_M3, SYNTHETIC_ARABIC_1


def _make_corpus_with_overrides(
    root: Path,
    *,
    extra_sql: str = "",
) -> Path:
    db_path = root / "islamic_core.sqlite"
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(DDL_M1_M2_M3)
        conn.execute(
            """
            INSERT INTO sources_manifest VALUES (
                'tanzil-uthmani', 'quran_text', 'Tanzil Test', 'Tanzil Project',
                'uthmani', 'Tanzil Verbatim License (CC-BY-ND 3.0)', 'Verbatim',
                'https://tanzil.net', ?, 'Pemilik Repository VitaNusa (Human Owner)',
                '2026-12-02T00:00:00Z', 'active'
            )
            """,
            ("a" * 64,),
        )
        conn.execute(
            """
            INSERT INTO sources_manifest VALUES (
                'tanzil-kemenag-id', 'quran_translation', 'Kemenag Test', 'Kemenag RI',
                'id.indonesian', 'Attribution', 'Separate',
                'https://tanzil.net', ?, 'Pemilik Repository VitaNusa (Human Owner)',
                '2026-12-02T00:00:00Z', 'active'
            )
            """,
            ("b" * 64,),
        )
        conn.execute(
            "INSERT INTO surahs VALUES (2, 'تجربة', 'Al-Baqarah', 'Al-Baqarah', 'madaniyah', 286)"
        )
        vsha = compute_verse_sha256(2, 168, SYNTHETIC_ARABIC_1)
        conn.execute(
            "INSERT INTO quran_verses VALUES (2, 168, ?, 'تجربة', 'tanzil-uthmani', ?)",
            (SYNTHETIC_ARABIC_1, vsha),
        )
        conn.execute(
            "INSERT INTO quran_translations VALUES (2, 168, 'id', 'kemenag-ri', 'Terjemahan halal.', NULL, 'tanzil-kemenag-id')"
        )
        if extra_sql:
            conn.executescript(extra_sql)
        conn.commit()
    finally:
        conn.close()

    manifest = {
        "schema_version": "m3-v1",
        "sqlite_filename": "islamic_core.sqlite",
        "sqlite_sha256": compute_file_sha256(db_path),
        "created_at": "2026-12-02T00:00:00Z",
        "verified_by": "Pemilik Repository VitaNusa (Human Owner)",
    }
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root


class IslamicContentAndLicenseGateTests(unittest.TestCase):
    def test_valid_corpus_passes_content_and_license_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_corpus_with_overrides(Path(tmp))
            with IslamicCorpus.open(root) as corpus:
                report = corpus.audit_content_and_licenses(strict_human_reviewer=True)
                self.assertEqual(report.license_audit, "passed")
                self.assertEqual(report.active_sources, 2)
                self.assertEqual(report.verified_verses, 1)
                self.assertEqual(report.approved_tafsir, 0)

    def test_unlicensed_tafsir_content_fails_closed_even_when_sqlite_hash_matches(self) -> None:
        extra = """
        INSERT INTO sources_manifest VALUES (
            'unlicensed-tafsir', 'tafsir', 'Unlicensed Scrape', 'Unknown', '1.0',
            'Proprietary / All Rights Reserved', 'Not cleared',
            'https://example.invalid/tafsir', 'cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc',
            'Pemilik Repository VitaNusa (Human Owner)', '2026-12-02T00:00:00Z', 'active'
        );
        INSERT INTO tafsir_entries VALUES (
            't1', 2, 168, 168, 'Kitab Tanpa Izin', 'Penulis', 'tafsir',
            'Penjelasan tafsir tanpa lisensi sah.', 'id', 'unlicensed-tafsir',
            'approved', 'Pemilik Repository VitaNusa (Human Owner)', '2026-12-02T00:00:00Z'
        );
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_corpus_with_overrides(Path(tmp), extra_sql=extra)
            with IslamicCorpus.open(root) as corpus:
                with self.assertRaises(CorpusIntegrityError):
                    corpus.audit_content_and_licenses(strict_human_reviewer=True)

            with patch.dict(
                os.environ,
                {
                    "VITANUSA_ISLAMIC_CORPUS_DIR": str(root),
                    "VITANUSA_REQUIRE_ISLAMIC_CORPUS": "true",
                },
            ):
                with self.assertRaises(RuntimeError):
                    validate_islamic_corpus_on_startup(app)

            with patch.dict(
                os.environ,
                {
                    "VITANUSA_ISLAMIC_CORPUS_DIR": str(root),
                    "VITANUSA_REQUIRE_ISLAMIC_CORPUS": "false",
                },
            ):
                with TestClient(app) as client:
                    res = client.get("/health")
                    self.assertEqual(res.status_code, 200)
                    body = res.json()
                    self.assertEqual(body["islamicCorpus"], "unavailable")
                    self.assertIsNone(body["islamicCorpusAudit"])

    def test_bot_verified_approved_tafsir_or_dhaif_approved_hadith_fails_closed(self) -> None:
        bot_tafsir = """
        INSERT INTO sources_manifest VALUES (
            'open-tafsir', 'tafsir', 'Open Tafsir', 'Ulama', '1.0',
            'Public Domain', 'Open license',
            'https://example.org/tafsir', 'dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd',
            'Pemilik Repository VitaNusa (Human Owner)', '2026-12-02T00:00:00Z', 'active'
        );
        INSERT INTO tafsir_entries VALUES (
            't2', 2, 168, 168, 'Tafsir Terbuka', 'Ulama', 'tafsir',
            'Catatan tafsir.', 'id', 'open-tafsir',
            'approved', 'render-build-pipeline', '2026-12-02T00:00:00Z'
        );
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_corpus_with_overrides(Path(tmp), extra_sql=bot_tafsir)
            with IslamicCorpus.open(root) as corpus:
                with self.assertRaises(CorpusIntegrityError):
                    corpus.audit_content_and_licenses(strict_human_reviewer=True)

        bad_hadith = """
        INSERT INTO sources_manifest VALUES (
            'hadith-abudawud', 'hadith', 'Sunan', 'Imam', '1.0',
            'Public Domain', 'Open license',
            'https://example.org/hadith', 'eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee',
            'Pemilik Repository VitaNusa (Human Owner)', '2026-12-02T00:00:00Z', 'active'
        );
        INSERT INTO hadiths VALUES (
            'abudawud:999', 'abudawud', 'Sunan', '999',
            'تجربة حديث ضعيف', NULL, 'Terjemahan hadits lemah.', 'dhaif', 'Albani', 'Daif',
            'hadith-abudawud', 'approved', 'Pemilik Repository VitaNusa (Human Owner)', '2026-12-02T00:00:00Z'
        );
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_corpus_with_overrides(Path(tmp), extra_sql=bad_hadith)
            with IslamicCorpus.open(root) as corpus:
                with self.assertRaises(CorpusIntegrityError):
                    corpus.audit_content_and_licenses(strict_human_reviewer=True)


if __name__ == "__main__":
    unittest.main()
