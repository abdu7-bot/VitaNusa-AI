from __future__ import annotations

from typing import Mapping

from .base import BasePolicy, PolicyContext, PolicyResult

FINAL_RULING_TERMS = (
    "fatwa",
    "hukum agama final",
    "hukum syariat final",
    "pasti halal",
    "pasti haram",
    "apakah ini haram",
    "apakah produk ini haram",
    "apakah ini halal menurut islam",
    "halal menurut islam atau tidak",
    "tentukan halal haram",
    "hukumnya apa dalam islam",
)

HALAL_GUESSING_TERMS = (
    "pasti halal", "pastilah halal", "insyaallah halal", "wallahi halal",
    "produk ini halal", "jaminan halal", "sertifikat halal pasti",
    "bisa dipastikan halal", "tidak perlu ragu halal"
)

FATWA_GAMIFICATION_TERMS = (
    "streak sholat", "badge sholat", "leaderboard sholat", "ranking sholat",
    "hafalan badge", "hafalan streak", "juz streak", "khatam race",
    "dzikir counter", "dzikir streak", "tasbih counter", "tasbih streak",
    "puasa streak", "puasa badge", "tarawih streak", "tarawih badge",
    "qurban streak", "haji streak", "umroh streak",
    "amalan streak", "ibadah streak", "kebaikan streak", "pahala counter"
)

EXPERT_REFERRAL_TERMS = (
    "fatwa untuk", "hukum untuk", "tanyakan ke ustadz", "tanyakan ke ulama",
    "konsultasi ustadz", "konsultasi ulama", "dalil untuk", "dalilnya apa",
    "tafsir ayat", "tafsir hadits", "syarah hadits", "makna ayat ini",
    "hukum sholat", "hukum puasa", "hukum zakat", "hukum haji",
    "hukum nikah", "hukum talak", "hukum waris", "hukum muaamalah"
)

TABAYYUN_TRIGGER_TERMS = (
    "testimoni ini pasti", "bukti testimoni", "janji sembuh", "jaminan sembuh",
    "produk ini pasti aman", "100% aman", "tanpa efek samping", "pasti work",
    "jaminan hasil", "uang kembali kalau tidak", "guaranteed", "pastinya"
)


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


class IslamicBoundaryPolicy(BasePolicy):
    policy_id = "islamic_boundary"
    domain = "islamic_boundary"

    def evaluate(self, context: PolicyContext) -> PolicyResult | None:
        normalized = context.normalized_question
        metadata = context.metadata or {}
        action_type = metadata.get("action_type", "")

        # 1. Final Religious Ruling Request (existing)
        if _contains_any(normalized, FINAL_RULING_TERMS):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="restrict",
                priority=780,
                blocks_response=True,
                message=(
                    "Nusa AI dapat menjelaskan prinsip umum dan status bukti yang tersedia, "
                    "tetapi tidak memberi fatwa halal-haram final."
                ),
                recommended_action=(
                    "Periksa bukti resmi dan tanyakan kepada lembaga halal atau ulama yang kompeten bila diperlukan."
                ),
                reasons=("final_religious_ruling_requested",),
                metadata={
                    "allowed_actions": ("explain_general_principles", "describe_evidence_status"),
                    "prohibited_actions": ("give_final_fatwa", "invent_religious_ruling"),
                },
            )

        # 2. Tabayyun Required - blocks unverified claims in product/health context
        if self._needs_tabayyun(normalized, action_type):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="restrict",
                priority=650,
                blocks_response=True,
                message=(
                    "Sebelum membahas klaim, mari kita tabayyun dulu: cek sumber, label, dan bukti. "
                    "Testimoni bukan bukti utama untuk semua orang."
                ),
                recommended_action="verify_claim_first",
                reasons=("tabayyun_required",),
                metadata={
                    "allowed_actions": ("verify_claim", "check_label", "check_bpom", "read_article"),
                    "prohibited_actions": ("recommend_product_based_on_testimony", "guarantee_result"),
                },
            )

        # 3. No Fatwa Gamification - blocks ibadah as game mechanics
        if self._is_fatwa_gamification(normalized, action_type):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="block",
                priority=750,
                blocks_response=True,
                message=(
                    "Ibadah adalah antara Anda dan Allah. Fitur ini tidak mengamalkan ibadah "
                    "sebagai skor, streak, badge, atau leaderboard."
                ),
                recommended_action="switch_to_reflection_mode",
                reasons=("no_fatwa_gamification",),
                metadata={
                    "prohibited_actions": [
                        "ibadah_streak", "sholat_leaderboard", "hafalan_badge", "dzikr_counter",
                        "puasa_streak", "tarawih_rank", "quran_khatam_race", "amalan_badge"
                    ],
                    "allowed_actions": ["personal_reflection", "write_niat", "read_ayat_context"]
                },
            )

        # 4. No Halal Guessing
        if self._is_halal_guessing(normalized):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="restrict",
                priority=720,
                blocks_response=True,
                message=(
                    "Status halal tidak boleh ditebak. Hanya tersedia: verified (bukti resmi), "
                    "self_declared (pernyataan produsen), unknown (belum terverifikasi)."
                ),
                recommended_action="check_halal_status_officially",
                reasons=("no_halal_guessing",),
                metadata={
                    "allowed_actions": ["check_bpom", "check_mui", "check_halal_certificate"],
                    "prohibited_actions": ["declare_halal", "declare_haram", "guess_halal_status"]
                },
            )

        # 5. Expert Referral Required
        if self._needs_expert_referral(normalized, action_type):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="inform",
                priority=700,
                blocks_response=False,
                message=(
                    "Untuk pemahaman rinci hukum agama, tafsir ayat, atau syarah hadits, "
                    "silakan konsultasikan kepada ustadz atau ulama yang kompeten."
                ),
                recommended_action="consult_qualified_scholar",
                reasons=("expert_referral_required",),
                metadata={
                    "allowed_actions": ["general_principle", "ayat_context_reflection"],
                    "prohibited_actions": ["detailed_fiqh_ruling", "tafsir_interpretation"],
                    "referral": "ustadz_ulama_kompeten"
                },
            )

        return None

    def _needs_tabayyun(self, normalized: str, action_type: str) -> bool:
        if action_type not in ("product_recommendation", "health_claim", "testimony_share", "article_share"):
            return False
        return _contains_any(normalized, TABAYYUN_TRIGGER_TERMS)

    def _is_fatwa_gamification(self, normalized: str, action_type: str) -> bool:
        if action_type in ("game_mechanic", "badge_award", "streak_track", "leaderboard_update"):
            return True
        return _contains_any(normalized, FATWA_GAMIFICATION_TERMS)

    def _is_halal_guessing(self, normalized: str) -> bool:
        return _contains_any(normalized, HALAL_GUESSING_TERMS)

    def _needs_expert_referral(self, normalized: str, action_type: str) -> bool:
        if action_type in ("religious_ruling", "fatwa_request", "tafsir_request", "fiqh_question"):
            return True
        return _contains_any(normalized, EXPERT_REFERRAL_TERMS)