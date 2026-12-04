"""Tests for cross-source conflict detection across Islamic evidence layers (T046)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.islamic import (  # noqa: E402
    ScholarlyClaim,
    VerifiedHadith,
    VerifiedVerse,
    VerseTranslation,
    run_conflict_detection,
)


def _verse(source_id: str, text: str, sha: str) -> VerifiedVerse:
    return VerifiedVerse(
        surah_number=1,
        ayah_number=1,
        surah_name_arabic="الفاتحة",
        surah_name_latin="Al-Fatihah",
        surah_name_id="Pembukaan",
        text_uthmani=text,
        text_imlaei_normalized=text,
        verse_source_id=source_id,
        verse_sha256=sha,
        translations=(
            VerseTranslation(
                lang="id",
                translator_id="kemenag-ri",
                translation_text="Dengan nama Allah.",
                footnote=None,
                source_id="tanzil-kemenag-id",
            ),
        ),
    )


def _hadith(grade: str, grader: str, matan: str) -> VerifiedHadith:
    return VerifiedHadith(
        hadith_id=f"bukhari-1-{grader}",
        collection="bukhari",
        book_name="Wahyu",
        hadith_number="1",
        matan_arabic=matan,
        sanad_summary=None,
        translation_id="Sesungguhnya amal tergantung niat.",
        grade=grade,
        grader_source=grader,
        takhrij_notes="Catatan uji",
        source_id="hadith-bukhari",
    )


class IslamicConflictDetectorTests(unittest.TestCase):
    def test_detects_all_four_conflict_types_and_blocking_flags(self) -> None:
        v1 = _verse("tanzil-uthmani", "بِسْمِ اللَّهِ", "a" * 64)
        v2 = _verse("alt-source", "بِسْمِ الرَّحْمَٰنِ", "b" * 64)

        h1 = _hadith("shahih", "Penilai A", "إنما الأعمال بالنيات")
        h2 = _hadith("maudhu", "Penilai B", "إنما الأعمال بالنيات")
        h3 = _hadith("shahih", "Penilai C", "متن مختلف قليلا")

        c1 = ScholarlyClaim(
            topic_slug="topik_a",
            epistemic_level="ijma",
            summary="Pendapat konsensus A",
            scholar_or_madhhab="Ijma'",
            citation_ref="Kitab 1",
        )
        c2 = ScholarlyClaim(
            topic_slug="topik_a",
            epistemic_level="ikhtilaf",
            summary="Pendapat berbeda B",
            scholar_or_madhhab="Ulama B",
            citation_ref="Kitab 2",
        )
        d1 = ScholarlyClaim(
            topic_slug="topik_b",
            epistemic_level="ikhtilaf",
            summary="Pandangan pertama",
            scholar_or_madhhab="Mazhab A",
            citation_ref="Kitab 3",
        )
        d2 = ScholarlyClaim(
            topic_slug="topik_b",
            epistemic_level="ikhtilaf",
            summary="Pandangan kedua",
            scholar_or_madhhab="Mazhab B",
            citation_ref="Kitab 4",
        )

        report = run_conflict_detection(
            verses=[v1, v2],
            hadiths=[h1, h2, h3],
            positions=[c1, c2, d1, d2],
        )
        self.assertTrue(report.has_blocking_conflicts)
        conflict_types = {c.conflict_type for c in report.conflicts}
        self.assertEqual(
            conflict_types,
            {"text_mismatch", "grade_conflict", "epistemic_conflict", "ruling_divergence"},
        )

    def test_clean_consistent_sources_produce_zero_conflicts(self) -> None:
        v1 = _verse("tanzil-uthmani", "بِسْمِ اللَّهِ", "a" * 64)
        v2 = _verse("tanzil-uthmani", "بِسْمِ اللَّهِ", "a" * 64)
        h1 = _hadith("shahih", "Penilai A", "إنما الأعمال بالنيات")
        h2 = _hadith("shahih", "Penilai B", "إنما الأعمال بالنيات")
        p1 = ScholarlyClaim(
            topic_slug="ikhlas",
            epistemic_level="ijma",
            summary="Wajibnya niat ikhlas.",
            scholar_or_madhhab="Konsensus Ulama",
            citation_ref="Al-Mughni",
        )

        report = run_conflict_detection(verses=[v1, v2], hadiths=[h1, h2], positions=[p1])
        self.assertFalse(report.has_blocking_conflicts)
        self.assertEqual(report.conflicts, ())
        self.assertEqual(report.checked_items, 5)


if __name__ == "__main__":
    unittest.main()
