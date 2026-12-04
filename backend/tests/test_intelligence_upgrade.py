from __future__ import annotations

import asyncio
import json
import unittest
from dataclasses import replace

import httpx

from app.conversation_memory import (
    CONVERSATION_MEMORY,
    ConversationTurn,
    build_history_messages,
    resolve_contextual_followup,
)
from app.intent_router import detect_intent
from app.knowledge_base import retrieve_grounded_knowledge
from app.llm.config import LocalLlmConfig, ProviderRuntimeConfig
from app.llm.http_providers import LiveOllamaProvider
from app.llm.models import LlmMessage, LlmRequest
from app.main import ask_ai, ask_ai_stream
from app.schemas import AskRequest


class ContextualFollowUpMemoryTests(unittest.TestCase):
    def test_followup_after_fever_inherits_topic_and_escalates_safety(self) -> None:
        session_id = "intel-followup-fever-child"
        first = asyncio.run(
            ask_ai(AskRequest(question="Saya demam sejak semalam", sessionId=session_id))
        )
        self.assertEqual(first.intent, "health_navigator")
        self.assertTrue(first.followUpPrompts)

        second = asyncio.run(
            ask_ai(
                AskRequest(
                    question="Kalau untuk anak kecil gimana?",
                    sessionId=session_id,
                )
            )
        )
        self.assertEqual(second.intent, "health_navigator")
        self.assertEqual(second.safetyLevel, "high")
        self.assertTrue(second.sources)
        self.assertTrue(second.followUpPrompts)

    def test_followup_after_sleep_stays_grounded_on_sleep_hygiene(self) -> None:
        session_id = "intel-followup-sleep"
        asyncio.run(
            ask_ai(AskRequest(question="Saya susah tidur akhir-akhir ini", sessionId=session_id))
        )
        followup = asyncio.run(
            ask_ai(AskRequest(question="Terus caranya gimana?", sessionId=session_id))
        )
        self.assertEqual(followup.intent, "health_general")
        self.assertIn("sleep hygiene", followup.answer.lower())
        self.assertTrue(followup.followUpPrompts)

    def test_emergency_always_overrides_casual_session_history(self) -> None:
        session_id = "intel-emergency-override"
        asyncio.run(ask_ai(AskRequest(question="Saya susah tidur", sessionId=session_id)))
        urgent = asyncio.run(
            ask_ai(
                AskRequest(
                    question="Tiba-tiba sesak napas berat dan nyeri dada hebat",
                    sessionId=session_id,
                )
            )
        )
        self.assertEqual(urgent.intent, "danger_sign")
        self.assertEqual(urgent.safetyLevel, "emergency")
        joined_prompts = " ".join(urgent.followUpPrompts).lower()
        self.assertIn("igd", joined_prompts)
        self.assertNotIn("vitacheck", joined_prompts)
        self.assertNotIn("produk", joined_prompts)

    def test_resolve_contextual_followup_and_build_history_messages(self) -> None:
        turns = [
            ConversationTurn(
                question="Saya sering maag dan perih lambung",
                intent="health_general",
                safety_level="low",
                answer="Edukasi umum keluhan lambung ringan...",
            )
        ]
        resolved = resolve_contextual_followup(
            "Boleh makan makanan pedas sedikit?",
            turns,
            current_intent="general_chat",
            current_safety_level="low",
        )
        self.assertTrue(resolved["is_followup"])
        self.assertEqual(resolved["inherited_intent"], "health_general")
        self.assertIn("maag", str(resolved["retrieval_query"]).lower())

        structured = build_history_messages(turns, max_turns=4)
        self.assertEqual(len(structured), 2)
        self.assertEqual(structured[0]["role"], "user")
        self.assertEqual(structured[1]["role"], "assistant")

        # Keep shared global memory isolated after test assertions.
        CONVERSATION_MEMORY.record_turn(
            "intel-cleanup", question="Halo", intent="greeting", safety_level="low", answer="Halo"
        )


class StructuredLlmHistoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_live_ollama_includes_structured_history_messages(self) -> None:
        captured: dict[str, object] = {}

        def handler(http_req: httpx.Request) -> httpx.Response:
            captured["payload"] = json.loads(http_req.content.decode("utf-8"))
            return httpx.Response(200, json={"message": {"content": "Jawaban terstruktur aman."}})

        config = replace(
            LocalLlmConfig(),
            mode="live",
            strategy="priority",
            providers=("ollama",),
            provider="ollama",
            model="gemma3:1b",
            timeout_seconds=1.0,
            ollama=ProviderRuntimeConfig(enabled=True, base_url="http://127.0.0.1:11434"),
        )
        req = LlmRequest(
            system_prompt="Patuhi batas aman.",
            user_message="Terus caranya gimana?",
            history_messages=[
                LlmMessage(role="user", content="Saya susah tidur"),
                LlmMessage(role="assistant", content="Jaga jam tidur konsisten."),
            ],
            intent="health_general",
            safety_level="low",
        )
        res = await LiveOllamaProvider(config, transport=httpx.MockTransport(handler)).generate(req)
        self.assertEqual(res.status, "success")
        msgs = captured["payload"]["messages"]
        self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant", "user"])
        self.assertEqual(msgs[1]["content"], "Saya susah tidur")
        self.assertEqual(msgs[3]["content"], "Terus caranya gimana?")


class ExpandedIntentsKnowledgeAndStreamTests(unittest.TestCase):
    def test_new_health_and_islamic_keywords_route_and_ground_cleanly(self) -> None:
        topics = (
            ("Saya sering maag dan asam lambung naik", "porsi kecil"),
            ("Bagaimana menjaga pola hidup saat puasa?", "berbuka"),
            ("Bagaimana menjaga tekanan darah tinggi tetap terkendali?", "terapi dokter"),
            ("Akhir-akhir ini saya cemas dan burnout", "napas teratur"),
            ("Bagaimana keluhan ringan pada ibu hamil?", "bidan"),
        )
        for question, expected_phrase in topics:
            with self.subTest(question=question):
                resp = asyncio.run(ask_ai(AskRequest(question=question)))
                self.assertEqual(resp.intent, "health_general")
                self.assertIn(expected_phrase, resp.answer.lower())
                self.assertTrue(resp.followUpPrompts)

        hadith_intent = detect_intent("Tolong carikan hadits shahih tentang niat")
        self.assertEqual(hadith_intent["intent"], "quranic_reflection")

    def test_retrieve_grounded_knowledge_returns_structured_citations(self) -> None:
        grounded = retrieve_grounded_knowledge("vitacheck", "bagaimana cara memakai vitacheck")
        self.assertTrue(grounded["entries"])
        self.assertEqual(grounded["entries"][0].entry_id, "vitacheck_overview")
        self.assertIsInstance(grounded["citations"], list)

    def test_ask_stream_done_event_includes_followups_and_sources(self) -> None:
        async def collect() -> list[str]:
            stream_resp = await ask_ai_stream(
                AskRequest(question="Bagaimana mengatur kebiasaan sehat saat puasa?", sessionId="stream-intel")
            )
            chunks: list[str] = []
            async for part in stream_resp.body_iterator:
                chunks.append(part.decode("utf-8") if isinstance(part, bytes) else str(part))
            return chunks

        body = "".join(asyncio.run(collect()))
        done_lines = [
            line[6:]
            for line in body.splitlines()
            if line.startswith("data:") and '"followUpPrompts"' in line
        ]
        self.assertTrue(done_lines)
        payload = json.loads(done_lines[-1])
        self.assertIn("followUpPrompts", payload)
        self.assertTrue(payload["followUpPrompts"])
        self.assertIn("knowledgeCitations", payload)
        self.assertIn("sources", payload)


if __name__ == "__main__":
    unittest.main()
