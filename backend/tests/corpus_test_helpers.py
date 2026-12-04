"""Shared helpers for backend tests that require the built local Islamic SQLite corpus."""

from __future__ import annotations

from pathlib import Path
import unittest

from app.islamic import CorpusUnavailableError, IslamicCorpus

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_ISLAMIC_CORPUS_DIR = BACKEND_DIR / "data" / "islamic"


def has_local_islamic_corpus(corpus_dir: Path | None = None) -> bool:
    """Return True when the built SQLite corpus file exists on disk."""
    target_dir = corpus_dir or DEFAULT_ISLAMIC_CORPUS_DIR
    return (target_dir / "islamic_core.sqlite").is_file()


def require_local_corpus_db(corpus_dir: Path | None = None) -> Path:
    """Skip the running test/class cleanly on clean CI runners missing the 160MB SQLite corpus."""
    target_dir = corpus_dir or DEFAULT_ISLAMIC_CORPUS_DIR
    if not has_local_islamic_corpus(target_dir):
        raise unittest.SkipTest(
            "Local built Islamic SQLite corpus (backend/data/islamic/islamic_core.sqlite) is not present in this checkout."
        )
    return target_dir


def open_local_corpus_or_skip(corpus_dir: Path | None = None) -> IslamicCorpus:
    """Open the verified local IslamicCorpus or raise unittest.SkipTest if unavailable."""
    target_dir = require_local_corpus_db(corpus_dir)
    try:
        return IslamicCorpus.open(target_dir)
    except CorpusUnavailableError as exc:
        raise unittest.SkipTest(str(exc)) from exc
