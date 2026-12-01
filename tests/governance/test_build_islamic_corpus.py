from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
BACKEND_DIR = REPO_ROOT / "backend"
for path in (SCRIPTS_DIR, BACKEND_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import build_islamic_corpus as builder  # noqa: E402
from app.islamic import IslamicCorpus  # noqa: E402

SYNTHETIC_ARABIC_1 = "تجربة نص عربي موثق اول"
SYNTHETIC_ARABIC_2 = "تجربة نص عربي موثق ثان"


def _write_synthetic_sources(
    src_dir: Path,
    *,
    uthmani_lines: list[str] | None = None,
    id_lines: list[str] | None = None,
) -> None:
    src_dir.mkdir(parents=True, exist_ok=True)
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<quran type="metadata" version="1.0">\n'
        "  <suras>\n"
        '    <sura index="1" ayas="2" name="تجربة" tname="Al-Test" ename="Test" type="Meccan" />\n'
        "  </suras>\n"
        "</quran>\n"
    )
    (src_dir / "quran-data.xml").write_text(xml, encoding="utf-8")
    default_uthmani = [
        f"1|1|{SYNTHETIC_ARABIC_1}",
        f"1|2|{SYNTHETIC_ARABIC_2}",
    ]
    default_simple = [
        f"1|1|{SYNTHETIC_ARABIC_1}",
        f"1|2|{SYNTHETIC_ARABIC_2}",
    ]
    default_id = [
        "1|1|Terjemahan sintetis satu.",
        "1|2|Terjemahan sintetis dua.",
    ]
    (src_dir / "quran-uthmani.txt").write_text(
        "\n".join(uthmani_lines if uthmani_lines is not None else default_uthmani) + "\n",
        encoding="utf-8",
    )
    (src_dir / "quran-simple-clean.txt").write_text(
        "\n".join(default_simple) + "\n",
        encoding="utf-8",
    )
    (src_dir / "id.indonesian.txt").write_text(
        "\n".join(id_lines if id_lines is not None else default_id) + "\n",
        encoding="utf-8",
    )


class BuildIslamicCorpusTests(unittest.TestCase):
    def test_strict_mode_rejects_partial_corpus_without_creating_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(src)

            rc = builder.main(["--source-dir", str(src), "--output-dir", str(out)])
            self.assertNotEqual(rc, 0)
            self.assertFalse(out.exists())

    def test_allow_partial_builds_verified_corpus_readable_by_islamic_corpus(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(src)

            rc = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertEqual(rc, 0)
            self.assertTrue((out / "islamic_core.sqlite").is_file())
            self.assertTrue((out / "manifest.json").is_file())

            with IslamicCorpus.open(out) as corpus:
                v1 = corpus.get_verse(1, 1, lang="id")
                v2 = corpus.get_verse(1, 2, lang="id")
                assert v1 is not None and v2 is not None
                self.assertEqual(v1.text_uthmani, SYNTHETIC_ARABIC_1)
                self.assertEqual(v1.translations[0].translation_text, "Terjemahan sintetis satu.")
                self.assertEqual(v2.text_uthmani, SYNTHETIC_ARABIC_2)

    def test_duplicate_key_or_mismatched_translation_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(
                src,
                id_lines=["1|1|Terjemahan satu."],  # Missing 1|2
            )
            rc = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertNotEqual(rc, 0)
            self.assertFalse(out.exists())

            _write_synthetic_sources(
                src,
                uthmani_lines=[
                    f"1|1|{SYNTHETIC_ARABIC_1}",
                    f"1|1|{SYNTHETIC_ARABIC_2}",
                ],
            )
            rc_dup = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertNotEqual(rc_dup, 0)
            self.assertFalse(out.exists())

    def test_forbidden_zero_width_control_character_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(
                src,
                uthmani_lines=[
                    f"1|1|{SYNTHETIC_ARABIC_1}\u200b",
                    f"1|2|{SYNTHETIC_ARABIC_2}",
                ],
            )
            rc = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertNotEqual(rc, 0)
            self.assertFalse(out.exists())

    def test_fts5_translation_index_is_populated_and_queryable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(src)

            rc = builder.main(
                ["--source-dir", str(src), "--output-dir", str(out), "--allow-partial"]
            )
            self.assertEqual(rc, 0)

            conn = sqlite3.connect(out / "islamic_core.sqlite")
            try:
                rows = conn.execute(
                    "SELECT surah_number, ayah_number FROM quran_translations_fts WHERE quran_translations_fts MATCH 'sintetis'"
                ).fetchall()
            finally:
                conn.close()
            self.assertEqual(rows, [(1, 1), (1, 2)])

    def test_buckwalter_and_morphology_file_build(self) -> None:
        self.assertEqual(builder.buckwalter_to_arabic("rHm"), "رحم")
        self.assertEqual(builder.buckwalter_to_arabic("bi"), "بِ")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(src)
            morph_file = src / "quranic-corpus-morphology-0.4.txt"
            morph_file.write_text(
                "\n".join(
                    [
                        "# Synthetic test subset",
                        "LOCATION\tFORM\tTAG\tFEATURES",
                        "(1:1:1:1)\tbi\tP\tPREFIX|bi+",
                        "(1:1:1:2)\tsomi\tN\tSTEM|POS:N|LEM:{som|ROOT:smw|M|GEN",
                        "(1:2:1:1)\tr~aHiymi\tADJ\tSTEM|POS:ADJ|LEM:r~aHiym|ROOT:rHm|MS|GEN",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            rc = builder.main(
                [
                    "--source-dir",
                    str(src),
                    "--morphology-file",
                    str(morph_file),
                    "--output-dir",
                    str(out),
                    "--allow-partial",
                ]
            )
            self.assertEqual(rc, 0)

            with IslamicCorpus.open(out) as corpus:
                words = corpus.get_verse_morphology(1, 1)
                self.assertEqual(len(words), 1)
                self.assertEqual(words[0].root_arabic, "سمو")
                self.assertEqual(words[0].pos_tag, "N")
                self.assertEqual(words[0].syntax_role, "GEN")
                self.assertEqual(len(words[0].segments), 2)

                rhm = corpus.find_by_root("رحم")
                self.assertEqual(len(rhm), 1)
                self.assertEqual((rhm[0].surah_number, rhm[0].ayah_number), (1, 2))

    def test_hadith_directory_requires_curation_and_classifies_kutubus_sittah_conservatively(self) -> None:
        manifest_path = REPO_ROOT / "docs" / "architecture" / "hadith-curation-manifest.json"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            hadith_dir = root / "hadith"
            out_unverified = root / "out-unverified"
            out_curated = root / "out-curated"
            _write_synthetic_sources(src)
            hadith_dir.mkdir(parents=True, exist_ok=True)

            for col in ("bukhari", "muslim"):
                ara = {
                    "metadata": {"name": col.title(), "sections": {"1": "Kitab Awal"}},
                    "hadiths": [
                        {"hadithnumber": 1, "text": f"تجربة متن حديث {col}", "reference": {"book": 1, "hadith": 1}},
                        {"hadithnumber": 2, "text": "", "reference": {"book": 1, "hadith": 2}},
                    ],
                }
                ind = {
                    "metadata": {"name": col.title(), "sections": {"1": "Kitab Awal"}},
                    "hadiths": [
                        {"hadithnumber": 1, "text": f"Terjemahan hadits sintetis tentang niat {col}.", "reference": {"book": 1, "hadith": 1}},
                        {"hadithnumber": 2, "text": "Harus dilewati karena matan Arab kosong.", "reference": {"book": 1, "hadith": 2}},
                    ],
                }
                (hadith_dir / f"ara-{col}.min.json").write_text(json.dumps(ara), encoding="utf-8")
                (hadith_dir / f"ind-{col}.min.json").write_text(json.dumps(ind), encoding="utf-8")

            (hadith_dir / "ara-abudawud.min.json").write_text(
                json.dumps(
                    {
                        "metadata": {"sections": {"1": "Sunan"}},
                        "hadiths": [
                            {"hadithnumber": 10, "text": "تجربة حديث صحيح سنن"},
                            {"hadithnumber": 11, "text": "تجربة حديث حسن صحيح"},
                            {"hadithnumber": 12, "text": "تجربة حديث مختلف فيه"},
                            {"hadithnumber": 13, "text": "تجربة حديث موضوع"},
                            {"hadithnumber": 14, "text": "تجربة حديث بلا درجة"},
                            {"hadithnumber": 15, "text": "تجربة حديث مقيم واحد"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (hadith_dir / "ind-abudawud.min.json").write_text(
                json.dumps(
                    {
                        "metadata": {"sections": {"1": "Sunan"}},
                        "hadiths": [
                            {
                                "hadithnumber": 10,
                                "text": "Terjemahan sunan shahih tentang niat.",
                                "grades": [
                                    {"name": "Al-Albani", "grade": "Sahih"},
                                    {"name": "Shuaib Al Arnaut", "grade": "Sahih"},
                                ],
                                "reference": {"book": 1, "hadith": 10},
                            },
                            {
                                "hadithnumber": 11,
                                "text": "Terjemahan sunan hasan sahih.",
                                "grades": [
                                    {"name": "Al-Albani", "grade": "Hasan Sahih"},
                                    {"name": "Shuaib Al Arnaut", "grade": "Sahih"},
                                ],
                                "reference": {"book": 1, "hadith": 11},
                            },
                            {
                                "hadithnumber": 12,
                                "text": "Terjemahan sunan yang dinyatakan dhaif oleh sebagian ahli.",
                                "grades": [
                                    {"name": "Al-Albani", "grade": "Sahih"},
                                    {"name": "Zubair Ali Zai", "grade": "Daif"},
                                ],
                                "reference": {"book": 1, "hadith": 12},
                            },
                            {
                                "hadithnumber": 13,
                                "text": "Terjemahan sunan mawdu.",
                                "grades": [{"name": "Al-Albani", "grade": "Mawdu"}],
                                "reference": {"book": 1, "hadith": 13},
                            },
                            {
                                "hadithnumber": 14,
                                "text": "Terjemahan sunan tanpa metadata grade.",
                                "reference": {"book": 1, "hadith": 14},
                            },
                            {
                                "hadithnumber": 15,
                                "text": "Terjemahan sunan dengan satu penilai saja tentang niat.",
                                "grades": [{"name": "Al-Albani", "grade": "Sahih"}],
                                "reference": {"book": 1, "hadith": 15},
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )

            # 1) Without curation manifest, ungraded Bukhari/Muslim & uncurated Sunan must NOT be auto-approved.
            rc_unverified = builder.main(
                [
                    "--source-dir",
                    str(src),
                    "--hadith-dir",
                    str(hadith_dir),
                    "--output-dir",
                    str(out_unverified),
                    "--allow-partial",
                ]
            )
            self.assertEqual(rc_unverified, 0)
            with IslamicCorpus.open(out_unverified) as corpus:
                self.assertIsNone(corpus.get_hadith("bukhari", "1"))
                self.assertIsNone(corpus.get_hadith("abudawud", "10"))
                self.assertEqual(corpus.search_hadiths("niat"), ())

            # 2) With curation manifest + --built-by pipeline:
            #    - Bukhari/Muslim + >=2-grader Shahih/Hasan pass;
            #    - single-grader (#15), Daif (#12), Mawdu (#13), Unknown (#14) stay excluded;
            #    - hadiths.verified_by keeps human reviewed_by, NOT --built-by.
            rc_curated = builder.main(
                [
                    "--source-dir",
                    str(src),
                    "--hadith-dir",
                    str(hadith_dir),
                    "--hadith-curation-manifest",
                    str(manifest_path),
                    "--built-by",
                    "render-build-pipeline",
                    "--output-dir",
                    str(out_curated),
                    "--allow-partial",
                ]
            )
            self.assertEqual(rc_curated, 0)

            manifest_json = json.loads((out_curated / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest_json["built_by"], "render-build-pipeline")
            self.assertEqual(manifest_json["hadith_curation_reviewed_by"], "Pemilik Repository VitaNusa (Human Owner)")

            conn = sqlite3.connect(out_curated / "islamic_core.sqlite")
            try:
                verified_by_vals = {
                    row[0]
                    for row in conn.execute(
                        "SELECT DISTINCT verified_by FROM hadiths WHERE review_status='approved'"
                    ).fetchall()
                }
                self.assertEqual(verified_by_vals, {"Pemilik Repository VitaNusa (Human Owner)"})
                single_grader_row = conn.execute(
                    "SELECT review_status, takhrij_notes, verified_by FROM hadiths WHERE hadith_id='abudawud:15'"
                ).fetchone()
                self.assertIsNotNone(single_grader_row)
                assert single_grader_row is not None
                self.assertEqual(single_grader_row[0], "draft")
                self.assertIn("min_graders=2", single_grader_row[1])
                self.assertIsNone(single_grader_row[2])
            finally:
                conn.close()

            with IslamicCorpus.open(out_curated) as corpus:
                h_buk = corpus.get_hadith("bukhari", "1")
                self.assertIsNotNone(h_buk)
                assert h_buk is not None
                self.assertEqual(h_buk.grade, "shahih")
                self.assertEqual(h_buk.book_name, "Kitab Awal")
                self.assertIsNone(corpus.get_hadith("bukhari", "2"))

                h_abu_10 = corpus.get_hadith("abudawud", "10")
                h_abu_11 = corpus.get_hadith("abudawud", "11")
                self.assertIsNotNone(h_abu_10)
                self.assertIsNotNone(h_abu_11)
                assert h_abu_10 is not None and h_abu_11 is not None
                self.assertEqual(h_abu_10.grade, "shahih")
                self.assertEqual(h_abu_11.grade, "hasan")

                # Disputed (Daif), fabricated (Mawdu), ungraded (Unknown), and single-grader (#15) stay excluded.
                self.assertIsNone(corpus.get_hadith("abudawud", "12"))
                self.assertIsNone(corpus.get_hadith("abudawud", "13"))
                self.assertIsNone(corpus.get_hadith("abudawud", "14"))
                self.assertIsNone(corpus.get_hadith("abudawud", "15"))

                hits = corpus.search_hadiths("niat")
                self.assertEqual(len(hits), 3)

    def test_source_pins_enforced_and_automated_reviewer_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            out = root / "out"
            _write_synthetic_sources(src)

            pins_ok = {
                "schema_version": 1,
                "reviewed_by": "Pemilik Repository VitaNusa (Human Owner)",
                "reviewed_at": "2026-12-02T00:21:36+07:00",
                "files": {
                    "tanzil_uthmani": builder.compute_file_sha256(src / "quran-uthmani.txt"),
                    "tanzil_simple_clean": builder.compute_file_sha256(src / "quran-simple-clean.txt"),
                    "tanzil_id_indonesian": builder.compute_file_sha256(src / "id.indonesian.txt"),
                    "tanzil_metadata": builder.compute_file_sha256(src / "quran-data.xml"),
                },
            }
            pins_path = root / "pins.json"
            pins_path.write_text(json.dumps(pins_ok), encoding="utf-8")

            # Valid matching pins succeed even with --built-by pipeline.
            rc = builder.main(
                [
                    "--source-dir",
                    str(src),
                    "--source-pins",
                    str(pins_path),
                    "--built-by",
                    "render-build-pipeline",
                    "--output-dir",
                    str(out),
                    "--allow-partial",
                ]
            )
            self.assertEqual(rc, 0)
            manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["built_by"], "render-build-pipeline")
            self.assertEqual(manifest["source_pins_reviewed_by"], "Pemilik Repository VitaNusa (Human Owner)")

            # Strict mode without --source-pins must fail closed.
            out_strict = root / "out-strict"
            rc_no_pins = builder.main(["--source-dir", str(src), "--output-dir", str(out_strict)])
            self.assertEqual(rc_no_pins, 1)
            self.assertFalse(out_strict.exists())

            # Tampered SHA-256 against pin fails closed before writing output.
            bad_pins = dict(pins_ok)
            bad_pins["files"] = {**pins_ok["files"], "tanzil_uthmani": "0" * 64}
            bad_pins_path = root / "bad-pins.json"
            bad_pins_path.write_text(json.dumps(bad_pins), encoding="utf-8")
            out_bad = root / "out-bad"
            rc_mismatch = builder.main(
                [
                    "--source-dir",
                    str(src),
                    "--source-pins",
                    str(bad_pins_path),
                    "--output-dir",
                    str(out_bad),
                    "--allow-partial",
                ]
            )
            self.assertEqual(rc_mismatch, 1)
            self.assertFalse(out_bad.exists())

            # Bot and automated identities inside reviewed_by must fail closed in both manifests.
            for bot_identity in (
                "render-build-pipeline",
                "abdu7-bot",
                "abdu7-bot (repository owner)",
                "github-actions[bot]",
                "ci-bot",
                "ai-reviewer",
                "automated",
            ):
                bot_pins_path = root / "bot-pins.json"
                bot_pins_path.write_text(
                    json.dumps({**pins_ok, "reviewed_by": bot_identity}),
                    encoding="utf-8",
                )
                self.assertEqual(
                    builder.main(
                        [
                            "--source-dir",
                            str(src),
                            "--source-pins",
                            str(bot_pins_path),
                            "--output-dir",
                            str(out_bad),
                            "--allow-partial",
                        ]
                    ),
                    1,
                )

    def test_min_graders_rejects_one_invalid_or_missing_and_bot_curation_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            hadith_dir = root / "hadith"
            _write_synthetic_sources(src)
            hadith_dir.mkdir(parents=True, exist_ok=True)

            (hadith_dir / "ara-abudawud.min.json").write_text(
                json.dumps(
                    {
                        "metadata": {"sections": {"1": "Sunan"}},
                        "hadiths": [{"hadithnumber": 1, "text": "تجربة حديث سنن"}],
                    }
                ),
                encoding="utf-8",
            )
            (hadith_dir / "ind-abudawud.min.json").write_text(
                json.dumps(
                    {
                        "metadata": {"sections": {"1": "Sunan"}},
                        "hadiths": [
                            {
                                "hadithnumber": 1,
                                "text": "Hadits dengan satu penilai saja.",
                                "grades": [{"name": "Al-Albani", "grade": "Sahih"}],
                                "reference": {"book": 1, "hadith": 1},
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            base_manifest = {
                "schema_version": 1,
                "reviewed_by": "Pemilik Repository VitaNusa (Human Owner)",
                "reviewed_at": "2026-12-02T00:21:36+07:00",
                "collections": {
                    "abudawud": {
                        "policy": "per_entry_grades_conservative",
                    }
                },
            }

            # Missing min_graders, 1, 0, -1, True, "2" must all fail closed with zero output.
            invalid_specs = (
                {},
                {"min_graders": 1},
                {"min_graders": 0},
                {"min_graders": -1},
                {"min_graders": True},
                {"min_graders": "2"},
            )
            for idx, extra in enumerate(invalid_specs):
                bad_manifest = {
                    **base_manifest,
                    "collections": {
                        "abudawud": {**base_manifest["collections"]["abudawud"], **extra}
                    },
                }
                manifest_path = root / f"invalid-min-{idx}.json"
                manifest_path.write_text(json.dumps(bad_manifest), encoding="utf-8")
                out_dir = root / f"out-invalid-{idx}"
                rc = builder.main(
                    [
                        "--source-dir",
                        str(src),
                        "--hadith-dir",
                        str(hadith_dir),
                        "--hadith-curation-manifest",
                        str(manifest_path),
                        "--output-dir",
                        str(out_dir),
                        "--allow-partial",
                    ]
                )
                self.assertEqual(rc, 1)
                self.assertFalse(out_dir.exists())

                with self.assertRaises(builder.CorpusBuildError):
                    builder._classify_hadith_entry(
                        "abudawud",
                        [{"name": "Al-Albani", "grade": "Sahih"}],
                        bad_manifest["collections"]["abudawud"],
                        collection_title="Sunan Abi Dawud",
                    )

            # Bot reviewer in curation manifest must also fail closed.
            bot_manifest = {
                **base_manifest,
                "reviewed_by": "abdu7-bot (repository owner)",
                "collections": {
                    "abudawud": {**base_manifest["collections"]["abudawud"], "min_graders": 2}
                },
            }
            bot_manifest_path = root / "bot-curation.json"
            bot_manifest_path.write_text(json.dumps(bot_manifest), encoding="utf-8")
            out_bot = root / "out-bot"
            self.assertEqual(
                builder.main(
                    [
                        "--source-dir",
                        str(src),
                        "--hadith-dir",
                        str(hadith_dir),
                        "--hadith-curation-manifest",
                        str(bot_manifest_path),
                        "--output-dir",
                        str(out_bot),
                        "--allow-partial",
                    ]
                ),
                1,
            )
            self.assertFalse(out_bot.exists())


if __name__ == "__main__":
    unittest.main()
