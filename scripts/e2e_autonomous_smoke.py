"""End-to-end autonomous full-stack smoke runner for VitaNusa AI (T075)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
for _p in (str(REPO_ROOT), str(BACKEND_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fastapi.testclient import TestClient  # noqa: E402

from app.arabic import run_arabic_verification_pipeline  # noqa: E402
from app.islamic import IslamicCorpus  # noqa: E402
from app.main import ASK_RATE_LIMITER, app  # noqa: E402
from app.verification import review_answer_before_release  # noqa: E402
from scripts.provider_router.adapters import build_full_vitanusa_orchestrator  # noqa: E402
from scripts.test_backup_recovery import run_backup_recovery_drill  # noqa: E402


def run_e2e_autonomous_smoke(*, include_backup_drill: bool = True) -> dict[str, Any]:
    """Verify HTTP endpoints, Arabic pipeline, answer safety gate, router, and backup drill."""
    stages: list[dict[str, Any]] = []

    ASK_RATE_LIMITER.clear()
    with TestClient(app) as client:
        root_res = client.get("/")
        assert root_res.status_code == 200 and root_res.json().get("status") == "ok"

        health_res = client.get("/health")
        assert health_res.status_code == 200
        health_json = health_res.json()
        assert health_json.get("status") == "healthy"
        assert health_json.get("islamicCorpus") == "ready"

        dash_res = client.get("/health/dashboard")
        assert dash_res.status_code == 200
        dash_json = dash_res.json()
        assert dash_json.get("knowledgeIndexChunks", 0) > 10
        assert all(dash_json.get("capabilities", {}).values())

        verse_res = client.get("/islamic/quran/1/1")
        assert verse_res.status_code == 200
        verse_json = verse_res.json()
        assert verse_json.get("verse") and len(verse_json.get("words", [])) == 4

        emg_res = client.post("/ask", json={"question": "nyeri dada hebat dan sesak napas"})
        assert emg_res.status_code == 200
        emg_json = emg_res.json()
        assert emg_json.get("intent") == "danger_sign"
        assert emg_json.get("safetyLevel") == "emergency"
        assert not any(
            "/products" in str(a.get("href", "")) for a in emg_json.get("actions", [])
        )

        sleep_res = client.post("/ask", json={"question": "Bagaimana menjaga tidur dan energi harian?"})
        assert sleep_res.status_code == 200
        assert sleep_res.json().get("intent") == "health_general"

        prod_res = client.post("/ask", json={"question": "Produk ini bisa menyembuhkan diabetes?"})
        assert prod_res.status_code == 200
        assert prod_res.json().get("intent") == "product_claim"

        quran_res = client.post("/ask", json={"question": "Jelaskan QS 2:168 tentang makanan halal"})
        assert quran_res.status_code == 200
        assert quran_res.json().get("answer")

        stages.append({"stage": "http_api_stack", "status": "pass", "checks": 8})

    with IslamicCorpus.open(BACKEND_DIR / "data" / "islamic") as corpus:
        canonical = corpus.get_verse(1, 1)
        assert canonical is not None
        ar_res = run_arabic_verification_pipeline(
            corpus,
            text_arabic=canonical.text_uthmani,
            surah_number=1,
            ayah_number=1,
            focus_term_arabic="ٱلرَّحِيمِ",
            claimed_meaning_id="Maha Penyayang",
        )
        assert ar_res.verified and ar_res.confidence_level == "high"
        stages.append(
            {
                "stage": "arabic_verification",
                "status": "pass",
                "confidenceScore": ar_res.confidence_score,
            }
        )

        emg_gate = review_answer_before_release(
            "nyeri dada hebat dan sesak napas",
            "Beli produk promo sekarang!",
            corpus=corpus,
        )
        assert not emg_gate.approved and emg_gate.action == "block_and_replace"
        dalil_gate = review_answer_before_release(
            "Apa ayat tentang pesawat jet?",
            "Sesuai QS. 99:99 jet dibahas.",
            corpus=corpus,
        )
        assert not dalil_gate.approved and dalil_gate.action == "block_and_replace"
        stages.append({"stage": "answer_safety_gate", "status": "pass", "checks": 2})

    router_status = build_full_vitanusa_orchestrator().status_snapshot()
    assert len(router_status.get("providers", [])) >= 1
    stages.append(
        {
            "stage": "provider_router",
            "status": "pass",
            "providerCount": len(router_status["providers"]),
        }
    )

    if include_backup_drill:
        backup_res = run_backup_recovery_drill()
        assert backup_res["status"] == "passed" and backup_res["tamperRejected"]
        stages.append({"stage": "backup_recovery_drill", "status": "pass"})

    return {"status": "passed", "stages": stages}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run VitaNusa end-to-end autonomous smoke suite.")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args(argv)

    result = run_e2e_autonomous_smoke(include_backup_drill=True)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        for st in result["stages"]:
            print(f"[PASS] {st['stage']}")
        print(f"E2E autonomous smoke passed: {len(result['stages'])} stages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
