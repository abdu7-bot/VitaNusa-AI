from contextlib import asynccontextmanager
import asyncio
import json
import os
import re
import time
import uuid
from hmac import compare_digest
from threading import Lock

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from .audit_log import log_ask_event
from .client_identity import resolve_feedback_client
from .conversation_memory import (
    CONVERSATION_MEMORY,
    build_history_context,
    build_history_messages,
    resolve_contextual_followup,
)
from .feedback import FEEDBACK_RATE_LIMITER, FeedbackReceipt, FeedbackRequest, feedback_rate_limit_window_seconds, list_pending_feedback, record_feedback
from .health_navigator import check_navigator, list_topics
from .intent_router import detect_intent, normalize_text
from .islamic.corpus import CorpusError, CorpusIntegrityError, CorpusUnavailableError, IslamicCorpus
from .islamic.retriever import (
    _hadith_to_schema,
    _tafsir_to_schema,
    _verse_to_schema,
    get_islamic_corpus_dir,
    normalize_hadith_collection,
    retrieve_islamic_evidence,
)
from .islamic.topik import fetch_topic_detail, find_topic, list_topics
from .islamic.verifier import VerseAtomicityError
from .knowledge_base import build_knowledge_context, retrieve_grounded_knowledge
from .llm.config import LocalLlmConfig
from .llm.guard import AllowedDalilBundle, build_blocked_router_response, build_guard_context, evaluate_llm_guard
from .llm.models import LlmMessage, LlmRequest, LlmRouterResponse
from .llm.prompts import build_system_prompt
from .llm.router import LocalLlmRouter
from .observability import RUNTIME_METRICS, build_health_dashboard
from .policy_engine import POLICY_ENGINE, serialize_policy_decision
from .privacy import install_sensitive_access_log_filter
from .rate_limit import RateLimiter
from .responses import (
    DISCLAIMER,
    build_actions,
    build_answer,
    build_follow_up_prompts,
    build_islamic_evidence_answer,
    build_quranic_reflection,
)
from .safety_v3 import SafetyLevel, evaluate_safety
from .arabic import run_arabic_verification_pipeline
from .schemas import (
    ArabicVerifyLexiconItem,
    ArabicVerifyRequest,
    ArabicVerifyResponse,
    AskRequest,
    AskResponse,
    IslamicHadithEvidence,
    IslamicHadithSearchResponse,
    IslamicRootSearchResponse,
    IslamicSourceItem,
    IslamicSourcesResponse,
    IslamicSurahListResponse,
    IslamicSurahSummary,
    IslamicTextSearchResponse,
    IslamicTopicDetailResponse,
    IslamicTopicHadithItem,
    IslamicTopicItem,
    IslamicTopicListResponse,
    IslamicTopicVerseItem,
    IslamicVerseDetailResponse,
    IslamicWordMorphologyItem,
    LlmPreviewRequest,
    NavigatorRequest,
    NavigatorResponse,
    SearchPreviewRequest,
    VerificationSummaryResponse,
)
from .verification import review_answer_before_release
from .search.config import WebSearchConfig
from .search.curated_domains import filter_router_response_curated
from .search.guard import build_blocked_search_response, build_search_guard_context, evaluate_search_guard
from .search.models import SearchQuery, SearchRouterResponse
from .search.normalizer import clean_whitespace
from .search.router import SearchRouter
from .security_middleware import SecurityMiddleware
from .trusted_sources import evidence_for_navigator, list_trusted_sources, sources_for_navigator

DEFAULT_ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5500", "http://127.0.0.1:5500", "https://abdu7-bot.github.io"]
install_sensitive_access_log_filter()


def get_allowed_origins() -> list[str]:
    raw_origins = os.getenv("VITANUSA_ALLOWED_ORIGINS", "")
    if not raw_origins.strip():
        return DEFAULT_ALLOWED_ORIGINS
    return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


def _positive_env_int(name: str, default: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        return default
    return value if value > 0 else default


RATE_LIMIT_WINDOW_SECONDS = _positive_env_int("VITANUSA_API_RATE_LIMIT_WINDOW_SECONDS", 60)
ASK_RATE_LIMITER = RateLimiter(requests=_positive_env_int("VITANUSA_ASK_RATE_LIMIT_REQUESTS", 20), window_seconds=RATE_LIMIT_WINDOW_SECONDS)
NAVIGATOR_RATE_LIMITER = RateLimiter(requests=_positive_env_int("VITANUSA_NAVIGATOR_RATE_LIMIT_REQUESTS", 60), window_seconds=RATE_LIMIT_WINDOW_SECONDS)
LLM_PREVIEW_RATE_LIMITER = RateLimiter(requests=_positive_env_int("VITANUSA_LLM_PREVIEW_RATE_LIMIT_REQUESTS", 10), window_seconds=RATE_LIMIT_WINDOW_SECONDS)
SEARCH_PREVIEW_RATE_LIMITER = RateLimiter(requests=_positive_env_int("VITANUSA_SEARCH_PREVIEW_RATE_LIMIT_REQUESTS", 10), window_seconds=RATE_LIMIT_WINDOW_SECONDS)
ISLAMIC_RATE_LIMITER = RateLimiter(requests=_positive_env_int("VITANUSA_ISLAMIC_RATE_LIMIT_REQUESTS", 120), window_seconds=RATE_LIMIT_WINDOW_SECONDS)


def validate_islamic_corpus_on_startup(target_app: FastAPI) -> str:
    """Verify local Islamic corpus SHA-256, licenses, and content integrity at startup."""

    require_corpus = os.getenv("VITANUSA_REQUIRE_ISLAMIC_CORPUS", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    try:
        with _open_islamic_corpus() as corpus:
            audit_report = corpus.audit_content_and_licenses(
                strict_human_reviewer=require_corpus
            )
        target_app.state.islamic_corpus_status = "ready"
        target_app.state.islamic_corpus_audit = audit_report.to_health_dict()
        return "ready"
    except HTTPException as exc:
        target_app.state.islamic_corpus_status = "unavailable"
        target_app.state.islamic_corpus_audit = None
        if require_corpus:
            raise RuntimeError(
                f"VITANUSA_REQUIRE_ISLAMIC_CORPUS is enabled but corpus validation failed: {exc.detail}"
            ) from exc
        return "unavailable"
    except CorpusError as exc:
        target_app.state.islamic_corpus_status = "unavailable"
        target_app.state.islamic_corpus_audit = None
        if require_corpus:
            raise RuntimeError(
                f"VITANUSA_REQUIRE_ISLAMIC_CORPUS is enabled but corpus validation failed: {exc}"
            ) from exc
        return "unavailable"


@asynccontextmanager
async def _app_lifespan(fastapi_app: FastAPI):
    validate_islamic_corpus_on_startup(fastapi_app)
    yield


app = FastAPI(
    title="VitaNusa AI Brain",
    description="Backend otak dasar VitaNusa AI",
    version="0.2.0",
    lifespan=_app_lifespan,
)
app.add_middleware(SecurityMiddleware)
APP_ENV = os.getenv("APP_ENV", "development")
_LOCALHOST_CORS_REGEX = (
    r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$" if APP_ENV != "production" else None
)
app.add_middleware(CORSMiddleware, allow_origins=get_allowed_origins(), allow_origin_regex=_LOCALHOST_CORS_REGEX, allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def _record_runtime_metrics_middleware(request: Request, call_next):
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        RUNTIME_METRICS.record_request(request.url.path, status_code, elapsed_ms)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return a generic client error without exposing traceback or server internals."""
    return JSONResponse(status_code=500, content={"detail": "Terjadi kesalahan internal. Coba lagi nanti."})


def _client_key(request: Request, endpoint: str) -> str:
    peer = request.client.host if request.client else None
    forwarded_for = request.headers.get("X-Forwarded-For")
    client = resolve_feedback_client(peer, forwarded_for)
    return f"{endpoint}:{client}"


def _enforce_rate_limit(request: Request | None, limiter: RateLimiter) -> None:
    if request is None:
        return
    if limiter.allow(_client_key(request, request.url.path)):
        return
    raise HTTPException(status_code=429, detail="Terlalu banyak permintaan. Coba lagi nanti.", headers={"Retry-After": str(limiter.window_seconds)})


def _navigator_answer(question: str, navigator_result: dict, source_names: list[str]) -> str:
    status = navigator_result.get("status")
    action = navigator_result.get("action", "")
    matched = navigator_result.get("matchedFlags", [])
    scope = navigator_result.get("scope", "education-only")
    topic = navigator_result.get("topic") or "keluhan kesehatan"
    if status == "red_flag":
        if scope == "emergency-first":
            answer = f"Keluhan yang Anda sampaikan mengandung tanda bahaya yang perlu diprioritaskan. VitaNusa AI tidak dapat menentukan diagnosis. {action}"
        else:
            answer = f"Pada topik {topic}, ada tanda yang perlu diperiksa lebih lanjut: {', '.join(matched)}. VitaNusa AI tidak dapat menentukan diagnosis. {action}"
    elif status == "high_risk":
        answer = f"Untuk {topic}, kondisi atau konteks yang Anda sebutkan termasuk kelompok yang perlu kehati-hatian lebih tinggi. {action}"
    else:
        answer = f"Saya bisa membantu memberikan edukasi umum tentang {topic}, tetapi bukan diagnosis. Jika keluhan menetap, memburuk, atau terasa mengkhawatirkan, cari bantuan tenaga kesehatan."
    if source_names:
        answer += "\n\nRujukan: " + ", ".join(source_names)
    return answer


@app.get("/")
def home():
    return {"status": "ok", "message": "VitaNusa AI Brain aktif", "service": "vitanusa-ai-backend"}


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "islamicCorpus": getattr(app.state, "islamic_corpus_status", "unknown"),
        "islamicCorpusAudit": getattr(app.state, "islamic_corpus_audit", None),
    }


@app.get("/health/dashboard")
def health_dashboard():
    return build_health_dashboard(app.state, RUNTIME_METRICS)


@app.get("/navigator/topics")
def navigator_topics():
    return {"topics": list_topics(), "scope": "education-only"}


@app.get("/navigator/sources")
def navigator_sources():
    return {"sources": list_trusted_sources(), "scope": "education-only"}


@app.post("/navigator/check", response_model=NavigatorResponse)
def navigator_check(request: NavigatorRequest, http_request: Request = None) -> NavigatorResponse:
    _enforce_rate_limit(http_request, NAVIGATOR_RATE_LIMITER)
    result = check_navigator(request.topic, request.text)
    topic = result.get("topic")
    result["sources"] = sources_for_navigator(topic)
    result["evidence"] = evidence_for_navigator(topic)
    return NavigatorResponse(**result)


@app.post("/llm/preview", response_model=LlmRouterResponse)
async def llm_preview(request: LlmPreviewRequest, http_request: Request = None) -> LlmRouterResponse:
    _enforce_rate_limit(http_request, LLM_PREVIEW_RATE_LIMITER)
    config = LocalLlmConfig.from_env()
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    if app_env == "production" or not config.preview_enabled:
        raise HTTPException(status_code=404, detail="Endpoint tidak tersedia.")
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Pesan tidak boleh kosong.")
    intent_result = detect_intent(message)
    intent = intent_result["intent"]
    safety_level = intent_result["safetyLevel"]
    if safety_level == "emergency":
        RUNTIME_METRICS.record_emergency_trigger()
    decision = POLICY_ENGINE.evaluate_question(message, intent=intent, safety_level=safety_level)
    guard_context = build_guard_context(decision, intent=intent, safety_level=safety_level)
    llm_request = LlmRequest(system_prompt=build_system_prompt(guard_context), user_message=message, model=config.model, temperature=config.temperature, max_tokens=config.max_tokens, intent=intent, safety_level=safety_level)
    guard = evaluate_llm_guard(guard_context, llm_request)
    selected_strategy = request.strategy or config.strategy
    selected_provider = request.provider.strip().lower() if request.provider else None
    if not guard.allowed:
        return build_blocked_router_response(mode=config.mode, strategy=selected_strategy, provider=selected_provider or config.provider or "local-llm", reason=guard.reason or "llm_guard_blocked")
    return await LocalLlmRouter(config).route(llm_request, provider=selected_provider, strategy=selected_strategy, guard_context=guard_context)


@app.post("/search/preview", response_model=SearchRouterResponse)
async def search_preview(request: SearchPreviewRequest, http_request: Request = None) -> SearchRouterResponse:
    _enforce_rate_limit(http_request, SEARCH_PREVIEW_RATE_LIMITER)
    config = WebSearchConfig.from_env()
    if not config.preview_available:
        raise HTTPException(status_code=404, detail="Endpoint tidak tersedia.")
    query_text = clean_whitespace(request.query)
    if len(query_text) < 2:
        raise HTTPException(status_code=400, detail="Query harus berisi minimal dua karakter.")
    intent_result = detect_intent(query_text)
    intent = intent_result["intent"]
    safety_level = intent_result["safetyLevel"]
    if safety_level == "emergency":
        RUNTIME_METRICS.record_emergency_trigger()
    decision = POLICY_ENGINE.evaluate_question(query_text, intent=intent, safety_level=safety_level)
    guard_context = build_search_guard_context(decision, intent=intent, safety_level=safety_level, query=query_text)
    selected_strategy = request.strategy or config.strategy
    guard = evaluate_search_guard(guard_context, requested_category=request.category, providers=config.providers, strategy=selected_strategy)
    if not guard.allowed:
        return build_blocked_search_response(mode=config.mode, strategy=guard.strategy, query=query_text, reason=guard.reason)
    search_query = SearchQuery(query=query_text, language=config.language, country=config.country, category=guard.category, max_results=request.maxResults, safe_search=config.safe_search)
    router_response = await SearchRouter(config).route(search_query, provider=request.provider, providers=guard.providers, strategy=guard.strategy)
    if request.curatedOnly:
        return filter_router_response_curated(router_response)
    return router_response


def _run_post_answer_verification(
    question: str,
    draft_answer: str,
    *,
    knowledge_index=None,
) -> tuple[str, bool, VerificationSummaryResponse]:
    """Run P6 pre-release verification safely with optional local Islamic corpus."""
    corpus = None
    try:
        corpus = IslamicCorpus.open(get_islamic_corpus_dir())
    except (CorpusUnavailableError, CorpusIntegrityError, OSError):
        corpus = None
    try:
        review = review_answer_before_release(
            question,
            draft_answer,
            corpus=corpus,
            knowledge_index=knowledge_index,
        )
    finally:
        if corpus is not None:
            corpus.close()
    summary = VerificationSummaryResponse(
        approved=review.approved,
        action=review.action,
        policyCodes=list(review.policy_codes),
        warnings=list(review.warnings),
        blockingReasons=list(review.blocking_reasons),
        evidenceCount=int(review.verification_trace.get("evidence_count", 0)),
        hasPrimaryDalil=bool(review.verification_trace.get("has_primary_dalil", False)),
        uncertaintyLevel=str(review.verification_trace.get("uncertainty_level", "low")),
    )
    should_replace = review.action == "block_and_replace" and not review.approved
    return review.final_answer, should_replace, summary


_SAFETY_RANK = {
    SafetyLevel.EDUCATION: 0,
    SafetyLevel.AMBIGUOUS: 1,
    SafetyLevel.HIGH_RISK: 2,
    SafetyLevel.EMERGENCY: 3,
}


def _merge_ask_sources(base_sources: list[dict[str, str]], citations: list[dict[str, str]]) -> list[dict[str, str]]:
    merged: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for src in base_sources:
        key = (str(src.get("name", "")).strip(), str(src.get("url", "")).strip())
        if key[0] and key not in seen:
            seen.add(key)
            merged.append(dict(src))
    for item in citations:
        name = str(item.get("name", "")).strip()
        url = str(item.get("url", "")).strip()
        snippet = str(item.get("snippet", "")).strip()
        key = (name, url)
        if not name or key in seen:
            continue
        seen.add(key)
        entry: dict[str, str] = {"name": name, "url": url}
        if snippet:
            entry["snippet"] = snippet
        merged.append(entry)
    return merged


async def _generate_llm_answer(*, question: str, retrieval_query: str = "", intent: str, safety_level: str, decision, rule_based_answer: str, history_context: str = "", history_messages: list[dict[str, str]] | None = None, allowed_dalil_bundle: AllowedDalilBundle | None = None, enforce_dalil_verification: bool = True) -> tuple[str, str | None]:
    config = LocalLlmConfig.from_env()
    if not (config.ask_enabled and config.mode == "live" and config.provider == "ollama" and config.ollama.enabled and config.model and not config.configuration_errors):
        return rule_based_answer, None
    guard_context = build_guard_context(decision, intent=intent, safety_level=safety_level, allowed_dalil_bundle=allowed_dalil_bundle, enforce_dalil_verification=enforce_dalil_verification)
    knowledge_context = build_knowledge_context(intent, normalize_text(retrieval_query or question))
    system_prompt = build_system_prompt(guard_context, history_context=history_context)
    system_prompt += "\n\nJawaban dasar yang sudah disetujui aplikasi (jangan menghapus peringatan/anjuran dan jangan menambah klaim baru):\n" + rule_based_answer
    if knowledge_context:
        system_prompt += "\n\n" + knowledge_context
    structured_history = [LlmMessage(**item) for item in (history_messages or []) if isinstance(item, dict) and item.get("content")]
    llm_request = LlmRequest(system_prompt=system_prompt, user_message=question, history_messages=structured_history, model=config.model, temperature=config.temperature, max_tokens=config.max_tokens, intent=intent, safety_level=safety_level)
    guard = evaluate_llm_guard(guard_context, llm_request)
    if not guard.allowed:
        return rule_based_answer, None
    try:
        router_response = await LocalLlmRouter(config).route(llm_request, provider="ollama", strategy="priority", guard_context=guard_context)
    except Exception:
        return rule_based_answer, None
    response = router_response.response
    if response is not None and response.provider == "ollama" and router_response.selected_provider == "ollama" and response.status == "success" and response.content.strip():
        return response.content.strip(), router_response.selected_provider
    return rule_based_answer, None


async def _compute_ask_response(request: AskRequest) -> AskResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Pertanyaan tidak boleh kosong.")
    session_id = (request.sessionId or "").strip() or uuid.uuid4().hex
    history = CONVERSATION_MEMORY.get_history(session_id)
    safety_decision = evaluate_safety(question)
    intent_result = detect_intent(question, safety_decision=safety_decision)
    intent = intent_result["intent"]
    safety_level = intent_result["safetyLevel"]
    navigator_topic = intent_result.get("navigatorTopic")
    greeting_prefix = bool(intent_result.get("greetingPrefix", False))
    is_islamic_greeting = bool(intent_result.get("isIslamicGreeting", False))
    recommended_action = intent_result["recommendedAction"]

    followup = resolve_contextual_followup(
        question,
        history,
        current_intent=intent,
        current_safety_level=safety_level,
    )
    retrieval_query = str(followup["retrieval_query"])
    if followup["is_followup"]:
        combined_safety = evaluate_safety(retrieval_query)
        effective_safety = (
            combined_safety
            if _SAFETY_RANK[combined_safety.level] > _SAFETY_RANK[safety_decision.level]
            else safety_decision
        )
        followup_intent = detect_intent(retrieval_query, safety_decision=effective_safety)
        if followup_intent["intent"] != "general_chat":
            safety_decision = effective_safety
            intent = followup_intent["intent"]
            safety_level = followup_intent["safetyLevel"]
            navigator_topic = followup_intent.get("navigatorTopic") or navigator_topic
            recommended_action = followup_intent["recommendedAction"]
            greeting_prefix = greeting_prefix and intent not in ("greeting", "danger_sign")

    if safety_level == "emergency":
        RUNTIME_METRICS.record_emergency_trigger()
    decision = POLICY_ENGINE.evaluate_question(
        retrieval_query if followup["is_followup"] else question,
        intent=intent,
        safety_level=safety_level,
        metadata={"safety_decision": safety_decision},
    )
    include_reflection = request.includeQuranicReflection or intent == "quranic_reflection"
    navigator_result = None
    islamic_result = await asyncio.to_thread(
        retrieve_islamic_evidence,
        retrieval_query,
        intent=intent,
        safety_level=safety_level,
        decision=decision,
    )
    grounded = await asyncio.to_thread(
        retrieve_grounded_knowledge,
        intent,
        normalize_text(retrieval_query),
    )
    grounded_entries = grounded["entries"] if isinstance(grounded, dict) else ()
    grounded_citations = grounded["citations"] if isinstance(grounded, dict) else []

    if islamic_result.replace_answer and islamic_result.evidence is not None:
        rule_based_answer = build_islamic_evidence_answer(
            islamic_result.evidence,
            decision=decision,
        )
    elif intent == "health_navigator" and navigator_topic:
        navigator_result = check_navigator(
            navigator_topic,
            retrieval_query,
            safety_decision=safety_decision,
        )
        source_names = [item["name"] for item in sources_for_navigator(navigator_topic)]
        rule_based_answer = _navigator_answer(question, navigator_result, source_names)
    else:
        rule_based_answer = build_answer(
            intent,
            safety_level,
            decision,
            greeting_prefix=greeting_prefix,
            is_islamic_greeting=is_islamic_greeting,
            grounded_entries=grounded_entries,
            grounded_citations=grounded_citations,
        )
    answer, llm_provider = await _generate_llm_answer(
        question=question,
        retrieval_query=retrieval_query,
        intent=intent,
        safety_level=safety_level,
        decision=decision,
        rule_based_answer=rule_based_answer,
        history_context=build_history_context(history),
        history_messages=build_history_messages(history),
        allowed_dalil_bundle=islamic_result.allowed_bundle,
        enforce_dalil_verification=True,
    )
    verified_answer, should_replace, verification_summary = await asyncio.to_thread(
        _run_post_answer_verification,
        question,
        answer,
    )
    if llm_provider is not None and should_replace:
        answer = verified_answer
    CONVERSATION_MEMORY.record_turn(session_id, question=question, intent=intent, safety_level=safety_level, answer=answer)
    log_ask_event(intent=intent, safety_level=safety_level, response_blocked=decision.response_blocked, dominant_policy=decision.dominant_policy.policy_id if decision.dominant_policy else None, llm_used=llm_provider is not None, llm_provider=llm_provider, llm_mode=LocalLlmConfig.from_env().mode)
    sources = sources_for_navigator(navigator_topic) if intent == "health_navigator" else []
    knowledge_citations = (
        []
        if safety_level == "emergency" or decision.response_blocked
        else _merge_ask_sources([], grounded_citations)
    )
    follow_up_prompts = build_follow_up_prompts(
        intent,
        safety_level,
        decision,
        navigator_topic=navigator_topic,
        islamic_evidence=islamic_result.evidence,
        grounded_entries=grounded_entries,
    )
    return AskResponse(question=question, intent=intent, safetyLevel=safety_level, answer=answer, disclaimer=DISCLAIMER, recommendedAction=decision.recommended_action or recommended_action, actions=build_actions(intent, decision), sources=sources, quranicReflection=build_quranic_reflection() if include_reflection else None, policyDecision=serialize_policy_decision(decision), islamicEvidence=islamic_result.evidence, verificationSummary=verification_summary, knowledgeCitations=knowledge_citations, followUpPrompts=follow_up_prompts, sessionId=session_id)


ALLOWED_SSE_EVENTS = frozenset({"status", "delta", "done", "error"})
MAX_SSE_DELTA_LEN = 512
_SSE_RESERVED_LINE_RE = re.compile(
    r"(?:^|[\r\n])\s*(?:data:|event:|id:|retry:)", re.IGNORECASE
)
_SSE_FORBIDDEN_CONTROL_RE = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]"
)


class SseSessionSequenceLedger:
    """Thread-safe bounded store tracking valid per-session SSE event IDs."""

    def __init__(self, *, ttl_seconds: int = 1800, max_sessions: int = 1000) -> None:
        self._ttl_seconds = ttl_seconds
        self._max_sessions = max_sessions
        self._state: dict[str, tuple[int, float]] = {}
        self._lock = Lock()

    def _evict_locked(self, now: float) -> None:
        expired = [
            sid for sid, (_, updated) in self._state.items() if now - updated > self._ttl_seconds
        ]
        for sid in expired:
            del self._state[sid]
        while len(self._state) >= self._max_sessions:
            oldest_sid = min(self._state, key=lambda key: self._state[key][1])
            del self._state[oldest_sid]

    def validate_last_event_id(self, session_id: str | None, raw_header: str | None) -> None:
        if raw_header is None or not raw_header.strip():
            return
        cleaned = raw_header.strip()
        if not cleaned.isdigit():
            raise HTTPException(status_code=400, detail="Header Last-Event-ID tidak valid.")
        parsed = int(cleaned)
        if parsed < 1 or parsed > 1_000_000:
            raise HTTPException(status_code=400, detail="Header Last-Event-ID tidak valid.")
        sid = (session_id or "").strip()
        with self._lock:
            self._evict_locked(time.time())
            entry = self._state.get(sid) if sid else None
            if entry is None:
                raise HTTPException(
                    status_code=409,
                    detail="Header Last-Event-ID ditolak karena indikasi replay atau urutan tidak valid.",
                )
            recorded_seq, _ = entry
            if parsed <= recorded_seq or parsed > recorded_seq + 1:
                raise HTTPException(
                    status_code=409,
                    detail="Header Last-Event-ID ditolak karena indikasi replay atau urutan tidak valid.",
                )

    def record_last_seq(self, session_id: str | None, seq: int) -> None:
        sid = (session_id or "").strip()
        if not sid or seq < 1:
            return
        now = time.time()
        with self._lock:
            self._evict_locked(now)
            self._state[sid] = (seq, now)


SSE_SEQUENCE_LEDGER = SseSessionSequenceLedger()


def sanitize_sse_delta(text: str, *, max_len: int = MAX_SSE_DELTA_LEN) -> str | None:
    """Validate an outgoing SSE text chunk against length, control chars, and spoofed lines."""
    if not isinstance(text, str) or not text or len(text) > max_len:
        return None
    if "\r" in text or _SSE_FORBIDDEN_CONTROL_RE.search(text):
        return None
    if _SSE_RESERVED_LINE_RE.search(text):
        return None
    return text


def _format_sse_event(
    event_name: str,
    data_json: str,
    *,
    event_id: int | None = None,
) -> str:
    if event_name not in ALLOWED_SSE_EVENTS:
        raise ValueError(f"unsupported SSE event name: {event_name!r}")
    if not isinstance(data_json, str) or "\n" in data_json or "\r" in data_json or "\x00" in data_json:
        raise ValueError("SSE event payload must be a single-line JSON string")
    if event_id is not None:
        if isinstance(event_id, bool) or not isinstance(event_id, int) or event_id < 1:
            raise ValueError(f"invalid SSE event_id: {event_id!r}")
        return f"id: {event_id}\nevent: {event_name}\ndata: {data_json}\n\n"
    return f"event: {event_name}\ndata: {data_json}\n\n"


def _iter_answer_deltas(text: str, chunk_size: int = 48):
    if not text:
        return
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    effective_limit = min(max(1, chunk_size), MAX_SSE_DELTA_LEN)
    words = normalized.split(" ")
    current: list[str] = []
    current_len = 0
    for idx, word in enumerate(words):
        piece = word if idx == 0 else f" {word}"
        if len(piece) > MAX_SSE_DELTA_LEN:
            if current:
                yield "".join(current)
                current = []
                current_len = 0
            for offset in range(0, len(piece), MAX_SSE_DELTA_LEN):
                yield piece[offset : offset + MAX_SSE_DELTA_LEN]
            continue
        if current and current_len + len(piece) > effective_limit:
            yield "".join(current)
            current = [piece]
            current_len = len(piece)
        else:
            current.append(piece)
            current_len += len(piece)
    if current:
        yield "".join(current)


@app.post("/ask", response_model=AskResponse)
async def ask_ai(request: AskRequest, http_request: Request = None) -> AskResponse:
    _enforce_rate_limit(http_request, ASK_RATE_LIMITER)
    return await _compute_ask_response(request)


SSE_HEARTBEAT_INTERVAL_SECONDS = 5.0


@app.post("/ask/stream")
async def ask_ai_stream(request: AskRequest, http_request: Request = None):
    _enforce_rate_limit(http_request, ASK_RATE_LIMITER)
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Pertanyaan tidak boleh kosong.")
    last_event_id = http_request.headers.get("Last-Event-ID") if http_request is not None else None
    SSE_SEQUENCE_LEDGER.validate_last_event_id(request.sessionId, last_event_id)

    stream_id = uuid.uuid4().hex[:16]

    async def event_stream():
        task = asyncio.create_task(_compute_ask_response(request))
        try:
            yield _format_sse_event(
                "status",
                json.dumps(
                    {
                        "streamId": stream_id,
                        "phase": "analyzing",
                        "message": "Memeriksa keamanan medis, dalil terverifikasi, dan rujukan...",
                    },
                    ensure_ascii=False,
                ),
            )
            while not task.done():
                if http_request is not None and await http_request.is_disconnected():
                    task.cancel()
                    return
                await asyncio.wait({task}, timeout=SSE_HEARTBEAT_INTERVAL_SECONDS)
                if not task.done():
                    yield ": keepalive\n\n"
            response_model = await task
            seq = 0
            for raw_delta in _iter_answer_deltas(response_model.answer):
                clean_delta = sanitize_sse_delta(raw_delta)
                if clean_delta is None:
                    yield _format_sse_event(
                        "error",
                        json.dumps(
                            {"streamId": stream_id, "code": "invalid_delta"},
                            ensure_ascii=False,
                        ),
                    )
                    return
                seq += 1
                yield _format_sse_event(
                    "delta",
                    json.dumps(
                        {"streamId": stream_id, "seq": seq, "delta": clean_delta},
                        ensure_ascii=False,
                    ),
                    event_id=seq,
                )
            SSE_SEQUENCE_LEDGER.record_last_seq(response_model.sessionId, seq)
            yield _format_sse_event(
                "done",
                response_model.model_dump_json(),
                event_id=seq + 1,
            )
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/feedback", response_model=FeedbackReceipt)
def submit_feedback(feedback: FeedbackRequest, request: Request) -> FeedbackReceipt:
    client_key = resolve_feedback_client(request.client.host if request.client else None, request.headers.get("X-Forwarded-For"))
    if not FEEDBACK_RATE_LIMITER.allow(client_key):
        raise HTTPException(status_code=429, detail="Terlalu banyak feedback. Coba lagi nanti.", headers={"Retry-After": str(feedback_rate_limit_window_seconds())})
    return record_feedback(feedback)


@app.get("/admin/feedback")
def admin_feedback(request: Request) -> list[dict]:
    expected_token = os.getenv("VITANUSA_ADMIN_TOKEN", "").strip()
    if not expected_token:
        raise HTTPException(status_code=404, detail="Endpoint tidak tersedia.")
    if "token" in request.query_params:
        raise HTTPException(status_code=400, detail="Token query tidak diizinkan.")
    authorization = request.headers.get("Authorization", "")
    scheme, separator, credential = authorization.partition(" ")
    if not separator or scheme.lower() != "bearer" or not credential or " " in credential or not compare_digest(credential, expected_token):
        raise HTTPException(status_code=401, detail="Bearer token admin tidak valid.", headers={"WWW-Authenticate": "Bearer"})
    return list_pending_feedback()


def _open_islamic_corpus() -> IslamicCorpus:
    try:
        return IslamicCorpus.open(get_islamic_corpus_dir())
    except (CorpusUnavailableError, CorpusIntegrityError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Korpus Al-Qur'an dan Hadits terverifikasi belum tersedia atau gagal verifikasi integritas.",
        ) from exc


def _morphology_to_item(word) -> IslamicWordMorphologyItem:
    return IslamicWordMorphologyItem(
        surahNumber=word.surah_number,
        ayahNumber=word.ayah_number,
        wordPosition=word.word_position,
        surfaceArabic=word.surface_arabic,
        lemma=word.lemma,
        rootArabic=word.root_arabic,
        posTag=word.pos_tag,
        syntaxRole=word.syntax_role,
        segments=list(word.segments),
        sourceId=word.source_id,
    )


@app.get("/islamic/sources", response_model=IslamicSourcesResponse)
def islamic_sources(request: Request = None) -> IslamicSourcesResponse:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    with _open_islamic_corpus() as corpus:
        try:
            rows = corpus.get_sources_manifest()
        except CorpusError as exc:
            raise HTTPException(
                status_code=503,
                detail="Korpus lokal tidak tersedia atau gagal verifikasi integritas.",
            ) from exc
    return IslamicSourcesResponse(
        sources=[
            IslamicSourceItem(
                sourceId=str(row["source_id"]),
                category=str(row["category"]),
                title=str(row["title"]),
                authorOrOrg=str(row["author_or_org"]),
                editionVersion=str(row["edition_version"]),
                license=str(row["license"]),
                licenseNotes=str(row["license_notes"]),
                sourceUrl=str(row["source_url"]),
                sha256=str(row["sha256"]),
                verifiedBy=str(row["verified_by"]),
                verifiedAt=str(row["verified_at"]),
            )
            for row in rows
        ]
    )


@app.get("/islamic/surahs", response_model=IslamicSurahListResponse)
def islamic_surahs(request: Request = None) -> IslamicSurahListResponse:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    with _open_islamic_corpus() as corpus:
        try:
            rows = corpus.list_surahs()
        except CorpusError as exc:
            raise HTTPException(
                status_code=503,
                detail="Korpus lokal tidak tersedia atau gagal verifikasi integritas.",
            ) from exc
    return IslamicSurahListResponse(
        surahs=[
            IslamicSurahSummary(
                surahNumber=int(row["surah_number"]),
                nameArabic=str(row["name_arabic"]),
                nameLatin=str(row["name_latin"]),
                nameId=str(row["name_id"]),
                revelationPlace=str(row["revelation_place"]),
                ayahCount=int(row["ayah_count"]),
            )
            for row in rows
        ]
    )


@app.get("/islamic/quran/search", response_model=IslamicTextSearchResponse)
def islamic_quran_search(
    q: str = Query(min_length=2, max_length=200),
    limit: int = Query(default=10, ge=1, le=50),
    request: Request = None,
) -> IslamicTextSearchResponse:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    query_text = q.strip()
    if len(query_text) < 2:
        raise HTTPException(status_code=400, detail="Query pencarian minimal dua karakter.")
    with _open_islamic_corpus() as corpus:
        try:
            verses = corpus.search_translations(query_text, lang="id", limit=limit)
        except CorpusError as exc:
            raise HTTPException(
                status_code=503,
                detail="Korpus lokal tidak tersedia atau gagal verifikasi integritas.",
            ) from exc
    return IslamicTextSearchResponse(
        query=query_text,
        count=len(verses),
        verses=[_verse_to_schema(v) for v in verses],
    )


@app.get("/islamic/quran/root/{root_arabic}", response_model=IslamicRootSearchResponse)
def islamic_quran_by_root(
    root_arabic: str,
    limit: int = Query(default=30, ge=1, le=100),
    request: Request = None,
) -> IslamicRootSearchResponse:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    with _open_islamic_corpus() as corpus:
        try:
            words = corpus.find_by_root(root_arabic, limit=limit)
        except CorpusIntegrityError as exc:
            raise HTTPException(status_code=400, detail="Format akar kata tidak valid.") from exc
    return IslamicRootSearchResponse(
        rootArabic=root_arabic.strip(),
        count=len(words),
        occurrences=[_morphology_to_item(w) for w in words],
    )


@app.get("/islamic/quran/{surah_number}/{ayah_number}", response_model=IslamicVerseDetailResponse)
def islamic_quran_verse(
    surah_number: int,
    ayah_number: int,
    request: Request = None,
) -> IslamicVerseDetailResponse:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    with _open_islamic_corpus() as corpus:
        try:
            verse = corpus.get_verse(surah_number, ayah_number, lang="id")
            if verse is None:
                raise HTTPException(status_code=404, detail="Ayat tidak ditemukan pada korpus terverifikasi.")
            words = corpus.get_verse_morphology(surah_number, ayah_number)
            tafsir = corpus.get_tafsir(surah_number, ayah_number)
        except VerseAtomicityError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except CorpusIntegrityError as exc:
            raise HTTPException(status_code=503, detail="Verifikasi integritas ayat gagal.") from exc
    return IslamicVerseDetailResponse(
        verse=_verse_to_schema(verse),
        words=[_morphology_to_item(w) for w in words],
        tafsir=[_tafsir_to_schema(t) for t in tafsir],
    )


@app.get("/islamic/hadith/search", response_model=IslamicHadithSearchResponse)
def islamic_hadith_search(
    q: str = Query(min_length=2, max_length=200),
    collection: str | None = Query(default=None, max_length=30),
    limit: int = Query(default=10, ge=1, le=50),
    request: Request = None,
) -> IslamicHadithSearchResponse:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    query_text = q.strip()
    if len(query_text) < 2:
        raise HTTPException(status_code=400, detail="Query pencarian minimal dua karakter.")
    normalized_collection = normalize_hadith_collection(collection) if collection else None
    with _open_islamic_corpus() as corpus:
        try:
            hadiths = corpus.search_hadiths(query_text, collection=normalized_collection, limit=limit)
        except CorpusError as exc:
            raise HTTPException(
                status_code=503,
                detail="Korpus lokal tidak tersedia atau gagal verifikasi integritas.",
            ) from exc
    return IslamicHadithSearchResponse(
        query=query_text,
        count=len(hadiths),
        hadiths=[_hadith_to_schema(h) for h in hadiths],
    )


@app.post("/arabic/verify", response_model=ArabicVerifyResponse)
def verify_arabic_text_endpoint(
    request: ArabicVerifyRequest,
    http_request: Request = None,
) -> ArabicVerifyResponse:
    _enforce_rate_limit(http_request, ISLAMIC_RATE_LIMITER)
    cleaned_arabic = request.textArabic.strip()
    if not cleaned_arabic:
        raise HTTPException(status_code=400, detail="Teks Arab tidak boleh kosong.")
    if (request.surahNumber is None) != (request.ayahNumber is None):
        raise HTTPException(
            status_code=400,
            detail="surahNumber dan ayahNumber harus diisi bersamaan bila merujuk ayat.",
        )
    with _open_islamic_corpus() as corpus:
        try:
            result = run_arabic_verification_pipeline(
                corpus,
                text_arabic=cleaned_arabic,
                surah_number=request.surahNumber,
                ayah_number=request.ayahNumber,
                focus_term_arabic=request.focusTermArabic.strip() if request.focusTermArabic else None,
                claimed_meaning_id=request.claimedMeaningId.strip() if request.claimedMeaningId else None,
            )
        except CorpusError as exc:
            raise HTTPException(
                status_code=503,
                detail="Korpus lokal tidak tersedia atau gagal verifikasi integritas.",
            ) from exc
    seen_roots: list[str] = []
    for item in result.lemma_roots:
        if item.root_arabic and item.root_arabic not in seen_roots:
            seen_roots.append(item.root_arabic)
    return ArabicVerifyResponse(
        inputText=result.input_text,
        verseKey=result.verse_key,
        verified=result.verified,
        confidenceScore=result.confidence_score,
        confidenceLevel=result.confidence_level,
        exactMatchLevel=result.exact_verification.match_level if result.exact_verification else None,
        tokenCount=len(result.tokens),
        roots=seen_roots,
        lexiconHits=[
            ArabicVerifyLexiconItem(
                rootArabic=entry.root_arabic,
                lemmas=list(entry.lemmas),
                primaryMeaningsId=list(entry.primary_meanings_id),
                domainNotes=entry.domain_notes,
                sampleQuranRefs=list(entry.sample_quran_refs),
                corpusOccurrenceCount=entry.corpus_occurrence_count,
                sourceId=entry.source_id,
            )
            for entry in result.lexicon_hits
        ],
        provenanceSources=list(result.provenance_sources),
        warnings=list(result.warnings),
    )


@app.get("/islamic/hadith/number/{hadith_number}", response_model=IslamicHadithSearchResponse)
def islamic_hadith_by_number(
    hadith_number: str,
    collection: str | None = Query(default=None, max_length=30),
    limit: int = Query(default=12, ge=1, le=50),
    request: Request = None,
) -> IslamicHadithSearchResponse:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    cleaned_number = hadith_number.strip()
    if not cleaned_number or len(cleaned_number) > 30:
        raise HTTPException(status_code=400, detail="Nomor hadits tidak valid.")
    normalized_collection = normalize_hadith_collection(collection) if collection else None
    with _open_islamic_corpus() as corpus:
        try:
            hadiths = corpus.get_hadiths_by_number(
                cleaned_number,
                collection=normalized_collection,
                limit=limit,
            )
        except CorpusError as exc:
            raise HTTPException(
                status_code=503,
                detail="Korpus lokal tidak tersedia atau gagal verifikasi integritas.",
            ) from exc
    if not hadiths:
        raise HTTPException(
            status_code=404,
            detail="Hadits terverifikasi (shahih/hasan) dengan nomor tersebut tidak ditemukan.",
        )
    return IslamicHadithSearchResponse(
        query=cleaned_number,
        count=len(hadiths),
        hadiths=[_hadith_to_schema(h) for h in hadiths],
    )


@app.get("/islamic/hadith/{collection}/{hadith_number}", response_model=IslamicHadithEvidence)
def islamic_hadith_detail(
    collection: str,
    hadith_number: str,
    request: Request = None,
) -> IslamicHadithEvidence:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    normalized_collection = normalize_hadith_collection(collection) or collection
    with _open_islamic_corpus() as corpus:
        try:
            hadith = corpus.get_hadith(normalized_collection, hadith_number)
        except CorpusError as exc:
            raise HTTPException(
                status_code=503,
                detail="Korpus lokal tidak tersedia atau gagal verifikasi integritas.",
            ) from exc
    if hadith is None:
        raise HTTPException(
            status_code=404,
            detail="Hadits terverifikasi (shahih/hasan) tidak ditemukan pada korpus.",
        )
    return _hadith_to_schema(hadith)


@app.get("/islamic/topik", response_model=IslamicTopicListResponse)
def islamic_topik_list(request: Request = None) -> IslamicTopicListResponse:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    topics = list_topics()
    return IslamicTopicListResponse(
        topics=[
            IslamicTopicItem(
                slug=t.slug,
                title=t.title,
                emoji=t.emoji,
                summary=t.summary,
                verseRefs=list(t.verse_refs),
                hadithQuery=t.hadith_query,
            )
            for t in topics
        ]
    )


@app.get("/islamic/topik/{slug}", response_model=IslamicTopicDetailResponse)
def islamic_topik_detail(
    slug: str,
    request: Request = None,
) -> IslamicTopicDetailResponse:
    _enforce_rate_limit(request, ISLAMIC_RATE_LIMITER)
    topic = find_topic(slug)
    if topic is None:
        raise HTTPException(status_code=404, detail="Topik ilmu tidak ditemukan.")
    with _open_islamic_corpus() as corpus:
        content = fetch_topic_detail(topic, corpus)
    verses = [
        IslamicTopicVerseItem(
            surahNumber=int(v["surahNumber"]),
            ayahNumber=int(v["ayahNumber"]),
            surahNameLatin=str(v["surahNameLatin"]),
            textUthmani=str(v["textUthmani"]),
            translationId=str(v["translationId"]) if v.get("translationId") else None,
        )
        for v in content["verses"]
    ]
    hadiths = [
        IslamicTopicHadithItem(
            collection=str(h["collection"]),
            hadithNumber=str(h["hadithNumber"]),
            matanArabic=str(h["matanArabic"]),
            translationId=str(h["translationId"]),
            grade=str(h["grade"]),
            graderSource=str(h["graderSource"]),
        )
        for h in content["hadiths"]
    ]
    return IslamicTopicDetailResponse(
        slug=topic.slug,
        title=topic.title,
        summary=topic.summary,
        verses=verses,
        hadiths=hadiths,
    )
