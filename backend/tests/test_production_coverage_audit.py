"""Regression check verifying presence of all required production test domains (T070)."""

from pathlib import Path
import unittest

BACKEND_TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_TESTS_DIR.parent.parent
GOVERNANCE_TESTS_DIR = REPO_ROOT / "tests" / "governance"
FRONTEND_TESTS_DIR = REPO_ROOT / "tests"

REQUIRED_BACKEND_TEST_MODULES = (
    "test_backend_security.py",
    "test_security_hardening.py",
    "test_security_middleware.py",
    "test_search_ssrf.py",
    "test_emergency_gate_v3.py",
    "test_policy_engine.py",
    "test_knowledge_schema.py",
    "test_knowledge_provenance.py",
    "test_knowledge_dedup.py",
    "test_knowledge_chunker.py",
    "test_knowledge_retrieval.py",
    "test_islamic_corpus.py",
    "test_islamic_verifier.py",
    "test_quran_validator.py",
    "test_islamic_text_separation.py",
    "test_hadith_metadata_audit.py",
    "test_tafsir_metadata.py",
    "test_scholarly_taxonomy.py",
    "test_islamic_conflict_detector.py",
    "test_arabic_normalizer.py",
    "test_arabic_exact_verifier.py",
    "test_arabic_tokenizer.py",
    "test_arabic_lemma_root.py",
    "test_arabic_morphology.py",
    "test_arabic_syntax.py",
    "test_arabic_dictionary.py",
    "test_arabic_semantics.py",
    "test_arabic_pipeline.py",
    "test_verification_intent.py",
    "test_verification_retrieval.py",
    "test_verification_claim_mapper.py",
    "test_verification_citation_generator.py",
    "test_verification_epistemic_labels.py",
    "test_verification_uncertainty.py",
    "test_verification_safety_gate.py",
)

REQUIRED_SMOKE_SCRIPTS = (
    "ci_smoke_test.py",
    "policy_http_smoke_test.py",
)

REQUIRED_GOVERNANCE_TEST_MODULES = (
    "test_provider_registry.py",
    "test_provider_adapters.py",
    "test_build_islamic_corpus.py",
    "test_task_audit_and_enforcement.py",
)


class ProductionCoverageAuditTests(unittest.TestCase):
    def test_required_backend_smoke_and_governance_suites_exist(self) -> None:
        for rel in REQUIRED_BACKEND_TEST_MODULES:
            self.assertTrue(
                (BACKEND_TESTS_DIR / rel).is_file(),
                f"Missing required backend test module: {rel}",
            )
        for rel in REQUIRED_SMOKE_SCRIPTS:
            self.assertTrue(
                (BACKEND_TESTS_DIR / rel).is_file(),
                f"Missing required smoke script: {rel}",
            )
        for rel in REQUIRED_GOVERNANCE_TEST_MODULES:
            self.assertTrue(
                (GOVERNANCE_TESTS_DIR / rel).is_file(),
                f"Missing required governance test module: {rel}",
            )

        backend_count = len(list(BACKEND_TESTS_DIR.glob("test_*.py")))
        governance_count = len(list(GOVERNANCE_TESTS_DIR.glob("test_*.py")))
        mjs_count = len(list(FRONTEND_TESTS_DIR.glob("*.mjs")))
        self.assertGreaterEqual(backend_count, 54)
        self.assertGreaterEqual(governance_count, 19)
        self.assertGreaterEqual(mjs_count, 15)


if __name__ == "__main__":
    unittest.main()
