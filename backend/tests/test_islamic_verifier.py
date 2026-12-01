from __future__ import annotations

import unittest

from app.islamic import (
    VerseAtomicityError,
    VerseIntegrityError,
    assert_single_verse_reference,
    compute_verse_sha256,
    reject_duplicate_verse_keys,
    validate_verse_key,
    verify_atomic_verse_text,
    verify_verse_integrity,
)

# Synthetic Arabic placeholder text (never real scripture fabricated in tests).
SYNTHETIC_ARABIC_A = "تجربة نص عربي موثق اول"
SYNTHETIC_ARABIC_B = "تجربة نص عربي موثق ثان"


class IslamicVerifierTests(unittest.TestCase):
    def test_valid_atomic_verse_passes_integrity_check(self) -> None:
        digest = compute_verse_sha256(2, 168, SYNTHETIC_ARABIC_A)
        verified = verify_verse_integrity(2, 168, f"  {SYNTHETIC_ARABIC_A}  ", digest)
        self.assertEqual(verified, SYNTHETIC_ARABIC_A)

    def test_single_harakat_tampering_fails_integrity(self) -> None:
        digest = compute_verse_sha256(2, 168, SYNTHETIC_ARABIC_A)
        tampered = SYNTHETIC_ARABIC_A + "\u064e"
        with self.assertRaises(VerseIntegrityError):
            verify_verse_integrity(2, 168, tampered, digest)

    def test_swapped_surah_ayah_key_with_same_text_fails_integrity(self) -> None:
        digest = compute_verse_sha256(2, 168, SYNTHETIC_ARABIC_A)
        with self.assertRaises(VerseIntegrityError):
            verify_verse_integrity(2, 172, SYNTHETIC_ARABIC_A, digest)

    def test_forbidden_zero_width_and_bidi_controls_fail_integrity(self) -> None:
        for control in ("\u200b", "\u200c", "\u200d", "\ufeff", "\u202e"):
            with self.subTest(control=f"U+{ord(control):04X}"):
                with self.assertRaises(VerseIntegrityError):
                    verify_atomic_verse_text(2, 168, f"{SYNTHETIC_ARABIC_A}{control}")

    def test_non_arabic_text_fails_integrity(self) -> None:
        with self.assertRaises(VerseIntegrityError):
            verify_atomic_verse_text(2, 168, "Plain Latin text only")

    def test_invalid_verse_keys_fail_atomicity(self) -> None:
        invalid_keys: list[tuple[object, object]] = [
            (0, 1),
            (115, 1),
            (2, 0),
            (2, 287),
            (True, 1),
            (2, False),
        ]
        for surah, ayah in invalid_keys:
            with self.subTest(surah=surah, ayah=ayah):
                with self.assertRaises(VerseAtomicityError):
                    validate_verse_key(surah, ayah)  # type: ignore[arg-type]

    def test_multiline_or_embedded_verse_end_ornament_with_text_fails_atomicity(self) -> None:
        multiline = f"{SYNTHETIC_ARABIC_A}\n{SYNTHETIC_ARABIC_B}"
        with self.assertRaises(VerseAtomicityError):
            verify_atomic_verse_text(2, 168, multiline)

        embedded = f"{SYNTHETIC_ARABIC_A} \u06dd {SYNTHETIC_ARABIC_B}"
        with self.assertRaises(VerseAtomicityError):
            verify_atomic_verse_text(2, 168, embedded)

        trailing_verse_number = f"{SYNTHETIC_ARABIC_A} \u06dd168"
        self.assertEqual(
            verify_atomic_verse_text(2, 168, trailing_verse_number),
            trailing_verse_number,
        )

    def test_merged_reference_labels_fail_and_single_reference_passes(self) -> None:
        assert_single_verse_reference("QS 2:168")
        for merged in ("QS 2:168-172", "2:168,172", "2:168 sampai 172"):
            with self.subTest(merged=merged):
                with self.assertRaises(VerseAtomicityError):
                    assert_single_verse_reference(merged)

    def test_reject_duplicate_verse_keys_allows_distinct_and_rejects_duplicates(self) -> None:
        distinct = reject_duplicate_verse_keys([(2, 168), (2, 172)])
        self.assertEqual(distinct, ((2, 168), (2, 172)))

        with self.assertRaises(VerseAtomicityError):
            reject_duplicate_verse_keys([(2, 168), (2, 168)])


if __name__ == "__main__":
    unittest.main()
