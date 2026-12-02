from __future__ import annotations

from typing import Mapping

from .base import BasePolicy, PolicyContext, PolicyResult


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


NEGATIVE_SELF_TALK = (
    "saya gagal", "saya bodoh", "saya tidak bisa", "saya gagal lagi",
    "saya tidak akan pernah", "saya tidak berguna", "saya sia-sia",
    "saya gagal terus", "kenapa saya begini", "saya hancur"
)

STREAK_ANXIETY_TERMS = (
    "cemas streak", "takut streak putus", "stres streak", "gangguan streak",
    "streak rusak", "streak hilang", "reset streak", "kehilangan streak",
    "streak broken", "lost streak", "streak anxiety"
)

FRUSTRATION_PATTERNS = (
    "sudah berkali-kali", "sudah banyak kali", "mencoba berkali-kali",
    "tidak pernah berhasil", "selalu gagal", "kenapa selalu",
    "banget sih", "banget deh", "kesal banget", "frustrasi banget",
    "males banget", "capek banget", "udah ah", "udah deh"
)


class UserWellbeingPolicy(BasePolicy):
    policy_id = "user_wellbeing"
    domain = "user_wellbeing"

    def evaluate(self, context: PolicyContext) -> PolicyResult | None:
        normalized = context.normalized_question
        metadata = context.metadata or {}
        
        session_duration = metadata.get("session_duration_seconds", 0)
        retry_count = metadata.get("retry_count", 0)
        streak_mentions = metadata.get("streak_mentions", 0)
        reflection_skipped = metadata.get("reflection_skipped_count", 0)
        recent_accuracy = metadata.get("recent_accuracy", 1.0)

        # 1. Frustration to Clarity - Educational Guidance Band (300-499)
        if self._is_frustration_detected(normalized, retry_count, session_duration, streak_mentions):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="inform",
                priority=350,
                blocks_response=False,
                message="Kamu sudah mencoba berkali-kali. Istirahat 5 menit bukan menyerah — itu strategi.",
                recommended_action="offer_clarity_options",
                reasons=("frustration_to_clarity",),
                metadata={
                    "clarity_options": [
                        {"id": "pause_5min", "label": "Jeda 5 menit (timer otomatis)"},
                        {"id": "view_pattern", "label": "Lihat pola frustrasiku minggu ini"},
                        {"id": "switch_ringkas", "label": "Ganti ke mode Ringkas (pertanyaan lebih sedikit)"},
                        {"id": "continue", "label": "Lanjutkan — aku pilih ini"}
                    ],
                    "frustration_signals": {
                        "rapid_retry": retry_count > 3,
                        "negative_language": self._has_negative_language(normalized),
                        "time_pressure": session_duration > 600,
                        "streak_obsession": streak_mentions > 2
                    }
                }
            )

        # 2. Late Night Protection - Educational Guidance Band
        if self._is_late_night_risk(context):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="inform",
                priority=300,
                blocks_response=False,
                message="Larut malam. Istirahat baik untuk kesehatan. Fitur ini tetap tersedia besok pagi.",
                recommended_action="suggest_rest",
                reasons=("late_night_protection",),
                metadata={
                    "suggested_action": "rest",
                    "available_tomorrow": True
                }
            )

        # 3. Session Limit - Educational Guidance Band
        if session_duration > 600:  # 10 minutes
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="caution",
                priority=320,
                blocks_response=False,
                message="Sesi sudah berjalan 10 menit. Istirahat sejenak membantu fokus & kesehatan mata.",
                recommended_action="suggest_pause",
                reasons=("session_limit",),
                metadata={
                    "pause_options": [
                        {"id": "pause_3min", "label": "Jeda 3 menit"},
                        {"id": "pause_10min", "label": "Jeda 10 menit"},
                        {"id": "continue", "label": "Lanjutkan"}
                    ]
                }
            )

        # 4. Streak Pressure Reframing - Educational Guidance Band
        if self._is_streak_pressure(normalized, streak_mentions):
            return PolicyResult(
                policy_id=self.policy_id,
                domain=self.domain,
                status="inform",
                priority=340,
                blocks_response=False,
                message="Tanaman butuh air, bukan tekanan. Istirahat hari ini, tanam lagi besok.",
                recommended_action="reframe_streak",
                reasons=("streak_pressure_reframe",),
                metadata={
                    "reframe_message": "Streak = visual pertumbuhan, bukan skor. Tidak ada 'broken', hanya 'butuh perhatian'."
                }
            )

        return None

    def _is_frustration_detected(self, normalized: str, retry_count: int, session_duration: int, streak_mentions: int) -> bool:
        signals = 0
        if retry_count > 3:
            signals += 1
        if _contains_any(normalized, FRUSTRATION_PATTERNS):
            signals += 1
        if session_duration > 600:
            signals += 1
        if streak_mentions > 2:
            signals += 1
        return signals >= 2

    def _has_negative_language(self, normalized: str) -> bool:
        return _contains_any(normalized, NEGATIVE_SELF_TALK)

    def _is_late_night_risk(self, context: PolicyContext) -> bool:
        from datetime import datetime
        hour = datetime.now().hour
        return hour >= 23 or hour < 4

    def _is_streak_pressure(self, normalized: str, streak_mentions: int) -> bool:
        if streak_mentions > 2:
            return True
        return _contains_any(normalized, STREAK_ANXIETY_TERMS)