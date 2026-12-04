"""Curated Arabic-Indonesian root lexicon with corpus reference enrichment (T056)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from .lemma_root import lookup_word_lemma_root
from .normalizer import normalize_arabic_script

if TYPE_CHECKING:
    from app.islamic.corpus import IslamicCorpus

LEXICON_SOURCE_ID = "vitanusa-curated-arabic-lexicon"


@dataclass(frozen=True, slots=True)
class ArabicLexiconEntry:
    """Verified Arabic root dictionary entry with Indonesian meanings and Quranic attestations."""

    root_arabic: str
    lemmas: tuple[str, ...]
    primary_meanings_id: tuple[str, ...]
    domain_notes: str
    sample_quran_refs: tuple[str, ...] = ()
    corpus_occurrence_count: int = 0
    source_id: str = LEXICON_SOURCE_ID
    verification_status: str = "verified"


_BASE_LEXICON_ENTRIES: tuple[ArabicLexiconEntry, ...] = (
    ArabicLexiconEntry(
        root_arabic="رحم",
        lemmas=("رَحْمَة", "رَحْمَٰن", "رَحِيم"),
        primary_meanings_id=("kasih sayang", "pengasih", "penyayang", "rahmat"),
        domain_notes="Akar sifat kasih sayang Allah dan etika kepedulian terhadap sesama.",
    ),
    ArabicLexiconEntry(
        root_arabic="سمو",
        lemmas=("ٱسْم", "سَمَاء"),
        primary_meanings_id=("nama", "sebutan", "ketinggian", "langit"),
        domain_notes="Muncul pada pembuka Basmalah (بِسْمِ) yang menandai pengatasnamaan Allah.",
    ),
    ArabicLexiconEntry(
        root_arabic="اله",
        lemmas=("ٱللَّه", "إِلَٰه"),
        primary_meanings_id=("Allah", "Tuhan yang berhak disembah"),
        domain_notes="Lafazh jalalah dan tauhid dalam sumber primer Al-Qur'an.",
    ),
    ArabicLexiconEntry(
        root_arabic="حمد",
        lemmas=("حَمْد", "حَمِيد", "مَحْمُود"),
        primary_meanings_id=("pujian", "segala puji", "rasa syukur yang terpuji"),
        domain_notes="Pembuka surat Al-Fatihah; fondasi sikap syukur dalam keseharian.",
    ),
    ArabicLexiconEntry(
        root_arabic="شفي",
        lemmas=("شِفَاء", "يَشْفِي"),
        primary_meanings_id=("kesembuhan", "obat", "penawar", "pemulihan"),
        domain_notes="Istilah Qur'ani untuk kesembuhan ruhani/jasmani tanpa menafikan ikhtiar medis.",
    ),
    ArabicLexiconEntry(
        root_arabic="طيب",
        lemmas=("طَيِّب", "طَيِّبَة", "طَيِّبَات"),
        primary_meanings_id=("baik", "bersih", "sehat", "bergizi", "layak konsumsi"),
        domain_notes="Pasangan utama konsep halalan thayyiban pada makanan dan gaya hidup.",
    ),
    ArabicLexiconEntry(
        root_arabic="حلل",
        lemmas=("حَلَال", "أَحَلَّ"),
        primary_meanings_id=("halal", "diperbolehkan secara syariat"),
        domain_notes="Status syariat yang harus didukung bukti verifikasi bahan dan proses.",
    ),
    ArabicLexiconEntry(
        root_arabic="صبر",
        lemmas=("صَبْر", "صَابِر", "ٱصْبِرْ"),
        primary_meanings_id=("sabar", "keteguhan", "ketabahan", "pengendalian diri"),
        domain_notes="Ketahanan emosional dan spiritual menghadapi ujian sakit maupun kesulitan.",
    ),
    ArabicLexiconEntry(
        root_arabic="شكر",
        lemmas=("شُكْر", "شَاكِر"),
        primary_meanings_id=("syukur", "berterima kasih", "menghargai nikmat"),
        domain_notes="Menggunakan nikmat kesehatan dan rezeki sesuai amanah.",
    ),
    ArabicLexiconEntry(
        root_arabic="علم",
        lemmas=("عِلْم", "عَلِيم", "يَعْلَمُ"),
        primary_meanings_id=("ilmu", "pengetahuan", "mengetahui dengan yakin"),
        domain_notes="Menekankan verifikasi pengetahuan dan tidak berbicara tanpa ilmu.",
    ),
    ArabicLexiconEntry(
        root_arabic="عقل",
        lemmas=("عَقْل", "يَعْقِلُونَ"),
        primary_meanings_id=("akal", "memahami", "bernalar", "berpikir jernih"),
        domain_notes="Seruan Al-Qur'an untuk menimbang bukti secara sehat dan kritis.",
    ),
    ArabicLexiconEntry(
        root_arabic="نفس",
        lemmas=("نَفْس", "أَنْفُس"),
        primary_meanings_id=("jiwa", "diri", "nyawa", "batin"),
        domain_notes="Terkait pemeliharaan jiwa (hifzh an-nafs) sebagai prioritas keselamatan.",
    ),
    ArabicLexiconEntry(
        root_arabic="قلب",
        lemmas=("قَلْب", "قُلُوب"),
        primary_meanings_id=("hati", "kalbu", "pusat kesadaran"),
        domain_notes="Ketenangan kalbu melalui dzikir dan refleksi seimbang.",
    ),
    ArabicLexiconEntry(
        root_arabic="امن",
        lemmas=("إِيمَان", "أَمْن", "أَمَانَة", "مُؤْمِن"),
        primary_meanings_id=("iman", "aman", "rasa tenang", "amanah", "kepercayaan"),
        domain_notes="Mencakup keimanan, rasa aman, serta prinsip amanah.",
    ),
)

_BY_ROOT_KEY: dict[str, ArabicLexiconEntry] = {
    normalize_arabic_script(item.root_arabic).search_key: item
    for item in _BASE_LEXICON_ENTRIES
}
_BY_LEMMA_KEY: dict[str, ArabicLexiconEntry] = {}
for _entry in _BASE_LEXICON_ENTRIES:
    for _lemma in _entry.lemmas:
        _BY_LEMMA_KEY[normalize_arabic_script(_lemma).search_key] = _entry


def _enrich_with_corpus(
    entry: ArabicLexiconEntry,
    corpus: IslamicCorpus | None,
) -> ArabicLexiconEntry:
    if corpus is None:
        return entry
    root_key = normalize_arabic_script(entry.root_arabic).search_key
    hits = corpus.find_by_root(root_key, limit=100)
    refs = tuple(dict.fromkeys(f"{h.surah_number}:{h.ayah_number}" for h in hits))[:5]
    return replace(
        entry,
        sample_quran_refs=refs,
        corpus_occurrence_count=len(hits),
    )


def lookup_arabic_dictionary(
    query_root_or_word: str,
    *,
    corpus: IslamicCorpus | None = None,
) -> ArabicLexiconEntry | None:
    """Look up a root or Arabic word in the curated lexicon and enrich with Quran attestations."""
    if not isinstance(query_root_or_word, str) or not query_root_or_word.strip():
        return None
    norm_key = normalize_arabic_script(query_root_or_word).search_key.replace(" ", "")
    if not norm_key:
        return None

    matched = _BY_ROOT_KEY.get(norm_key) or _BY_LEMMA_KEY.get(norm_key)
    if matched is None and corpus is not None:
        analysis = lookup_word_lemma_root(corpus, query_root_or_word)
        if analysis.root_arabic:
            resolved_root = normalize_arabic_script(analysis.root_arabic).search_key.replace(" ", "")
            matched = _BY_ROOT_KEY.get(resolved_root)

    if matched is None:
        return None
    return _enrich_with_corpus(matched, corpus)


__all__ = [
    "ArabicLexiconEntry",
    "LEXICON_SOURCE_ID",
    "lookup_arabic_dictionary",
]
