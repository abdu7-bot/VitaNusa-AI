"""Non-destructive backup & recovery verification drill for islamic_core.sqlite (T074)."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.islamic import CorpusIntegrityError, IslamicCorpus  # noqa: E402


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


def run_backup_recovery_drill(
    source_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute snapshot restore, SQLite online backup, and tamper-rejection checks in /tmp."""
    src_dir = Path(source_dir) if source_dir is not None else (BACKEND_DIR / "data" / "islamic")
    manifest_src = src_dir / "manifest.json"
    sqlite_src = src_dir / "islamic_core.sqlite"
    if not manifest_src.is_file() or not sqlite_src.is_file():
        raise FileNotFoundError(f"Islamic corpus files missing in {src_dir}")

    manifest_data = json.loads(manifest_src.read_text(encoding="utf-8"))
    expected_sha256 = str(manifest_data["sqlite_sha256"]).strip().lower()

    with tempfile.TemporaryDirectory(prefix="vitanusa-backup-drill-") as tmp:
        tmp_path = Path(tmp)
        snapshot_dir = tmp_path / "snapshot"
        snapshot_dir.mkdir(parents=True, exist_ok=True)

        snapshot_manifest = snapshot_dir / "manifest.json"
        snapshot_sqlite = snapshot_dir / "islamic_core.sqlite"
        shutil.copy2(manifest_src, snapshot_manifest)
        shutil.copy2(sqlite_src, snapshot_sqlite)

        actual_sha = _sha256_file(snapshot_sqlite)
        if actual_sha != expected_sha256:
            raise AssertionError(
                f"Snapshot SHA-256 mismatch: {actual_sha} != {expected_sha256}"
            )

        with IslamicCorpus.open(snapshot_dir) as restored:
            verse = restored.get_verse(1, 1)
            hadith = restored.get_hadith("bukhari", "1")
            if verse is None or hadith is None:
                raise AssertionError("Restored snapshot failed to query 1:1 or bukhari:1")

        # Logical SQLite online backup API verification
        online_db = tmp_path / "online_backup.sqlite"
        src_conn = sqlite3.connect(f"file:{sqlite_src}?mode=ro", uri=True)
        dst_conn = sqlite3.connect(str(online_db))
        try:
            src_conn.backup(dst_conn)
            quick_check = dst_conn.execute("PRAGMA quick_check").fetchone()[0]
            if quick_check != "ok":
                raise AssertionError(f"Online backup PRAGMA quick_check failed: {quick_check}")
            counts = {
                "surahs": dst_conn.execute("SELECT COUNT(*) FROM surahs").fetchone()[0],
                "quran_verses": dst_conn.execute("SELECT COUNT(*) FROM quran_verses").fetchone()[0],
                "quran_word_morphology": dst_conn.execute(
                    "SELECT COUNT(*) FROM quran_word_morphology"
                ).fetchone()[0],
                "hadiths": dst_conn.execute("SELECT COUNT(*) FROM hadiths").fetchone()[0],
            }
            if (
                counts["surahs"] != 114
                or counts["quran_verses"] != 6236
                or counts["quran_word_morphology"] != 77429
                or counts["hadiths"] < 29000
            ):
                raise AssertionError(f"Unexpected online backup row counts: {counts}")
        finally:
            dst_conn.close()
            src_conn.close()

        # Negative test: corrupt 1 byte inside isolated snapshot copy and verify fail-closed
        tampered_dir = tmp_path / "tampered"
        tampered_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(snapshot_manifest, tampered_dir / "manifest.json")
        tampered_sqlite = tampered_dir / "islamic_core.sqlite"
        shutil.copy2(snapshot_sqlite, tampered_sqlite)
        with tampered_sqlite.open("r+b") as fh:
            fh.seek(-1, 2)
            last_byte = fh.read(1)
            fh.seek(-1, 2)
            fh.write(bytes([last_byte[0] ^ 0xFF]))

        tamper_rejected = False
        try:
            with IslamicCorpus.open(tampered_dir):
                pass
        except CorpusIntegrityError:
            tamper_rejected = True

        if not tamper_rejected:
            raise AssertionError("Tampered backup was NOT rejected by IslamicCorpus.open")

    return {
        "status": "passed",
        "snapshotVerified": True,
        "onlineBackupQuickCheck": "ok",
        "rowCounts": counts,
        "tamperRejected": tamper_rejected,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify backup, online SQLite restore, and tamper detection for islamic_core.sqlite."
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON result")
    args = parser.parse_args(argv)

    result = run_backup_recovery_drill()
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(
            "Backup & recovery drill passed:",
            f"surahs={result['rowCounts']['surahs']}",
            f"verses={result['rowCounts']['quran_verses']}",
            f"morphology={result['rowCounts']['quran_word_morphology']}",
            f"hadiths={result['rowCounts']['hadiths']}",
            f"tamperRejected={result['tamperRejected']}",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
