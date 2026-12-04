"""Tafsir & scholar provenance metadata registry and validator (T044)."""

from __future__ import annotations

from dataclasses import dataclass
import re

from .corpus import VerifiedTafsirEntry
from .verifier import MAX_AYAH_NUMBER, MAX_SURAH_NUMBER, MIN_SURAH_NUMBER

VALID_TAFSIR_METHODOLOGIES = frozenset(
    {
        "bil_matsur",
        "bir_rayi",
        "lughawi",
        "fiqhi",
        "tematik",
        "tahlili",
        "ijmali",
    }
)
VALID_TAFSIR_VERIFICATION_STATUSES = frozenset(
    {"verified", "reviewed", "unverified", "deprecated"}
)
_SOURCE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,95}$")


@dataclass(frozen=True, slots=True)
class TafsirSourceMetadata:
    """Curated provenance record for a classical or institutional tafsir work."""

    source_id: str
    book_title: str
    scholar_name: str
    era_hijri: str
    methodology: str
    language: str
    madhhab_affiliation: str
    verification_status: str
    verified_by: str | None
    notes: str = ""

    def __post_init__(self) -> None:
        sid = str(self.source_id).strip().lower()
        if not _SOURCE_ID_RE.fullmatch(sid):
            raise ValueError(f"invalid tafsir source_id: {self.source_id!r}")
        object.__setattr__(self, "source_id", sid)

        for field_name in ("book_title", "scholar_name", "era_hijri", "language", "madhhab_affiliation"):
            val = str(getattr(self, field_name)).strip()
            if not val:
                raise ValueError(f"{field_name} must not be empty")
            object.__setattr__(self, field_name, val)

        method = str(self.methodology).strip().lower()
        if method not in VALID_TAFSIR_METHODOLOGIES:
            raise ValueError(f"unsupported tafsir methodology: {self.methodology!r}")
        object.__setattr__(self, "methodology", method)

        status = str(self.verification_status).strip().lower()
        if status not in VALID_TAFSIR_VERIFICATION_STATUSES:
            raise ValueError(f"unsupported verification_status: {self.verification_status!r}")
        object.__setattr__(self, "verification_status", status)

        reviewer = str(self.verified_by).strip() if self.verified_by is not None else ""
        if status in {"verified", "reviewed"} and not reviewer:
            raise ValueError("verified/reviewed tafsir metadata requires non-empty verified_by")
        object.__setattr__(self, "verified_by", reviewer or None)
        object.__setattr__(self, "notes", str(self.notes).strip())


CANONICAL_TAFSIR_REGISTRY: dict[str, TafsirSourceMetadata] = {
    "tafsir_ibn_kathir": TafsirSourceMetadata(
        source_id="tafsir_ibn_kathir",
        book_title="Tafsir al-Qur'an al-'Azhim",
        scholar_name="Imam Isma'il ibn Katsir",
        era_hijri="774 H",
        methodology="bil_matsur",
        language="ar",
        madhhab_affiliation="Syafi'i / Atsari",
        verification_status="verified",
        verified_by="Kurasi Keilmuan VitaNusa AI",
        notes="Rujukan utama tafsir bil-ma'tsur berbasis ayat, hadits, dan atsar.",
    ),
    "tafsir_at_tabari": TafsirSourceMetadata(
        source_id="tafsir_at_tabari",
        book_title="Jami' al-Bayan fi Ta'wil al-Qur'an",
        scholar_name="Imam Muhammad ibn Jarir ath-Thabari",
        era_hijri="310 H",
        methodology="bil_matsur",
        language="ar",
        madhhab_affiliation="Jariri / Ahlus Sunnah",
        verification_status="verified",
        verified_by="Kurasi Keilmuan VitaNusa AI",
        notes="Ensiklopedia riwayat tafsir generasi salaf beserta tarjih kebahasaan.",
    ),
    "tafsir_al_qurtubi": TafsirSourceMetadata(
        source_id="tafsir_al_qurtubi",
        book_title="Al-Jami' li Ahkam al-Qur'an",
        scholar_name="Imam Muhammad ibn Ahmad al-Qurthubi",
        era_hijri="671 H",
        methodology="fiqhi",
        language="ar",
        madhhab_affiliation="Maliki",
        verification_status="verified",
        verified_by="Kurasi Keilmuan VitaNusa AI",
        notes="Menampilkan perbandingan fikih lintas mazhab pada ayat-ayat hukum.",
    ),
    "tafsir_as_sadi": TafsirSourceMetadata(
        source_id="tafsir_as_sadi",
        book_title="Taysir al-Karim ar-Rahman fi Tafsir Kalam al-Mannan",
        scholar_name="Syaikh 'Abdurrahman ibn Nashir as-Sa'di",
        era_hijri="1376 H",
        methodology="ijmali",
        language="ar",
        madhhab_affiliation="Hanbali",
        verification_status="verified",
        verified_by="Kurasi Keilmuan VitaNusa AI",
        notes="Tafsir ringkas dan tematik-aplikatif untuk pembaca umum.",
    ),
    "tafsir_al_jalalayn": TafsirSourceMetadata(
        source_id="tafsir_al_jalalayn",
        book_title="Tafsir al-Jalalayn",
        scholar_name="Jalaluddin al-Mahalli & Jalaluddin as-Suyuthi",
        era_hijri="864 H / 911 H",
        methodology="lughawi",
        language="ar",
        madhhab_affiliation="Syafi'i",
        verification_status="verified",
        verified_by="Kurasi Keilmuan VitaNusa AI",
        notes="Catatan kosakata dan struktur kalimat Al-Qur'an secara padat.",
    ),
    "tafsir_kemenag_ri": TafsirSourceMetadata(
        source_id="tafsir_kemenag_ri",
        book_title="Al-Qur'an dan Tafsirnya (Edisi Disempurnakan)",
        scholar_name="Lajnah Pentashihan Mushaf Al-Qur'an Kemenag RI",
        era_hijri="Kontemporer (2011 M)",
        methodology="tahlili",
        language="id",
        madhhab_affiliation="Kelembagaan Resmi Indonesia",
        verification_status="verified",
        verified_by="Kurasi Keilmuan VitaNusa AI",
        notes="Rujukan tafsir berbahasa Indonesia resmi dengan tinjauan tematik/ilmiah.",
    ),
}


def resolve_tafsir_metadata(source_id_or_title: str) -> TafsirSourceMetadata | None:
    """Resolve curated tafsir source metadata by exact ID or fuzzy book/scholar name."""
    if not isinstance(source_id_or_title, str) or not source_id_or_title.strip():
        return None
    raw = source_id_or_title.strip().lower()
    normalized_key = raw.replace("-", "_").replace(" ", "_")
    if raw in CANONICAL_TAFSIR_REGISTRY:
        return CANONICAL_TAFSIR_REGISTRY[raw]
    if normalized_key in CANONICAL_TAFSIR_REGISTRY:
        return CANONICAL_TAFSIR_REGISTRY[normalized_key]

    for item in CANONICAL_TAFSIR_REGISTRY.values():
        if raw in item.book_title.lower() or raw in item.scholar_name.lower():
            return item
    return None


def validate_tafsir_entry_metadata(entry: VerifiedTafsirEntry) -> tuple[bool, tuple[str, ...]]:
    """Validate structural, reference-span, and provenance completeness of a VerifiedTafsirEntry."""
    errors: list[str] = []
    if not entry.entry_id or not str(entry.entry_id).strip():
        errors.append("entry_id must not be empty")
    if not entry.book_title or not str(entry.book_title).strip():
        errors.append("book_title must not be empty")
    if not entry.scholar_name or not str(entry.scholar_name).strip():
        errors.append("scholar_name must not be empty")
    if not entry.entry_type or not str(entry.entry_type).strip():
        errors.append("entry_type must not be empty")
    if not entry.content_text or not str(entry.content_text).strip():
        errors.append("content_text must not be empty")
    if not entry.lang or not str(entry.lang).strip():
        errors.append("lang must not be empty")
    if not entry.source_id or not str(entry.source_id).strip():
        errors.append("source_id must not be empty")

    if not (MIN_SURAH_NUMBER <= entry.surah_number <= MAX_SURAH_NUMBER):
        errors.append(
            f"surah_number {entry.surah_number} outside {MIN_SURAH_NUMBER}..{MAX_SURAH_NUMBER}"
        )
    if (
        entry.ayah_start < 1
        or entry.ayah_end < entry.ayah_start
        or entry.ayah_end > MAX_AYAH_NUMBER
    ):
        errors.append(
            f"invalid ayah range {entry.ayah_start}..{entry.ayah_end}"
        )

    return (len(errors) == 0, tuple(errors))


__all__ = [
    "CANONICAL_TAFSIR_REGISTRY",
    "TafsirSourceMetadata",
    "VALID_TAFSIR_METHODOLOGIES",
    "VALID_TAFSIR_VERIFICATION_STATUSES",
    "resolve_tafsir_metadata",
    "validate_tafsir_entry_metadata",
]
