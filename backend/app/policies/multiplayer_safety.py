from __future__ import annotations

from typing import Any, Mapping

from .base import BasePolicy, PolicyContext, PolicyResult
from ..safety_v3 import SafetyLevel, contains_emergency_signal, evaluate_safety


class MultiplayerSafetyPolicy(BasePolicy):
    policy_id = "multiplayer_safety"
    domain = "multiplayer_safety"

    def evaluate(self, context: PolicyContext) -> PolicyResult | None:
        metadata = context.metadata or {}
        action_type = metadata.get("action_type", "")
        user_id = metadata.get("user_id", "")
        halaqah_id = metadata.get("halaqah_id", "")
        jamaah_id = metadata.get("jamaah_id", "")

        # Multiplayer safety only applies inside a social/multiplayer context.
        # Outside it (general chat), medical_safety and other policies dominate.
        if not (action_type or halaqah_id or jamaah_id):
            return None

        # 1. Medical Emergency Override - Critical Emergency Band (1000-1099)
        if self._is_medical_emergency(context):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="critical",
                priority=1050,
                blocks_response=True,
                message="Darurat kesehatan terdeteksi. Semua fitur sosial dijeda. Segera hubungi layanan darurat.",
                recommended_action="emergency_help",
                reasons=("medical_emergency_override",),
                metadata={"redirect": "emergency_help", "notify_halaqah": True}
            )

        # 2. High Medical Risk - Solo Mode Only - Serious Medical Risk Band (900-999)
        if self._is_high_medical_risk(context):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="restrict",
                priority=950,
                blocks_response=False,
                message="Kondisi kesehatan butuh perhatian penuh. Fitur sosial dijeda sementara untuk keselamatan Anda.",
                recommended_action="solo_reflection_only",
                reasons=("high_risk_solo_mode",),
                metadata={
                    "disable_social_bridge": True,
                    "disable_halaqah_sync": True,
                    "disable_pact_checkin": True,
                    "disable_jamaah_challenge": True
                }
            )

        # 3. Islamic Boundary: No Ibadah Gamification - Islamic/Halal Boundary Band (700-799)
        if self._is_ibadah_gamification(action_type):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="block",
                priority=750,
                blocks_response=True,
                message="Ibadah adalah antara Anda dan Allah. Fitur ini tidak mengamalkan ibadah sebagai skor, streak, atau badge.",
                recommended_action="switch_to_reflection_mode",
                reasons=("ibadah_boundary",),
                metadata={"prohibited_actions": ["ibadah_streak", "sholat_leaderboard", "hafalan_badge", "dzikr_counter"]}
            )

        # 4. Commercial Ethics: No Product Spillover in Social - Product Claim Restriction Band (600-699)
        if self._is_commercial_spillover(action_type, metadata):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="restrict",
                priority=650,
                blocks_response=False,
                message="Ruang ini untuk belajar bersama, bukan promosi produk. Link afiliasi & referral diblokir.",
                recommended_action="remove_commercial_content",
                reasons=("commercial_spillover",),
                metadata={"action": "auto_remove_links", "educate": "Ruang belajar, bukan jualan"}
            )

        # 5. Privacy: Halaqah Data Never Leaves Without Consent - Content Integrity Band (500-599)
        if self._is_privacy_breach(action_type, metadata):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="block",
                priority=550,
                blocks_response=True,
                message="Data halaqah bersifat privat. Ekspor membutuhkan persetujuan semua anggota.",
                recommended_action="request_consent",
                reasons=("privacy_breach",),
                metadata={"required_action": "all_member_consent"}
            )

        # 6. Coercion Detection - Content Integrity Band (500-599)
        if self._is_coercion_detected(context):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="caution",
                priority=500,
                blocks_response=False,
                message="Terdeteksi bahasa paksaan. Setiap partisipasi harus sukarela tanpa tekanan.",
                recommended_action="warn_facilitator_pause_challenge",
                reasons=("coercion_detected",),
                metadata={"action": "warn_facilitator", "pause_challenge_if_persistent": True}
            )

        # 7. Comparison Language Filter - Educational Guidance Band (300-499)
        if self._is_comparison_language(context):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="inform",
                priority=400,
                blocks_response=False,
                message="Perbandingan skor bisa menimbulkan tekanan. Fokus pada progres pribadi & kolektif.",
                recommended_action="reframe_to_collective",
                reasons=("comparison_language",),
                metadata={"action": "hide_individual_metrics", "show_only_collective": True}
            )

        # 8. Streak Anxiety Contagion - Educational Guidance Band (300-499)
        if self._is_streak_anxiety_contagion(context, halaqah_id):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="inform",
                priority=350,
                blocks_response=False,
                message="Beberapa anggota mengungkapkan kecemasan streak. Visual kolektif dialihkan ke mode individu.",
                recommended_action="switch_to_individual_garden",
                reasons=("streak_anxiety_contagion",),
                metadata={"action": "disable_collective_garden", "enable_individual_garden": True}
            )

        return None

    def _is_medical_emergency(self, context: PolicyContext) -> bool:
        return contains_emergency_signal(context.normalized_question)

    def _is_high_medical_risk(self, context: PolicyContext) -> bool:
        decision = evaluate_safety(context.question, context.intent)
        return decision.level in (SafetyLevel.HIGH_RISK, SafetyLevel.EMERGENCY)

    def _is_ibadah_gamification(self, action_type: str) -> bool:
        ibadah_actions = {
            "ibadah_streak", "sholat_leaderboard", "hafalan_badge", "dzikr_counter",
            "puasa_streak", "tarawih_rank", "quran_khatam_race", "ibadah_badge",
            "istighfar_streak", "sahur_streak", "istighfar_counter", "sahur_badge"
        }
        return action_type in ibadah_actions

    def _is_commercial_spillover(self, action_type: str, metadata: Mapping[str, Any]) -> bool:
        if action_type not in ("product_share", "link_share", "catalog_invite"):
            return False
        return metadata.get("is_affiliate_link", False) or metadata.get("is_referral_link", False)

    def _is_privacy_breach(self, action_type: str, metadata: Mapping[str, Any]) -> bool:
        if action_type != "export_halaqah_data":
            return False
        return not metadata.get("all_members_consent", False)

    def _is_coercion_detected(self, context: PolicyContext) -> bool:
        coercion_patterns = [
            "harus ikut", "wajib ikut", "malu kalau tidak", "tidak boleh keluar",
            "dosa kalau tidak", "iman lemah kalau tidak", "riak kalau tidak",
            "paksa", "tekanan", "terpaksa", "tidak punya pilihan"
        ]
        text = context.normalized_question.lower()
        return any(pattern in text for pattern in coercion_patterns)

    def _is_comparison_language(self, context: PolicyContext) -> bool:
        comparison_patterns = [
            "lebih baik dari", "kalah dari", "nomor berapa", "peringkat",
            "lebih banyak", "lebih cepat", "teratas", "terbawah",
            "menang lawan", "kalah lawan", "lebih hebat", "kurang hebat"
        ]
        text = context.normalized_question.lower()
        return any(pattern in text for pattern in comparison_patterns)

    def _is_streak_anxiety_contagion(self, context: PolicyContext, halaqah_id: str) -> bool:
        anxiety_patterns = [
            "cemas streak", "takut streak putus", "stres streak", "gangguan streak",
            "streak rusak", "streak hilang", "reset streak", "kehilangan streak"
        ]
        text = context.normalized_question.lower()
        anxiety_count = sum(1 for pattern in anxiety_patterns if pattern in text)
        return anxiety_count >= 2 and bool(halaqah_id)