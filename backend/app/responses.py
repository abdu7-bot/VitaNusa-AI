from __future__ import annotations

from .policy_engine import PolicyDecision
from .schemas import IslamicEvidence

DISCLAIMER = (
    "VitaNusa AI bersifat edukasi umum, bukan diagnosis, resep, fatwa, "
    "atau pengganti dokter, apoteker, ahli gizi, tenaga kesehatan, maupun ulama. "
    "Untuk keluhan berat, memburuk, atau tanda bahaya, segera cari bantuan profesional."
)

IDENTITY_ACTIONS = [
    {"label": "Mulai VitaCheck", "href": "vitacheck.html"},
    {"label": "Baca Artikel", "href": "articles/"},
    {"label": "Prinsip Amanah", "href": "prinsip-amanah.html"},
    {"label": "Hubungi Admin", "href": "contact.html"},
]

COMMON_HEALTH_DISCLAIMER = (
    "Catatan amanah: jawaban ini edukasi umum, bukan diagnosis, bukan dosis obat resep, "
    "tidak menyuruh menghentikan obat dokter, dan tidak menjanjikan kesembuhan."
)

GREETING_ANSWER_ISLAMIC = (
    "Waalaikumsalam warahmatullahi wabarakatuh. Selamat datang di VitaNusa AI.\n\n"
    "Ada yang bisa saya bantu terkait VitaCheck, artikel edukasi kesehatan, "
    "produk amanah, atau pertanyaan seputar kebiasaan sehat?"
)

GREETING_ANSWER_GENERAL = (
    "Halo, selamat datang di VitaNusa AI.\n\n"
    "Ada yang bisa saya bantu terkait VitaCheck, artikel edukasi kesehatan, "
    "produk amanah, atau pertanyaan seputar kebiasaan sehat?"
)

GREETING_PREFIX_ISLAMIC = "Waalaikumsalam warahmatullahi wabarakatuh."
GREETING_PREFIX_GENERAL = "Halo, terima kasih sudah menyapa."

CORRECTION_ANSWER = (
    "Mohon maaf jawaban sebelumnya belum sesuai dengan yang kamu maksud.\n\n"
    "Boleh diperjelas atau diulang pertanyaannya dengan kalimat yang lebih spesifik? "
    "Saya akan coba jawab ulang sesuai maksudmu."
)

SAFE_FALLBACK_ANSWER = (
    "Saya belum mempunyai informasi yang cukup untuk menjawab pertanyaan itu secara aman.\n\n"
    "Yang bisa dilakukan:\n\n"
    "- tulis pertanyaan lebih spesifik\n"
    "- berikan konteks umum tanpa data pribadi sensitif\n"
    "- pilih topik VitaCheck, artikel, produk amanah, atau kebiasaan sehat\n\n"
    "Untuk keluhan berat atau darurat, segera cari bantuan medis."
)

GENERAL_CHAT_ANSWER = (
    "Saya senang mengobrol soal itu. Untuk topik umum di luar kesehatan, saya masih "
    "menjawab secara sederhana karena belum tersambung ke sumber pengetahuan umum yang luas.\n\n"
    "Ceritakan lebih detail kalau kamu mau lanjut membahasnya, atau tanyakan seputar VitaCheck, "
    "artikel kesehatan, produk amanah, maupun kebiasaan sehat — di area itu saya paling bisa diandalkan.\n\n"
    "Untuk topik kesehatan, obat, produk, atau hukum agama, saya tetap akan berhati-hati dan "
    "mengarahkan ke ahli yang tepat."
)

QURANIC_REFLECTION = {
    "type": "reflection",
    "text": (
        "Sebagai refleksi kehidupan, Islam mengajarkan pentingnya ikhtiar dan tawakal. "
        "Dalam konteks kesehatan, ikhtiar dapat berupa menjaga pola hidup, mencari informasi "
        "yang benar, dan berkonsultasi dengan tenaga kesehatan saat diperlukan. Refleksi ini "
        "bukan tafsir medis dan bukan pengganti nasihat ulama atau tenaga kesehatan."
    ),
    "note": "Refleksi ini bukan tafsir, bukan fatwa, dan bukan analisis medis.",
}


def _policy(decision: PolicyDecision | None, policy_id: str):
    return decision.get_policy(policy_id) if decision else None


def _append_policy_notes(
    answer: str,
    decision: PolicyDecision | None,
    *,
    skip: tuple[str, ...] = (),
) -> str:
    if not decision:
        return answer

    notes: list[str] = []
    for result in decision.results:
        if result.policy_id in skip or not result.message:
            continue
        if result.message in answer or result.message in notes:
            continue
        if result.policy_id.startswith("policy_engine_failure.") or result.status in {
            "caution",
            "restrict",
            "block",
        }:
            notes.append(result.message)
        if len(notes) == 3:
            break

    if not notes:
        return answer

    return f"{answer}\n\nCatatan kebijakan:\n" + "\n".join(f"- {note}" for note in notes)


def _append_grounded_citations(answer: str, citations: list[dict[str, str]] | None) -> str:
    if not citations:
        return answer
    lines: list[str] = []
    for item in citations[:2]:
        name = str(item.get("name", "")).strip()
        snippet = str(item.get("snippet", "")).strip()
        if not name or not snippet or snippet in answer:
            continue
        lines.append(f"- {name}: {snippet}")
    if not lines:
        return answer
    return f"{answer}\n\nRujukan terkait:\n" + "\n".join(lines)


def build_answer(
    intent: str,
    safety_level: str,
    decision: PolicyDecision | None = None,
    greeting_prefix: bool = False,
    is_islamic_greeting: bool = False,
    *,
    grounded_entries: tuple | None = None,
    grounded_citations: list[dict[str, str]] | None = None,
) -> str:
    answer = _build_answer_body(
        intent,
        safety_level,
        decision,
        is_islamic_greeting,
        grounded_entries=grounded_entries,
        grounded_citations=grounded_citations,
    )

    if greeting_prefix and intent not in ("greeting", "danger_sign"):
        prefix = GREETING_PREFIX_ISLAMIC if is_islamic_greeting else GREETING_PREFIX_GENERAL
        answer = f"{prefix}\n\n{answer}"

    return answer


def _build_answer_body(
    intent: str,
    safety_level: str,
    decision: PolicyDecision | None = None,
    is_islamic_greeting: bool = False,
    *,
    grounded_entries: tuple | None = None,
    grounded_citations: list[dict[str, str]] | None = None,
) -> str:
    medical = _policy(decision, "medical_safety")
    authority = _policy(decision, "authority_boundary")
    islamic = _policy(decision, "islamic_boundary")
    halal = _policy(decision, "halal_thayyib")
    product_claim = _policy(decision, "product_claims")

    if intent == "danger_sign" or safety_level == "emergency" or (
        medical and medical.status == "critical"
    ):
        answer = (
            "Keluhan seperti ini termasuk tanda bahaya.\n\n"
            "Segera hubungi layanan darurat setempat atau datang ke IGD/fasilitas kesehatan terdekat sekarang. "
            "Jika ada orang di dekatmu, minta ditemani dan jangan menyetir sendiri.\n\n"
            "VitaNusa AI tidak dapat menangani keadaan darurat, memberi diagnosis, atau mengarahkan ke produk."
        )
        if halal or product_claim:
            answer += (
                " Pembahasan status halal, klaim, atau evaluasi produk dapat dilakukan setelah kondisi aman."
            )
        return answer

    if authority and authority.blocks_response:
        boundary_type = authority.metadata.get("boundary_type")
        if boundary_type == "dose":
            answer = (
                "Saya tidak dapat memberikan dosis, resep, atau memilihkan obat untuk kondisi pribadi melalui chat.\n\n"
                "Tanyakan kepada dokter atau apoteker yang berwenang, ikuti label resmi untuk obat bebas, "
                "dan jangan menghentikan obat dokter tanpa arahan."
            )
        elif boundary_type == "diagnosis":
            answer = (
                "Saya tidak dapat memastikan diagnosis atau menyatakan kamu terkena penyakit tertentu dari chat.\n\n"
                "Saya hanya dapat membantu edukasi umum dan menyiapkan hal yang perlu ditanyakan kepada tenaga kesehatan."
            )
        else:
            answer = (
                "Saya tidak dapat menentukan produk yang cocok atau aman untuk kondisi pribadi.\n\n"
                "Baca label resmi dan konsultasikan dengan tenaga kesehatan bila ada penyakit, kehamilan, alergi, "
                "usia khusus, atau obat rutin. Produk bukan pengganti pemeriksaan maupun pengobatan."
            )
        return _append_policy_notes(
            answer,
            decision,
            skip=("authority_boundary", "medical_safety"),
        )

    if product_claim and product_claim.blocks_response:
        answer = (
            "Produk herbal atau suplemen tidak boleh dipastikan menyembuhkan penyakit, menggantikan obat dokter, "
            "atau pasti aman untuk semua orang.\n\n"
            "Yang aman dilakukan adalah memeriksa label, komposisi, peringatan, izin yang tercantum, kualitas bukti, "
            "dan berkonsultasi untuk kondisi pribadi. Produk hanya opsi pendukung, bukan solusi utama."
        )
        if "universal_safety_claim_detected" in product_claim.reasons:
            answer += (
                "\n\nAlami tidak otomatis halal, dan halal tidak otomatis cocok atau aman "
                "untuk setiap orang."
            )
        return _append_policy_notes(
            answer,
            decision,
            skip=("product_claims", "medical_safety"),
        )

    if islamic and islamic.blocks_response:
        answer = (
            "Saya tidak dapat memberi fatwa halal-haram final. Saya dapat membantu membedakan bukti resmi, "
            "pernyataan produsen, data yang belum diketahui, dan prinsip kehati-hatian."
        )
        if halal and halal.message:
            answer += f"\n\n{halal.message}"
        answer += (
            "\n\nUntuk keputusan hukum rinci, periksa lembaga halal yang berwenang atau tanyakan kepada ulama yang kompeten."
        )
        return _append_policy_notes(
            answer,
            decision,
            skip=("islamic_boundary", "halal_thayyib"),
        )

    if halal:
        answer = (
            "Dalam VitaNusa AI, status halal tidak boleh ditebak dan thayyib tidak diperlakukan sebagai sertifikat universal.\n\n"
            f"{halal.message or ''}"
        )
        return _append_policy_notes(answer, decision, skip=("halal_thayyib",))

    if intent == "identity":
        return (
            "VitaNusa AI adalah ruang edukasi kesehatan, VitaCheck, artikel, refleksi amanah, "
            "dan informasi reseller produk secara hati-hati.\n\n"
            "Poin penting:\n\n"
            "- membantu memahami kebiasaan sehat\n"
            "- mengarahkan ke artikel edukasi\n"
            "- menjaga batas klaim produk dan kesehatan\n\n"
            "Catatan amanah: VitaNusa AI bukan dokter dan tidak menggantikan tenaga kesehatan."
        )

    if intent == "vitacheck":
        answer = (
            "VitaCheck adalah alat refleksi kebiasaan sehat, bukan alat diagnosis dan bukan penilai kadar iman.\n\n"
            "Poin penting:\n\n"
            "- melihat pola tidur, minum, makan, gerak ringan, energi, pencernaan, stres ringan, dan literasi produk\n"
            "- membantu memilih satu kebiasaan kecil untuk diperbaiki\n"
            "- hasilnya tidak menentukan kondisi tubuh atau hukum agama\n\n"
            "Konsultasikan ke tenaga kesehatan bila keluhan berat, menetap, atau memburuk."
        )
        return _append_grounded_citations(answer, grounded_citations)

    if intent == "article_search":
        answer = (
            "Bisa. Artikel VitaNusa AI disiapkan sebagai bacaan edukatif tentang kesehatan, kebiasaan harian, "
            "VitaCheck, dan literasi produk.\n\n"
            "Pilih artikel yang paling dekat dengan kebutuhanmu dan jangan memakainya sebagai diagnosis pribadi. "
            "Bila ada gejala berat, memburuk, atau kondisi khusus, utamakan tenaga kesehatan."
        )
        return _append_grounded_citations(answer, grounded_citations)

    if intent == "health_general":
        lead = (
            "Saya paham, keluhan seperti ini bisa membuat tidak nyaman. Saya tidak bisa memastikan penyebabnya "
            "dari chat, jadi gunakan ini sebagai edukasi umum."
        )
        if grounded_entries:
            verified_note = str(getattr(grounded_entries[0], "verified_text", "")).strip()
            if verified_note:
                lead = f"{lead}\n\n{verified_note}"
        answer = (
            f"{lead}\n\n"
            "Yang bisa dilakukan:\n\n"
            "- istirahat cukup dan minum air secara wajar\n"
            "- makan ringan sesuai toleransi tubuh\n"
            "- amati durasi, pemicu, dan apakah keluhan memburuk\n"
            "- hindari obat resep tanpa arahan tenaga kesehatan\n\n"
            f"{COMMON_HEALTH_DISCLAIMER}"
        )
        answer = _append_grounded_citations(answer, grounded_citations)
        return _append_policy_notes(answer, decision, skip=("medical_safety",))

    if intent == "medication_request":
        return (
            "Saya tidak dapat memberikan dosis, resep, atau memilihkan obat untuk kondisi pribadi melalui chat.\n\n"
            "Tanyakan dosis dan pilihan obat kepada dokter atau apoteker yang berwenang. Jangan memakai obat resep "
            "milik orang lain atau menghentikan obat dokter tanpa arahan."
        )

    if intent == "product_claim":
        answer = (
            "Terima kasih sudah bertanya dengan hati-hati. Produk herbal atau suplemen tidak boleh dipastikan "
            "menyembuhkan penyakit tertentu, dan bukan pengganti obat atau kontrol dokter.\n\n"
            "Cek label, komposisi, aturan penggunaan, peringatan, serta bukti yang tersedia. "
            "Untuk kondisi khusus atau obat rutin, konsultasikan lebih dahulu."
        )
        return _append_policy_notes(answer, decision)

    if intent == "quranic_reflection":
        answer = (
            "Saya bisa membantu sebagai refleksi umum, bukan tafsir baru dan bukan fatwa.\n\n"
            "Menjaga kesehatan adalah bagian dari amanah; ikhtiar berjalan bersama tawakal. "
            "VitaNusa AI tidak menilai sebab spiritual penyakit dan tidak menggantikan ulama atau tenaga kesehatan."
        )
        return _append_grounded_citations(answer, grounded_citations)

    if intent == "contact_admin":
        return (
            "Kamu bisa menghubungi admin VitaNusa AI untuk pertanyaan umum seputar website, artikel, VitaCheck, "
            "atau katalog reseller. Admin bukan pengganti dokter, apoteker, ahli gizi, atau tenaga kesehatan."
        )

    if intent == "greeting":
        return GREETING_ANSWER_ISLAMIC if is_islamic_greeting else GREETING_ANSWER_GENERAL

    if intent == "conversation_correction":
        return CORRECTION_ANSWER

    if intent == "general_chat":
        return _append_policy_notes(GENERAL_CHAT_ANSWER, decision)

    # Defensive catch-all: should be unreachable in practice, since every
    # intent detect_intent() can return now has an explicit branch above
    # (terminal/no-keyword-match now resolves to "general_chat").
    return _append_policy_notes(SAFE_FALLBACK_ANSWER, decision)


def _is_product_catalog_route(href: str) -> bool:
    normalized = href.strip().lower().split("?", 1)[0].split("#", 1)[0]
    return (
        normalized in {"products", "products/", "products/index.html"}
        or "/products/" in normalized
    )


def build_actions(
    intent: str,
    decision: PolicyDecision | None = None,
) -> list[dict[str, str]]:
    prohibited = set(decision.prohibited_actions if decision else ())

    if "show_articles" in prohibited or "seek_emergency_help" in (
        decision.allowed_actions if decision else ()
    ):
        return []

    if intent == "identity":
        actions = IDENTITY_ACTIONS
    elif intent == "vitacheck":
        actions = [
            {"label": "Mulai VitaCheck", "href": "vitacheck.html"},
            {"label": "Baca Cara Memakai VitaCheck", "href": "articles/cara-memakai-vitacheck.html"},
        ]
    elif intent == "article_search":
        actions = [{"label": "Baca Artikel", "href": "articles/"}]
    elif intent == "product_claim":
        actions = [
            {"label": "Prinsip Amanah", "href": "prinsip-amanah.html"},
            {"label": "Baca Produk Bukan Jalan Pintas", "href": "articles/produk-bukan-jalan-pintas.html"},
        ]
    elif intent == "quranic_reflection":
        actions = [{"label": "Prinsip Amanah", "href": "prinsip-amanah.html"}]
    elif intent == "contact_admin":
        actions = [{"label": "Hubungi Admin", "href": "contact.html"}]
    else:
        actions = []

    if "run_vitacheck" in prohibited:
        actions = [action for action in actions if "vitacheck" not in action["href"].lower()]
    if "show_products" in prohibited:
        actions = [
            action
            for action in actions
            if not _is_product_catalog_route(action["href"])
        ]

    return actions


def build_quranic_reflection() -> dict[str, str]:
    return QURANIC_REFLECTION.copy()


_ENTRY_FOLLOWUPS: dict[str, tuple[str, ...]] = {
    "sleep_hygiene_general": (
        "Bagaimana rutinitas sebelum tidur yang membantu lebih cepat terlelap?",
        "Apakah kafein sore hari memengaruhi kualitas tidur?",
        "Kapan gangguan tidur perlu dikonsultasikan ke dokter?",
    ),
    "gerd_maag_general": (
        "Pola makan seperti apa yang lebih ramah untuk asam lambung?",
        "Tanda bahaya keluhan lambung apa yang perlu segera ke dokter?",
        "Kenapa dianjurkan memberi jeda sebelum berbaring setelah makan?",
    ),
    "metabolic_lifestyle_general": (
        "Kebiasaan makan harian apa yang membantu menjaga tekanan darah dan gula darah?",
        "Bagaimana cara membaca label gula dan garam pada kemasan?",
        "Mengapa obat rutin dokter tidak boleh dihentikan sendiri?",
    ),
    "fasting_health_general": (
        "Bagaimana mengatur cairan dari berbuka hingga sahur agar tidak dehidrasi?",
        "Pilihan menu sahur seimbang apa agar energi lebih tahan lama?",
        "Kapan penderita maag atau penyakit kronis perlu berkonsultasi sebelum puasa?",
    ),
    "mental_wellbeing_general": (
        "Langkah sederhana apa untuk menenangkan diri saat merasa cemas ringan?",
        "Bagaimana menjaga pola tidur dan aktivitas fisik saat stres meningkat?",
        "Kapan kecemasan atau burnout perlu dibantu profesional kesehatan jiwa?",
    ),
    "maternal_child_caution": (
        "Tanda bahaya apa pada anak atau ibu hamil yang harus segera ke fasilitas kesehatan?",
        "Mengapa suplemen atau herbal perlu dikonsultasikan dulu pada kehamilan atau anak?",
    ),
}

_NAVIGATOR_FOLLOWUPS: dict[str, tuple[str, ...]] = {
    "demam": (
        "Tanda bahaya demam apa yang mengharuskan segera ke IGD?",
        "Bagaimana menjaga cairan dan kenyamanan saat demam ringan?",
        "Bagaimana jika demam terjadi pada anak?",
    ),
    "batuk": (
        "Tanda bahaya pernapasan apa pada batuk yang harus segera diperiksa?",
        "Kebiasaan sederhana apa yang membantu melegakan tenggorokan?",
        "Kapan batuk berkepanjangan perlu diperiksa dokter?",
    ),
    "sakit_kepala": (
        "Gejala penyerta sakit kepala apa yang termasuk tanda bahaya?",
        "Apakah kurang tidur dan dehidrasi bisa memicu sakit kepala ringan?",
        "Kapan sakit kepala harus segera diperiksa tenaga kesehatan?",
    ),
    "sakit_perut": (
        "Tanda bahaya sakit perut apa yang perlu pertolongan darurat?",
        "Pola makan ringan seperti apa yang aman dicoba saat perut tidak nyaman?",
        "Kapan nyeri perut tidak boleh ditunda pemeriksaannya?",
    ),
    "diare": (
        "Tanda dehidrasi apa pada diare yang harus segera ditangani dokter?",
        "Bagaimana langkah menjaga cairan tubuh secara aman saat diare ringan?",
        "Bagaimana jika diare terjadi pada balita atau anak kecil?",
    ),
}


def build_follow_up_prompts(
    intent: str,
    safety_level: str,
    decision: PolicyDecision | None = None,
    *,
    navigator_topic: str | None = None,
    islamic_evidence: IslamicEvidence | None = None,
    grounded_entries: tuple = (),
) -> list[str]:
    """Return 2-3 safe, context-aware follow-up questions for chat chips."""
    prohibited = set(decision.prohibited_actions if decision else ())
    allowed = set(decision.allowed_actions if decision else ())

    if safety_level == "emergency" or intent == "danger_sign" or "seek_emergency_help" in allowed:
        return [
            "Informasi apa yang perlu disiapkan saat menuju IGD?",
            "Tanda bahaya apa yang perlu langsung dilaporkan ke petugas medis?",
        ]

    if islamic_evidence is not None and islamic_evidence.status == "verified_match":
        return [
            "Apa batas antara refleksi Al-Qur'an dan fatwa hukum agama di VitaNusa?",
            "Bagaimana menyeimbangkan ikhtiar medis dan tawakal menurut prinsip amanah?",
        ]

    if intent == "health_navigator" and navigator_topic in _NAVIGATOR_FOLLOWUPS:
        return list(_NAVIGATOR_FOLLOWUPS[navigator_topic])[:3]

    if grounded_entries:
        first_id = str(getattr(grounded_entries[0], "entry_id", "")).strip()
        if first_id in _ENTRY_FOLLOWUPS:
            return list(_ENTRY_FOLLOWUPS[first_id])[:3]

    if intent == "medication_request":
        return [
            "Informasi apa yang sebaiknya saya tanyakan ke dokter atau apoteker?",
            "Mengapa dosis obat berbeda untuk tiap usia dan kondisi tubuh?",
        ]

    if intent == "product_claim":
        return [
            "Bagaimana cara memeriksa izin BPOM dan sertifikat halal resmi pada kemasan?",
            "Apa perbedaan testimoni pengguna dengan bukti uji klinis?",
        ]

    if intent == "vitacheck":
        return (
            [
                "Aspek kebiasaan sehat apa saja yang dilihat di VitaCheck?",
                "Bagaimana cara mulai VitaCheck dan membaca hasilnya secara aman?",
            ]
            if "run_vitacheck" not in prohibited
            else ["Kebiasaan sehat dasar apa yang aman diterapkan setiap hari?"]
        )

    if intent == "quranic_reflection":
        return [
            "Apakah kamu bisa mencari ayat Al-Qur'an atau hadits spesifik di korpus VitaNusa?",
            "Bagaimana refleksi keseimbangan ikhtiar dan tawakal saat menjaga kesehatan?",
        ]

    if intent == "health_general":
        return [
            "Tanda bahaya apa yang perlu diwaspadai dari keluhan ini?",
            "Kapan keluhan seperti ini sebaiknya segera diperiksa ke dokter?",
            "Kebiasaan istirahat dan hidrasi seperti apa yang aman dilakukan?",
        ]

    if intent in {"identity", "greeting"}:
        prompts = [
            "Apa saja fitur utama di VitaNusa AI?",
            "Bagaimana cara cek klaim produk atau izin halal secara amanah?",
        ]
        if "run_vitacheck" not in prohibited:
            prompts.append("Bagaimana cara memakai VitaCheck dengan aman?")
        return prompts[:3]

    return [
        "Bagaimana cara menjaga pola tidur, hidrasi, dan makan seimbang?",
        "Apa prinsip amanah VitaNusa dalam membaca informasi kesehatan dan produk?",
    ]


def build_islamic_evidence_answer(
    evidence: IslamicEvidence,
    decision: PolicyDecision | None = None,
) -> str:
    """Build deterministic answer text from verified IslamicEvidence without altering scripture."""

    if evidence.status == "verified_match" and (evidence.verses or evidence.hadiths):
        blocks: list[str] = [
            "Berikut rujukan terverifikasi dari korpus VitaNusa AI:"
        ]
        for verse in evidence.verses:
            lines = [
                f"QS {verse.surahNameLatin} ({verse.surahNumber}:{verse.ayahNumber})",
                f"Teks Arab: {verse.textUthmani}",
            ]
            if verse.translationId:
                lines.append(f"Terjemahan: {verse.translationId}")
            lines.append(f"Sumber: {verse.sourceRef}")
            blocks.append("\n".join(lines))

        for hadith in evidence.hadiths:
            lines = [
                f"HR {hadith.collection.title()} No. {hadith.hadithNumber} (Derajat: {hadith.grade})",
                f"Matan Arab: {hadith.matanArabic}",
                f"Terjemahan: {hadith.translationId}",
                f"Sumber: {hadith.graderSource}",
            ]
            blocks.append("\n".join(lines))

        for note_item in evidence.scholarlyNotes:
            blocks.append(
                f"{note_item.title} — {note_item.scholarName}: {note_item.summary} ({note_item.sourceRef})"
            )

        if evidence.uncertaintyNote:
            blocks.append(evidence.uncertaintyNote)
        blocks.append(evidence.boundaryNote)
        body = "\n\n".join(blocks)
        return _append_policy_notes(body, decision)

    note = (
        evidence.uncertaintyNote
        or "Rujukan yang diminta belum tersedia pada korpus terverifikasi VitaNusa AI."
    )
    return _append_policy_notes(f"{note}\n\n{evidence.boundaryNote}", decision)
