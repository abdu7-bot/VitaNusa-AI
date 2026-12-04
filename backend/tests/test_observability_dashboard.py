"""Tests for runtime observability metrics and /health/dashboard endpoint (T073)."""

from pathlib import Path
import sys
import unittest

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402


class ObservabilityDashboardTests(unittest.TestCase):
    def test_health_and_dashboard_endpoints_with_live_metrics(self) -> None:
        with TestClient(app) as client:
            health_res = client.get("/health")
            self.assertEqual(health_res.status_code, 200)
            health_data = health_res.json()
            self.assertEqual(health_data["status"], "healthy")
            self.assertIn("islamicCorpus", health_data)

            dash_before = client.get("/health/dashboard")
            self.assertEqual(dash_before.status_code, 200)
            before_json = dash_before.json()
            self.assertEqual(before_json["status"], "healthy")
            self.assertEqual(before_json["service"], "vitanusa-ai-backend")
            self.assertGreater(before_json["knowledgeIndexChunks"], 10)
            self.assertTrue(before_json["capabilities"]["knowledgeEngine"])
            self.assertTrue(before_json["capabilities"]["arabicVerification"])
            self.assertTrue(before_json["capabilities"]["answerVerification"])
            self.assertTrue(before_json["capabilities"]["sseStreaming"])
            self.assertTrue(before_json["capabilities"]["curatedWebSearch"])
            self.assertIn("runtime", before_json)
            self.assertIn("localLlmModel", before_json["runtime"])
            self.assertIn("localEmbeddingsConfigured", before_json["runtime"])
            self.assertNotIn("localEmbeddingsConfigured", before_json["capabilities"])
            if before_json.get("islamicCorpus") == "ready":
                self.assertTrue(all(before_json["capabilities"].values()))

            total_before = before_json["metrics"]["totalRequests"]
            ask_before = before_json["metrics"]["askRequests"]
            emg_before = before_json["metrics"]["emergencyTriggers"]

            ask_res = client.post(
                "/ask",
                json={"question": "nyeri dada hebat dan sesak napas"},
            )
            self.assertEqual(ask_res.status_code, 200)

            stream_res = client.post(
                "/ask/stream",
                json={"question": "apa manfaat tidur teratur"},
            )
            self.assertEqual(stream_res.status_code, 200)

            dash_after = client.get("/health/dashboard")
            self.assertEqual(dash_after.status_code, 200)
            after_json = dash_after.json()
            self.assertGreaterEqual(after_json["metrics"]["totalRequests"], total_before + 3)
            self.assertGreaterEqual(after_json["metrics"]["askRequests"], ask_before + 2)
            self.assertGreaterEqual(after_json["metrics"]["emergencyTriggers"], emg_before + 1)
            self.assertGreaterEqual(after_json["metrics"]["avgLatencyMs"], 0.0)


if __name__ == "__main__":
    unittest.main()
