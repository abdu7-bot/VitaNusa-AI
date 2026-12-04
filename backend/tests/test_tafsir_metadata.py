"""Tests for tafsir & scholar source metadata registry and validation (T044)."""

from pathlib import Path
import sqlite3
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.islamic import (  # noqa: E402
    CANONICAL_TAFSIR_REGISTRY,
    TafsirSourceMetadata,
    VerifiedTafsirEntry,
    resolve_tafsir_metadata,
    validate_tafsir_entry_metadata,
)


class TafsirMetadataTests(unittest.TestCase):
    def test_canonical_registry_lookup_by_id_title_and_scholar(self) -> None:
        self.assertGreaterEqual(len(CANONICAL_TAFSIR_REGISTRY), 6)
        by_id = resolve_tafsir_metadata("tafsir_ibn_kathir")
        self.assertIsNotNone(by_id)
        assert by_id is not None
        self.assertEqual(by_id.methodology, "bil_matsur")

        by_hyphen = resolve_tafsir_metadata("tafsir-al-qurtubi")
        self.assertIsNotNone(by_hyphen)
        assert by_hyphen is not None
        self.assertEqual(by_hyphen.source_id, "tafsir_al_qurtubi")

        by_scholar = resolve_tafsir_metadata("ath-Thabari")
        self.assertIsNotNone(by_scholar)
        assert by_scholar is not None
        self.assertEqual(by_scholar.source_id, "tafsir_at_tabari")

        self.assertIsNone(resolve_tafsir_metadata("kitab-tidak-terdaftar"))

    def test_rejects_invalid_methodology_or_unreviewed_verified_flag(self) -> None:
        with self.assertRaises(ValueError):
            TafsirSourceMetadata(
                source_id="tafsir_custom",
                book_title="Contoh Kitab",
                scholar_name="Fulan",
                era_hijri="400 H",
                methodology="unsupported_method",
                language="ar",
                madhhab_affiliation="Umum",
                verification_status="unverified",
                verified_by=None,
            )

        with self.assertRaises(ValueError):
            TafsirSourceMetadata(
                source_id="tafsir_custom",
                book_title="Contoh Kitab",
                scholar_name="Fulan",
                era_hijri="400 H",
                methodology="tahlili",
                language="ar",
                madhhab_affiliation="Umum",
                verification_status="verified",
                verified_by="",
            )

    def test_validate_tafsir_entry_metadata_and_sqlite_table_integrity(self) -> None:
        valid_entry = VerifiedTafsirEntry(
            entry_id="ibnkathir-2-168",
            surah_number=2,
            ayah_start=168,
            ayah_end=168,
            book_title="Tafsir al-Qur'an al-'Azhim",
            scholar_name="Imam Isma'il ibn Katsir",
            entry_type="ringkasan_terkurasi",
            content_text="Seruan mengonsumsi makanan halal lagi baik (thayyib).",
            lang="id",
            source_id="tafsir_ibn_kathir",
        )
        ok, errs = validate_tafsir_entry_metadata(valid_entry)
        self.assertTrue(ok)
        self.assertEqual(errs, ())

        invalid_entry = VerifiedTafsirEntry(
            entry_id="",
            surah_number=115,
            ayah_start=10,
            ayah_end=5,
            book_title="",
            scholar_name="Anonim",
            entry_type="catatan",
            content_text="",
            lang="id",
            source_id="",
        )
        ok_bad, errs_bad = validate_tafsir_entry_metadata(invalid_entry)
        self.assertFalse(ok_bad)
        self.assertGreaterEqual(len(errs_bad), 4)

        # Check any existing rows in sqlite also satisfy metadata contract
        db_path = BACKEND_DIR / "data" / "islamic" / "islamic_core.sqlite"
        if db_path.is_file():
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT entry_id, surah_number, ayah_start, ayah_end, book_title, scholar_name, entry_type, content_text, lang, source_id FROM tafsir_entries"
            ).fetchall()
            conn.close()
            for r in rows:
                item = VerifiedTafsirEntry(**dict(r))
                row_ok, row_errs = validate_tafsir_entry_metadata(item)
                self.assertTrue(row_ok, f"Bad SQLite tafsir row {r['entry_id']}: {row_errs}")


if __name__ == "__main__":
    unittest.main()
