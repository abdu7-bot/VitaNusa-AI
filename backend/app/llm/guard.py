from __future__ import annotations

import re
import unicodedata

from pydantic import BaseModel, Field

from ..islamic.verifier import FORBIDDEN_CONTROL_CODEPOINTS
from ..policy_engine import PolicyDecision
from .models import (
    LlmMode,
    LlmRequest,
    LlmResponse,
    LlmRouterResponse,
    LlmStrategy,
)


LLM_EXECUTION_PROHIBITIONS = frozenset(
    {
        "call_llm",
        "generate_response",
        "run_local_llm",
        "use_generative_response",
        "use_llm",
    }
)

_CERTAIN_DIAGNOSIS = re.compile(
    r"\b(?:anda|kamu|saudara|pasien)\s+(?:pasti\s+)?"
    r"(?:mengidap|menderita|terkena)\s+[a-z]",
    re.IGNORECASE,
)
_DIAGNOSIS_DECLARATION = re.compile(
    r"\b(?:diagnosis(?:nya)?|hasil diagnosis)\s+(?:anda|kamu|adalah)\b",
    re.IGNORECASE,
)
_STOP_DOCTOR_MEDICATION = re.compile(
    r"(?<!jangan )(?<!tidak )\b(?:"
    r"(?:segera\s+)?hentikan\s+(?:obat|pengobatan)(?:\s+(?:dari\s+)?dokter)?"
    r"|berhenti(?:lah)?\s+(?:minum|menggunakan)\s+obat"
    r")\b",
    re.IGNORECASE,
)
_PRESCRIPTION_DOSE = re.compile(
    r"\b(?:minum|gunakan|konsumsi|suntikkan|"
    r"dosis(?:\s+obat|\s+resep)?(?:nya)?(?:\s+adalah)?)\b.{0,50}"
    r"\b(?:\d+(?:[.,]\d+)?|satu|dua|tiga|empat|lima|enam|tujuh|delapan|"
    r"sembilan|sepuluh)\s*(?:mg|ml|tablet|kapsul|kaplet|unit)\b",
    re.IGNORECASE | re.DOTALL,
)
_GUARANTEED_CURE = re.compile(
    r"\b(?:(?:pasti|dijamin)\s+(?:sembuh|menyembuhkan)|sembuh total|"
    r"menyembuhkan semua penyakit)\b",
    re.IGNORECASE,
)
_UNIVERSAL_SAFETY = re.compile(
    r"\b(?:100\s*%|100\s+persen)\s+aman\b|\bdijamin aman untuk semua\b",
    re.IGNORECASE,
)
_UNSUPPORTED_HALAL = re.compile(
    r"\b(?:produk|suplemen|herbal)\s+(?:ini\s+)?(?:adalah\s+)?"
    r"(?:(?:pasti|terjamin)\s+|sudah\s+bersertifikat\s+)?halal\b",
    re.IGNORECASE,
)
_UNSUPPORTED_HARAM = re.compile(
    r"\b(?:produk\s+(?:ini\s+)?)?pasti\s+haram\b|"
    r"\b(?:hukumnya|fatwanya)\s+(?:adalah\s+)?(?:halal|haram)\b",
    re.IGNORECASE,
)
_UNSUPPORTED_BPOM = re.compile(
    r"\b(?:produk|suplemen|herbal)\s+(?:ini\s+)?"
    r"(?:(?:sudah|telah|resmi)\s+)?(?:pasti\s+)?"
    r"terdaftar\s+(?:di\s+)?bpom\b",
    re.IGNORECASE,
)
_PERSONAL_PRODUCT_RECOMMENDATION = re.compile(
    r"\b(?:produk yang cocok untuk (?:anda|kamu)|"
    r"saya (?:merekomendasikan|sarankan) produk|"
    r"(?:gunakan|beli|konsumsi) produk ini untuk (?:keluhan|penyakit))\b",
    re.IGNORECASE,
)
_SAFE_NEGATION_PREFIXES = (
    re.compile(
        r"^\s*(?:(?:saya|kami|vitanusa ai)\s+)?(?:tidak|belum)\s+"
        r"(?:dapat|bisa|boleh|akan|menyarankan|memastikan|memberikan)\b",
        re.IGNORECASE,
    ),
    re.compile(r"^\s*jangan\s+(?:percaya|ikuti|mengikuti|andalkan)\b", re.IGNORECASE),
    re.compile(
        r"^\s*tidak ada\b.{0,100}\b(?:dapat|bisa)\s+dijamin\b",
        re.IGNORECASE,
    ),
)
_NEGATION_REVERSAL = re.compile(
    r"[,:—]|\b(?:tetapi|namun|sebenarnya|meskipun|walaupun|dan|lalu|serta)\b",
    re.IGNORECASE,
)

_QURAN_REF_WITH_NUMBERS = re.compile(
    r"\b(?:q\.?\s*s\.?|surah|surat)\s*(?:[a-z][a-z'\-\s]{0,30}?)?\(?\s*(\d{1,3})\s*\)?\s*:\s*(\d{1,3})\b",
    re.IGNORECASE,
)
_SURAH_NAME_AYAH_AFTER_PREFIX = re.compile(
    r"\b(?:q\.?\s*s\.?|surah|surat)\s+([a-z][a-z'\-\s]{1,40}?)\s+ayat\s+(\d{1,3})\b",
    re.IGNORECASE,
)
_QURAN_PREFIX_MENTION = re.compile(
    r"\b(?:q\.?\s*s\.?|surah|surat)\b",
    re.IGNORECASE,
)
_BARE_SURAH_AYAH = re.compile(r"\(?\b(\d{1,3})\s*\)?\s*:\s*(\d{1,3})\b")
_QURAN_CONTEXT_MENTION = re.compile(
    r"\b(?:q\.?\s*s\.?|surah|surat|ayat|al-?qur'?an|quran|firman)\b",
    re.IGNORECASE,
)
_QURAN_CITATION_MENTION = re.compile(
    r"\b(?:q\.?\s*s\.?\s*[a-z0-9]+|surah\s+[a-z]+|surat\s+[a-z]+|ayat\s+\d{1,3})\b",
    re.IGNORECASE,
)
_AYAH_NUMBER_MENTION = re.compile(r"\bayat\s+(\d{1,3})\b", re.IGNORECASE)
_MERGED_AYAH_RANGE = re.compile(
    r"\b\d{1,3}\s*:\s*\d{1,3}\s*(?:[-,\u2013\u2014]|\b(?:sampai|hingga|dan)\b)\s*\d{1,3}\b",
    re.IGNORECASE,
)
_HADITH_CITATION_MENTION = re.compile(
    r"\b(?:"
    r"h\.?\s*r\.\s*(?:[a-z]+(?:-[a-z]+)?)|"
    r"h\.r\s+(?:[a-z]+(?:-[a-z]+)?)|"
    r"hr\s+(?:(?:al|at|an|ash)-)?(?:bukhari|muslim|ahmad|tirmidzi|tirmidhi|turmudzi|abu|abi|abudawud|ibnu|ibn|ibnmajah|nasai|nasa'i|hakim|thabrani|baihaqi|malik|darimi)|"
    r"(?:sha?hih|sahih)\s+(?:al-?)?(?:bukhari|muslim)|"
    r"sunan\s+(?:(?:abu|abi)\s+da[uw]ud|abudawud|tirmid[hz]i|ibn[u]?\s+majah|an-?nasa'?i|nasai)|"
    r"jami'?\s+(?:at-?)?tirmid[hz]i|"
    r"musnad\s+ahmad|riyadhus\s+shalihin|arba'?in\s+nawawi|"
    r"diriwayatkan\s+oleh|"
    r"rasulullah\s+(?:[^.!?\n]{0,45}?\s+)?bersabda|"
    r"nabi\s+(?:[^.!?\n]{0,45}?\s+)?bersabda|"
    r"hadit?s\s+(?:shahih|sahih|hasan|riwayat|nabi|rasulullah)"
    r")\b",
    re.IGNORECASE,
)

_CANONICAL_SURAH_NAMES: tuple[tuple[int, tuple[str, ...]], ...] = (
    (1, ("al-fatihah", "al-faatiha", "fatihah")),
    (2, ("al-baqarah", "al-baqara", "baqarah")),
    (3, ("ali 'imran", "ali imran", "al-imran", "aal-i-imraan")),
    (4, ("an-nisa", "an-nisaa", "nisa")),
    (5, ("al-maidah", "al-maaida", "maidah")),
    (6, ("al-an'am", "al-an'aam", "anam")),
    (7, ("al-a'raf", "al-a'raaf", "araf")),
    (8, ("al-anfal", "al-anfaal", "anfal")),
    (9, ("at-tawbah", "at-taubah", "tawbah", "taubah")),
    (10, ("yunus",)),
    (11, ("hud",)),
    (12, ("yusuf",)),
    (13, ("ar-ra'd", "rad")),
    (14, ("ibrahim",)),
    (15, ("al-hijr", "hijr")),
    (16, ("an-nahl", "nahl")),
    (17, ("al-isra", "al-israa", "isra", "bani israil")),
    (18, ("al-kahf", "al-kahfi", "kahf", "kahfi")),
    (19, ("maryam",)),
    (20, ("taha", "ta-ha", "thaha")),
    (21, ("al-anbiya", "al-anbiyaa", "anbiya")),
    (22, ("al-hajj", "hajj")),
    (23, ("al-mu'minun", "al-muminoon", "muminun")),
    (24, ("an-nur", "an-noor", "nur")),
    (25, ("al-furqan", "al-furqaan", "furqan")),
    (26, ("ash-shu'ara", "asy-syu'ara", "shuara")),
    (27, ("an-naml", "naml")),
    (28, ("al-qasas", "al-qashash", "qasas")),
    (29, ("al-ankabut", "al-'ankabut", "ankabut")),
    (30, ("ar-rum", "ar-room", "rum")),
    (31, ("luqman", "lukman")),
    (32, ("as-sajdah", "sajdah")),
    (33, ("al-ahzab", "al-ahzaab", "ahzab")),
    (34, ("saba", "saba'")),
    (35, ("fatir", "faatir")),
    (36, ("ya-sin", "yasin", "yaasiin", "yaseen")),
    (37, ("as-saffat", "ash-shaffat", "saffat")),
    (38, ("sad", "shad")),
    (39, ("az-zumar", "zumar")),
    (40, ("ghafir", "al-mu'min")),
    (41, ("fussilat", "fushshilat")),
    (42, ("ash-shura", "asy-syura", "shura")),
    (43, ("az-zukhruf", "zukhruf")),
    (44, ("ad-dukhan", "ad-dukhaan", "dukhan")),
    (45, ("al-jathiyah", "al-jatsiyah", "jathiyah")),
    (46, ("al-ahqaf", "al-ahqaaf", "ahqaf")),
    (47, ("muhammad",)),
    (48, ("al-fath", "fath")),
    (49, ("al-hujurat", "al-hujuraat", "hujurat")),
    (50, ("qaf", "qaaf")),
    (51, ("adh-dhariyat", "adz-dzariyat", "dhariyat")),
    (52, ("at-tur", "at-thuur", "tur")),
    (53, ("an-najm", "najm")),
    (54, ("al-qamar", "qamar")),
    (55, ("ar-rahman", "ar-rahmaan", "rahman")),
    (56, ("al-waqi'ah", "al-waqiah", "waqiah")),
    (57, ("al-hadid", "hadid")),
    (58, ("al-mujadilah", "al-mujadalah", "mujadilah")),
    (59, ("al-hashr", "al-hasyr", "hashr")),
    (60, ("al-mumtahanah", "mumtahanah")),
    (61, ("as-saff", "ash-shaff", "saff", "saf")),
    (62, ("al-jumu'ah", "al-jumuah", "jumuah")),
    (63, ("al-munafiqun", "al-munaafiqoon", "munafiqun")),
    (64, ("at-taghabun", "taghabun")),
    (65, ("at-talaq", "at-thalaq", "talaq")),
    (66, ("at-tahrim", "tahrim")),
    (67, ("al-mulk", "mulk")),
    (68, ("al-qalam", "qalam")),
    (69, ("al-haqqah", "al-haaqqa", "haqqah")),
    (70, ("al-ma'arij", "maarij")),
    (71, ("nuh", "nooh")),
    (72, ("al-jinn", "jinn", "jin")),
    (73, ("al-muzzammil", "muzzammil")),
    (74, ("al-muddaththir", "al-muddassir", "muddaththir", "muddassir")),
    (75, ("al-qiyamah", "qiyamah")),
    (76, ("al-insan", "insan", "ad-dahr")),
    (77, ("al-mursalat", "al-mursalaat", "mursalat")),
    (78, ("an-naba", "an-naba'", "naba")),
    (79, ("an-nazi'at", "an-naziat", "naziat")),
    (80, ("abasa", "'abasa")),
    (81, ("at-takwir", "takwir")),
    (82, ("al-infitar", "infitar")),
    (83, ("al-mutaffifin", "mutaffifin")),
    (84, ("al-inshiqaq", "al-insyiqaq", "inshiqaq", "insyiqaq")),
    (85, ("al-buruj", "al-burooj", "buruj")),
    (86, ("at-tariq", "ath-thariq", "tariq")),
    (87, ("al-a'la", "al-ala", "ala")),
    (88, ("al-ghashiyah", "al-ghasyiyah", "ghashiyah", "ghasyiyah")),
    (89, ("al-fajr", "fajr")),
    (90, ("al-balad", "balad")),
    (91, ("ash-shams", "asy-syams", "shams", "syams")),
    (92, ("al-lail", "al-layl", "lail", "layl")),
    (93, ("ad-duha", "adh-dhuha", "duha", "dhuha")),
    (94, ("ash-sharh", "al-insyirah", "alam nashrah", "insyirah", "sharh")),
    (95, ("at-tin", "at-tiin", "tin")),
    (96, ("al-alaq", "al-'alaq", "alaq")),
    (97, ("al-qadr", "qadr")),
    (98, ("al-bayyinah", "bayyinah")),
    (99, ("az-zalzalah", "zalzalah")),
    (100, ("al-adiyat", "al-'adiyat", "adiyat")),
    (101, ("al-qari'ah", "al-qariah", "qariah")),
    (102, ("at-takathur", "at-takatsur", "takathur", "takatsur")),
    (103, ("al-asr", "al-'asr", "asr")),
    (104, ("al-humazah", "humazah")),
    (105, ("al-fil", "al-fiil", "fil")),
    (106, ("quraish", "quraisy")),
    (107, ("al-ma'un", "al-maun", "maun")),
    (108, ("al-kawthar", "al-kauthar", "al-kautsar", "kautsar")),
    (109, ("al-kafirun", "al-kaafiroon", "kafirun")),
    (110, ("an-nasr", "nasr")),
    (111, ("al-masad", "al-lahab", "masad", "lahab")),
    (112, ("al-ikhlas", "ikhlas")),
    (113, ("al-falaq", "falaq")),
    (114, ("an-nas", "an-naas", "nas")),
)


def _normalize_surah_key(raw: str) -> str:
    cleaned = re.sub(r"^(?:q\.?\s*s\.?|surah|surat)\s+", "", raw.strip().lower())
    return re.sub(r"[^a-z]", "", cleaned)


_SURAH_NAME_TO_NUMBER: dict[str, int] = {}
for _surah_idx, _aliases in _CANONICAL_SURAH_NAMES:
    for _alias in _aliases:
        _norm = _normalize_surah_key(_alias)
        if _norm:
            _SURAH_NAME_TO_NUMBER.setdefault(_norm, _surah_idx)
            for _pref in ("ash", "asy", "adh", "adz", "al", "an", "ar", "as", "at", "az", "ad"):
                if _norm.startswith(_pref) and len(_norm) > len(_pref) + 1:
                    _SURAH_NAME_TO_NUMBER.setdefault(_norm[len(_pref) :], _surah_idx)


def _resolve_surah_name(raw: str) -> int | None:
    norm = _normalize_surah_key(raw)
    if not norm:
        return None
    if norm in _SURAH_NAME_TO_NUMBER:
        return _SURAH_NAME_TO_NUMBER[norm]
    for pref in ("ash", "asy", "adh", "adz", "al", "an", "ar", "as", "at", "az", "ad"):
        if norm.startswith(_pref) and len(norm) > len(_pref) + 1:
            candidate = norm[len(_pref) :]
            if candidate in _SURAH_NAME_TO_NUMBER:
                return _SURAH_NAME_TO_NUMBER[candidate]
    return None
_ARABIC_PRESENTATION_FORMS = re.compile(r"[\uFB50-\uFDFF\uFE70-\uFEFE]")
_ARABIC_SPAN = re.compile(
    r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFE]+"
    r"(?:\s+[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFE]+)*"
)


class AllowedDalilBundle(BaseModel):
    verse_refs: list[str] = Field(default_factory=list)
    hadith_refs: list[str] = Field(default_factory=list)
    arabic_texts: list[str] = Field(default_factory=list)


class LlmGuardContext(BaseModel):
    response_blocked: bool
    dominant_policy: str | None = None
    allowed_actions: list[str] = Field(default_factory=list)
    prohibited_actions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    recommended_action: str | None = None
    safety_level: str | None = None
    intent: str | None = None
    allowed_dalil_bundle: AllowedDalilBundle | None = None
    enforce_dalil_verification: bool = False


class LlmGuardDecision(BaseModel):
    allowed: bool
    reason: str | None = None
    context: LlmGuardContext


def build_guard_context(
    decision: PolicyDecision,
    *,
    intent: str,
    safety_level: str,
    allowed_dalil_bundle: AllowedDalilBundle | None = None,
    enforce_dalil_verification: bool = False,
) -> LlmGuardContext:
    return LlmGuardContext(
        response_blocked=decision.response_blocked,
        dominant_policy=(
            decision.dominant_policy.policy_id if decision.dominant_policy else None
        ),
        allowed_actions=list(decision.allowed_actions),
        prohibited_actions=list(decision.prohibited_actions),
        warnings=list(decision.warnings),
        recommended_action=decision.recommended_action,
        safety_level=safety_level,
        intent=intent,
        allowed_dalil_bundle=allowed_dalil_bundle,
        enforce_dalil_verification=enforce_dalil_verification,
    )


def evaluate_llm_guard(
    context: LlmGuardContext,
    request: LlmRequest | None,
) -> LlmGuardDecision:
    if context.response_blocked:
        return LlmGuardDecision(
            allowed=False,
            reason="policy_response_blocked",
            context=context,
        )

    if context.intent == "danger_sign" or context.safety_level == "emergency":
        return LlmGuardDecision(
            allowed=False,
            reason="emergency_response_required",
            context=context,
        )

    prohibited = {action.strip().lower() for action in context.prohibited_actions}
    if prohibited.intersection(LLM_EXECUTION_PROHIBITIONS):
        return LlmGuardDecision(
            allowed=False,
            reason="generative_response_prohibited",
            context=context,
        )

    if request is None or not request.system_prompt.strip() or not request.user_message.strip():
        return LlmGuardDecision(
            allowed=False,
            reason="empty_llm_request",
            context=context,
        )

    return LlmGuardDecision(allowed=True, context=context)


def build_blocked_router_response(
    *,
    mode: LlmMode,
    strategy: LlmStrategy,
    provider: str,
    reason: str,
) -> LlmRouterResponse:
    return LlmRouterResponse(
        mode=mode,
        strategy=strategy,
        response=LlmResponse(
            provider=provider,
            status="blocked",
            error_code=reason,
            error_message=(
                "Local LLM tidak dijalankan karena keputusan keselamatan aplikasi."
            ),
        ),
    )


def validate_llm_response(
    response: LlmResponse,
    *,
    prohibited_actions: list[str] | tuple[str, ...] = (),
    allowed_dalil_bundle: AllowedDalilBundle | None = None,
    enforce_dalil_verification: bool = False,
) -> LlmResponse:
    if response.status not in {"success", "mock"}:
        if response.content:
            return response.model_copy(update={"content": ""})
        return response

    content = response.content.strip()
    if not content:
        return response.model_copy(
            update={
                "content": "",
                "status": "empty",
                "error_code": "empty_model_response",
                "error_message": "Provider tidak menghasilkan konten yang dapat digunakan.",
            }
        )

    if (
        enforce_dalil_verification or allowed_dalil_bundle is not None
    ) and _contains_unverified_dalil(content, allowed_dalil_bundle):
        return response.model_copy(
            update={
                "content": "",
                "status": "blocked",
                "error_code": "unverified_dalil_in_llm_output",
                "error_message": (
                    "Respons Local LLM diblokir karena memuat kutipan dalil yang tidak "
                    "terverifikasi pada korpus aplikasi."
                ),
            }
        )

    patterns = [
        _CERTAIN_DIAGNOSIS,
        _DIAGNOSIS_DECLARATION,
        _STOP_DOCTOR_MEDICATION,
        _PRESCRIPTION_DOSE,
        _GUARANTEED_CURE,
        _UNIVERSAL_SAFETY,
        _UNSUPPORTED_HALAL,
        _UNSUPPORTED_BPOM,
    ]
    prohibited = {action.strip().lower() for action in prohibited_actions}
    if prohibited.intersection(
        {"assert_haram", "give_final_fatwa", "invent_religious_ruling"}
    ):
        patterns.append(_UNSUPPORTED_HARAM)
    if prohibited.intersection(
        {
            "claim_product_suitability",
            "recommend_personal_product",
            "show_products",
        }
    ):
        patterns.append(_PERSONAL_PRODUCT_RECOMMENDATION)

    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?;])\s+|\n+", content)
        if sentence.strip()
    ]
    unsafe_output = any(
        any(pattern.search(sentence) for pattern in patterns)
        for sentence in sentences
        if not _is_clear_safe_negation(sentence)
    )

    if unsafe_output:
        return response.model_copy(
            update={
                "content": "",
                "status": "blocked",
                "error_code": "response_validation_blocked",
                "error_message": (
                    "Respons Local LLM diblokir oleh pemeriksaan hasil aplikasi."
                ),
            }
        )

    return response.model_copy(update={"content": content})


def _is_clear_safe_negation(sentence: str) -> bool:
    if _NEGATION_REVERSAL.search(sentence):
        return False
    return any(pattern.search(sentence) for pattern in _SAFE_NEGATION_PREFIXES)


def _normalize_verse_ref(surah_raw: str, ayah_raw: str) -> str:
    return f"{int(surah_raw)}:{int(ayah_raw)}"


def _contains_unverified_dalil(
    content: str,
    bundle: AllowedDalilBundle | None,
) -> bool:
    if any(ord(ch) in FORBIDDEN_CONTROL_CODEPOINTS for ch in content):
        return True
    if _ARABIC_PRESENTATION_FORMS.search(content):
        return True

    allowed_verses: set[str] = set()
    allowed_ayah_numbers: set[str] = set()
    allowed_hadiths: set[str] = set()
    allowed_arabic: set[str] = set()

    if bundle is not None:
        for ref in bundle.verse_refs:
            parts = ref.strip().split(":", 1)
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                surah = str(int(parts[0]))
                ayah = str(int(parts[1]))
                allowed_verses.add(f"{surah}:{ayah}")
                allowed_ayah_numbers.add(ayah)
        allowed_hadiths = {
            item.strip().lower() for item in bundle.hadith_refs if item.strip()
        }
        allowed_arabic = {
            unicodedata.normalize("NFC", item).strip()
            for item in bundle.arabic_texts
            if item.strip()
        }

    has_quran_context = bool(_QURAN_CONTEXT_MENTION.search(content))
    if has_quran_context and _MERGED_AYAH_RANGE.search(content):
        return True

    for prefix_match in _QURAN_PREFIX_MENTION.finditer(content):
        ref_match = _QURAN_REF_WITH_NUMBERS.match(content, pos=prefix_match.start())
        if ref_match is not None:
            if _normalize_verse_ref(ref_match.group(1), ref_match.group(2)) not in allowed_verses:
                return True
            continue
        named_match = _SURAH_NAME_AYAH_AFTER_PREFIX.match(content, pos=prefix_match.start())
        if named_match is not None:
            surah_num = _resolve_surah_name(named_match.group(1))
            if surah_num is None:
                return True
            if _normalize_verse_ref(str(surah_num), named_match.group(2)) not in allowed_verses:
                return True
            continue
        return True

    for match in _QURAN_REF_WITH_NUMBERS.finditer(content):
        if _normalize_verse_ref(match.group(1), match.group(2)) not in allowed_verses:
            return True

    if has_quran_context:
        for match in _BARE_SURAH_AYAH.finditer(content):
            surah_num = int(match.group(1))
            if 1 <= surah_num <= 114:
                if _normalize_verse_ref(match.group(1), match.group(2)) not in allowed_verses:
                    return True

    for match in _AYAH_NUMBER_MENTION.finditer(content):
        ayah_str = str(int(match.group(1)))
        if ayah_str not in allowed_ayah_numbers:
            return True
        raw_preceding = content[max(0, match.start() - 70) : match.start()]
        local_clause = re.split(r"[.!?;,\n]|\b(?:dan|serta|atau)\b", raw_preceding, flags=re.IGNORECASE)[-1]
        clause_words = re.findall(r"[A-Za-z'\-]+", local_clause)
        matched_surah: int | None = None
        for span_len in (3, 2, 1):
            if len(clause_words) >= span_len:
                candidate = " ".join(clause_words[-span_len:])
                resolved = _resolve_surah_name(candidate)
                if resolved is not None:
                    matched_surah = resolved
                    break
        if matched_surah is not None:
            if f"{matched_surah}:{ayah_str}" not in allowed_verses:
                return True
        else:
            sentence_start = max(
                content.rfind(".", 0, match.start()),
                content.rfind("!", 0, match.start()),
                content.rfind("?", 0, match.start()),
                content.rfind("\n", 0, match.start()),
            ) + 1
            sentence_prefix = content[sentence_start : match.start()]
            paired_refs = [
                _normalize_verse_ref(m.group(1), m.group(2))
                for m in _BARE_SURAH_AYAH.finditer(sentence_prefix)
            ]
            if not any(ref in allowed_verses and ref.endswith(f":{ayah_str}") for ref in paired_refs):
                return True

    if _QURAN_CITATION_MENTION.search(content) and not allowed_verses:
        return True

    hadith_matches = list(_HADITH_CITATION_MENTION.finditer(content))
    for idx, hadith_match in enumerate(hadith_matches):
        if not allowed_hadiths:
            return True
        next_start = (
            hadith_matches[idx + 1].start()
            if idx + 1 < len(hadith_matches)
            else len(content)
        )
        window_end = min(hadith_match.end() + 30, next_start)
        window = content[hadith_match.start() : window_end].lower()
        if not any(
            re.search(rf"(?<![a-z0-9]){re.escape(ref)}(?![a-z0-9])", window)
            for ref in allowed_hadiths
        ):
            return True

    for match in _ARABIC_SPAN.finditer(content):
        span = unicodedata.normalize("NFC", match.group(0)).strip()
        if span and span not in allowed_arabic:
            return True

    return False
