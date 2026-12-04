"""Tests for POST /ask/stream SSE streaming endpoint (T085)."""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app


def _parse_sse_events(body: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    for block in body.strip().split("\n\n"):
        if not block.strip():
            continue
        event_name = ""
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                event_name = line[len("event:") :].strip()
            elif line.startswith("data:"):
                data_lines.append(line[len("data:") :].strip())
        if event_name and data_lines:
            events.append((event_name, json.loads("\n".join(data_lines))))
    return events


class AskStreamTests(unittest.TestCase):
    """Verify SSE event ordering, payload completeness, and input validation."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_ask_stream_emits_status_delta_and_done_events(self) -> None:
        with patch.dict(os.environ, {"LOCAL_LLM_MODE": "disabled", "LOCAL_LLM_ASK_ENABLED": "false"}, clear=False):
            response = self.client.post(
                "/ask/stream",
                json={"question": "Bagaimana cara minum air putih yang sehat setiap hari?"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers.get("content-type", "").startswith("text/event-stream"))

        events = _parse_sse_events(response.text)
        names = [name for name, _ in events]
        self.assertGreaterEqual(len(events), 3)
        self.assertEqual(names[0], "status")
        self.assertIn("delta", names)
        self.assertEqual(names[-1], "done")

        deltas = "".join(payload["delta"] for name, payload in events if name == "delta")
        done_payload = events[-1][1]
        self.assertEqual(deltas, done_payload["answer"])
        self.assertIn("verificationSummary", done_payload)
        self.assertIn("sessionId", done_payload)

    def test_ask_stream_rejects_blank_question(self) -> None:
        response = self.client.post("/ask/stream", json={"question": "   "})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
