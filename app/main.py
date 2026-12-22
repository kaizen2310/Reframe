"""FastAPI application, endpoints, input validation, CORS, and per-IP rate limiting."""

from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.config import Settings, load_settings
from app.llm.base import AllProvidersExhaustedError, LLMError
from app.llm.cache import SQLiteStore
from app.llm.providers import build_providers
from app.llm.router import LLMRouter
from app.pipeline import ImproveResponse, improve_query
from app.prompts import PROMPT_VERSION
from app.schemas import HealthResponse, ImproveRequest, QuotaResponse

logger = logging.getLogger("reframe")

MAX_QUERY_CHARS = 4000
STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_INDEX_PATH = STATIC_DIR / "index.html"
STATIC_CONFIG_PATH = STATIC_DIR / "config.js"


class PerIPRateLimiter:
    """Thread-safe sliding-window per-IP request rate limiter."""

    def __init__(
        self,
        max_per_minute: int,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.max_per_minute = max(1, max_per_minute)
        self._clock = clock or time.monotonic
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, client_ip: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        now = self._clock()
        cutoff = now - 60.0
        with self._lock:
            bucket = self._hits[client_ip]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_per_minute:
                retry_after = max(1, int(60.0 - (now - bucket[0])) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0


def create_app(
    settings: Settings | None = None,
    router: LLMRouter | None = None,
    rate_limiter: PerIPRateLimiter | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    cfg = settings or load_settings()

    state: dict[str, object] = {
        "store": router.store if router is not None else None,
        "router": router,
        "owns_store": router is None,
    }

    def get_router() -> LLMRouter:
        if state["router"] is None:
            store = SQLiteStore(cfg.sqlite_path)
            providers = build_providers(cfg)
            state["store"] = store
            state["router"] = LLMRouter(cfg, providers, store)
        return state["router"]  # type: ignore[return-value]

    limiter = rate_limiter or PerIPRateLimiter(cfg.rate_limit_per_min)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        get_router()
        try:
            yield
        finally:
            if state["owns_store"] and state["store"] is not None:
                state["store"].close()  # type: ignore[union-attr]

    app = FastAPI(title="Reframe", version="0.1.0", lifespan=lifespan)
    app.state.settings = cfg
    app.state.rate_limiter = limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.get("/", include_in_schema=False, response_model=None)
    def serve_index() -> FileResponse | JSONResponse:
        if not STATIC_INDEX_PATH.is_file():
            return JSONResponse(
                status_code=404,
                content={"detail": "Frontend index.html has not been created yet."},
            )
        return FileResponse(STATIC_INDEX_PATH)

    @app.get("/config.js", include_in_schema=False, response_model=None)
    def serve_config_js() -> FileResponse | JSONResponse:
        if not STATIC_CONFIG_PATH.is_file():
            return JSONResponse(status_code=404, content={"detail": "config.js not found."})
        return FileResponse(STATIC_CONFIG_PATH, media_type="application/javascript")

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        configured = [p.name for p in cfg.provider_chain() if p.is_configured]
        return HealthResponse(
            status="ok",
            prompt_version=PROMPT_VERSION,
            configured_providers=configured,
        )

    @app.get("/quota", response_model=QuotaResponse)
    def quota() -> QuotaResponse:
        return QuotaResponse(providers=get_router().get_quota_status())

    @app.post("/improve", response_model=None)
    def improve(payload: ImproveRequest, request: Request) -> ImproveResponse | JSONResponse:
        client_ip = request.client.host if request.client else "unknown"
        allowed, ip_retry_after = limiter.check(client_ip)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests from this client. Please wait a moment.",
                    "retry_after_seconds": ip_retry_after,
                },
                headers={"Retry-After": str(ip_retry_after)},
            )

        if not payload.query.strip():
            return JSONResponse(
                status_code=400,
                content={"detail": "Query must not be empty."},
            )

        if len(payload.query) > MAX_QUERY_CHARS:
            return JSONResponse(
                status_code=413,
                content={"detail": f"Query exceeds maximum length of {MAX_QUERY_CHARS} characters."},
            )

        if cfg.log_queries:
            logger.info("POST /improve mode=%s query=%r", payload.mode, payload.query[:200])
        else:
            logger.info("POST /improve mode=%s query_len=%d", payload.mode, len(payload.query))

        try:
            return improve_query(
                payload.query,
                get_router(),
                answers=payload.answers,
                mode=payload.mode,
                merge_stages=cfg.merge_stages,
            )
        except AllProvidersExhaustedError as exc:
            return JSONResponse(
                status_code=503,
                content={
                    "detail": str(exc),
                    "retry_after_seconds": exc.retry_after_seconds,
                },
                headers={"Retry-After": str(exc.retry_after_seconds)},
            )
        except LLMError as exc:
            logger.warning("LLM processing failed: %s", type(exc).__name__)
            return JSONResponse(
                status_code=502,
                content={
                    "detail": "The language model returned an invalid or incomplete response. Please try again.",
                },
            )

    return app


app = create_app()
