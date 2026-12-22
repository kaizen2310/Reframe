"""Tests for LLM cache, budget tracking, throttle, retry, fallback, JSON repair, and truncation."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import SecretStr

from app.config import ProviderSettings, Settings, load_settings
from app.llm.base import (
    AllProvidersExhaustedError,
    InvalidJSONResponseError,
    LLMProvider,
    ProviderServerError,
    RateLimitError,
    TruncatedResponseError,
    UsageStats,
)
from app.llm.cache import SQLiteStore
from app.llm.providers import (
    OpenAICompatibleProvider,
    _parse_retry_after_from_message,
    build_providers,
)
from app.llm.router import LLMRouter, current_day_key, strip_json_wrappers
from app.prompts import ANALYZE_PROMPT, PROMPT_VERSION
from app.schemas import AnalysisResult, BuildResult


class FakeClock:
    """Deterministic monotonic clock and sleeper for unit tests."""

    def __init__(self) -> None:
        self.now = 100.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class FakeProvider(LLMProvider):
    """Scriptable fake LLMProvider returning outcomes in sequence."""

    def __init__(self, name: str, model: str, outcomes: list[object]) -> None:
        self.name = name
        self.model = model
        self._outcomes = list(outcomes)
        self.calls: list[tuple[str, str, bool]] = []
        self.last_usage: UsageStats | None = None

    def complete(self, system: str, user: str, json_mode: bool = False) -> str:
        self.calls.append((system, user, json_mode))
        if not self._outcomes:
            raise AssertionError(f"FakeProvider {self.name} ran out of scripted outcomes")
        nxt = self._outcomes.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        self.last_usage = UsageStats(prompt_tokens=10, completion_tokens=20, total_tokens=30)
        return str(nxt)


def _make_settings(
    tmp_path: Path,
    *,
    gemini_budget: int = 100,
    groq_budget: int = 100,
    gemini_interval: float = 0.0,
    groq_interval: float = 0.0,
    max_retries: int = 5,
) -> Settings:
    return Settings(
        primary_provider="gemini",
        fallback_providers=["groq"],
        sqlite_path=tmp_path / "test.db",
        llm_max_retries=max_retries,
        providers={
            "gemini": ProviderSettings(
                name="gemini",
                api_key=SecretStr("fake-gemini-key"),
                model="fake-gemini-model",
                base_url="https://example.invalid/gemini",
                min_interval_s=gemini_interval,
                daily_budget=gemini_budget,
                reset_tz="America/Los_Angeles",
            ),
            "groq": ProviderSettings(
                name="groq",
                api_key=SecretStr("fake-groq-key"),
                model="fake-groq-model",
                base_url="https://example.invalid/groq",
                min_interval_s=groq_interval,
                daily_budget=groq_budget,
                reset_tz="UTC",
            ),
        },
    )


def test_strip_json_wrappers_handles_fences_and_quotes() -> None:
    fenced = '```json\n{"improved_prompt": "hello", "assumptions": []}\n```'
    assert json.loads(strip_json_wrappers(fenced))["improved_prompt"] == "hello"

    quoted = '\'{"improved_prompt": "hi", "assumptions": ["a"]}\''
    assert json.loads(strip_json_wrappers(quoted))["assumptions"] == ["a"]


def test_complete_json_strips_fences_and_performs_one_repair_retry(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "cache.db")
    clock = FakeClock()
    fake = FakeProvider(
        "gemini",
        "fake-gemini",
        [
            "not json at all",
            '```json\n{"improved_prompt": "Role: Coach", "assumptions": ["assumed X"]}\n```',
        ],
    )
    router = LLMRouter(
        _make_settings(tmp_path),
        {"gemini": fake},
        store,
        clock=clock.monotonic,
        sleeper=clock.sleep,
        jitter_fn=lambda _: 0.0,
    )

    built, meta = router.complete_json("build:default", "sys", "user input", BuildResult, "v2")
    assert built.improved_prompt == "Role: Coach"
    assert built.assumptions == ["assumed X"]
    assert meta.cached is False
    assert len(fake.calls) == 2

    # Second call with same input hits cache with zero provider calls.
    cached_built, cached_meta = router.complete_json(
        "build:default", "sys", "user input", BuildResult, "v2"
    )
    assert cached_built == built
    assert cached_meta.cached is True
    assert len(fake.calls) == 2


def test_complete_json_fails_after_second_invalid_json(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "cache.db")
    fake = FakeProvider("gemini", "fake-gemini", ["bad 1", "still bad"])
    router = LLMRouter(_make_settings(tmp_path), {"gemini": fake}, store)

    with pytest.raises(InvalidJSONResponseError):
        router.complete_json("build:default", "sys", "user", BuildResult, "v2")
    assert len(fake.calls) == 2


def test_throttle_spacing_enforced_between_calls(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "cache.db")
    clock = FakeClock()
    fake = FakeProvider(
        "gemini",
        "fake-gemini",
        [
            '{"improved_prompt": "one", "assumptions": []}',
            '{"improved_prompt": "two", "assumptions": []}',
        ],
    )
    router = LLMRouter(
        _make_settings(tmp_path, gemini_interval=15.0),
        {"gemini": fake},
        store,
        clock=clock.monotonic,
        sleeper=clock.sleep,
    )

    router.complete_json("build:default", "sys", "first", BuildResult, "v2", use_cache=False)
    clock.now += 4.0
    router.complete_json("build:default", "sys", "second", BuildResult, "v2", use_cache=False)

    assert clock.sleeps == [11.0]


def test_retry_with_429_honors_retry_after_and_exponential_backoff(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "cache.db")
    clock = FakeClock()
    fake = FakeProvider(
        "gemini",
        "fake-gemini",
        [
            RateLimitError("429", retry_after_s=7.0),
            ProviderServerError("503"),
            '{"improved_prompt": "ok", "assumptions": []}',
        ],
    )
    router = LLMRouter(
        _make_settings(tmp_path),
        {"gemini": fake},
        store,
        clock=clock.monotonic,
        sleeper=clock.sleep,
        jitter_fn=lambda _: 0.0,
        base_backoff_s=1.0,
    )

    built, _ = router.complete_json("build:default", "sys", "hello", BuildResult, "v2")
    assert built.improved_prompt == "ok"
    assert clock.sleeps == [7.0, 2.0]


def test_fallback_to_next_provider_after_retry_exhaustion(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "cache.db")
    clock = FakeClock()
    gemini = FakeProvider(
        "gemini",
        "fake-gemini",
        [RateLimitError("429"), RateLimitError("429")],
    )
    groq = FakeProvider(
        "groq",
        "fake-groq",
        ['{"improved_prompt": "from groq", "assumptions": []}'],
    )
    router = LLMRouter(
        _make_settings(tmp_path, max_retries=2),
        {"gemini": gemini, "groq": groq},
        store,
        clock=clock.monotonic,
        sleeper=clock.sleep,
        jitter_fn=lambda _: 0.0,
    )

    built, meta = router.complete_json("build:default", "sys", "query", BuildResult, "v2")
    assert built.improved_prompt == "from groq"
    assert meta.provider == "groq"
    assert len(gemini.calls) == 2
    assert len(groq.calls) == 1


def test_daily_budget_exhaustion_skips_to_fallback_and_raises_503_error(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "cache.db")
    clock = FakeClock()
    gemini = FakeProvider(
        "gemini",
        "fake-gemini",
        ['{"improved_prompt": "g1", "assumptions": []}'],
    )
    groq = FakeProvider(
        "groq",
        "fake-groq",
        ['{"improved_prompt": "q1", "assumptions": []}'],
    )
    router = LLMRouter(
        _make_settings(tmp_path, gemini_budget=1, groq_budget=1),
        {"gemini": gemini, "groq": groq},
        store,
        clock=clock.monotonic,
        sleeper=clock.sleep,
    )

    first, m1 = router.complete_json("build:default", "sys", "q1", BuildResult, "v2")
    assert first.improved_prompt == "g1"
    assert m1.provider == "gemini"

    second, m2 = router.complete_json("build:default", "sys", "q2", BuildResult, "v2")
    assert second.improved_prompt == "q1"
    assert m2.provider == "groq"

    with pytest.raises(AllProvidersExhaustedError) as exc_info:
        router.complete_json("build:default", "sys", "q3", BuildResult, "v2")
    assert exc_info.value.retry_after_seconds >= 1


def test_truncation_treated_as_error_and_not_cached(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "cache.db")
    fake = FakeProvider("gemini", "fake-gemini", [TruncatedResponseError("finish_reason=length")])
    router = LLMRouter(_make_settings(tmp_path), {"gemini": fake}, store)

    with pytest.raises(TruncatedResponseError):
        router.complete_json("build:default", "sys", "q", BuildResult, "v2")
    assert store.get_cached("build:default", "q", "v2") is None


def test_current_day_key_uses_provider_timezone() -> None:
    # 2026-12-07 04:00 UTC is still 2026-12-06 20:00 PST in America/Los_Angeles.
    instant = datetime(2026, 12, 7, 4, 0, tzinfo=UTC)
    assert current_day_key("UTC", instant) == "2026-12-07"
    assert current_day_key("America/Los_Angeles", instant) == "2026-12-06"


def test_openai_compatible_provider_truncation_and_isolation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_calls: list[dict[str, object]] = []

    class FakeCompletions:
        def __init__(self, finish_reason: str, content: str) -> None:
            self._finish_reason = finish_reason
            self._content = content

        def create(self, **kwargs: object) -> object:
            captured_calls.append(kwargs)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason=self._finish_reason,
                        message=SimpleNamespace(content=self._content),
                    )
                ],
                usage=SimpleNamespace(prompt_tokens=11, completion_tokens=22, total_tokens=33),
            )

    cfg = ProviderSettings(
        name="gemini",
        api_key=SecretStr("secret-xyz"),
        model="gemini-4-hydrogen",
        base_url="https://example.invalid/v1",
    )
    provider = OpenAICompatibleProvider(cfg, timeout_s=60.0, max_tokens=2500)

    monkeypatch.setattr(
        provider._client.chat,
        "completions",
        FakeCompletions("stop", '{"ok": true}'),
    )
    out = provider.complete("sys prompt", "user prompt", json_mode=True)
    assert out == '{"ok": true}'
    assert provider.last_usage == UsageStats(prompt_tokens=11, completion_tokens=22, total_tokens=33)
    assert captured_calls[0]["max_tokens"] == 2500
    assert captured_calls[0]["response_format"] == {"type": "json_object"}
    assert "reasoning_effort" not in captured_calls[0]
    assert captured_calls[0]["messages"] == [
        {"role": "system", "content": "sys prompt"},
        {"role": "user", "content": "user prompt"},
    ]

    ollama_cfg = ProviderSettings(
        name="ollama",
        model="qwen3.5:9b",
        base_url="http://localhost:11434/v1",
        reasoning_effort="low",
    )
    ollama_provider = OpenAICompatibleProvider(ollama_cfg, timeout_s=60.0, max_tokens=2500)
    monkeypatch.setattr(
        ollama_provider._client.chat,
        "completions",
        FakeCompletions("stop", '{"ok": true}'),
    )
    ollama_provider.complete("sys", "usr", json_mode=False)
    assert captured_calls[-1]["reasoning_effort"] == "low"
    assert "response_format" not in captured_calls[-1]

    monkeypatch.setattr(
        provider._client.chat,
        "completions",
        FakeCompletions("length", '{"partial": '),
    )
    with pytest.raises(TruncatedResponseError):
        provider.complete("sys", "usr", json_mode=True)


def test_parse_retry_after_from_message() -> None:
    msg = "Quota exceeded for metric ... Please retry in 28.45s."
    assert _parse_retry_after_from_message(msg) == pytest.approx(28.45)
    groq_msg = "Rate limit reached ... requests per day (RPD): Limit 100, Used 100. Please try again in 14m24s."
    assert _parse_retry_after_from_message(groq_msg) == pytest.approx(864.0)
    gemini_delay = 'Error: {"retryInfo": {"retryDelay": "28s"}}'
    assert _parse_retry_after_from_message(gemini_delay) == pytest.approx(28.0)
    assert _parse_retry_after_from_message("no timing here") is None


def test_all_providers_exhausted_logs_per_provider_errors_and_preserves_retry_after(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    from app.llm.base import ProviderConnectionError

    store = SQLiteStore(tmp_path / "exhausted_log.db")
    clock = FakeClock()
    gemini = FakeProvider(
        "gemini",
        "fake-gemini",
        [RateLimitError("429 rpm limit", retry_after_s=45.0)],
    )
    groq = FakeProvider(
        "groq",
        "fake-groq",
        [ProviderConnectionError("connection refused"), ProviderConnectionError("connection refused")],
    )
    router = LLMRouter(
        _make_settings(tmp_path, max_retries=1),
        {"gemini": gemini, "groq": groq},
        store,
        clock=clock.monotonic,
        sleeper=clock.sleep,
        jitter_fn=lambda _: 0.0,
    )

    with (
        caplog.at_level("WARNING", logger="reframe.router"),
        pytest.raises(AllProvidersExhaustedError) as exc_info,
    ):
        router.complete("sys", "user")

    assert exc_info.value.retry_after_seconds == 45
    assert "gemini: 429 rpm limit" in caplog.text
    assert "groq: connection refused" in caplog.text

    # Subsequent call while both are in cooldown should not re-hit either provider.
    gemini_calls = len(gemini.calls)
    groq_calls = len(groq.calls)
    with pytest.raises(AllProvidersExhaustedError):
        router.complete("sys", "user")
    assert len(gemini.calls) == gemini_calls
    assert len(groq.calls) == groq_calls


def test_daily_quota_rate_limit_preserves_retry_after_seconds(tmp_path: Path) -> None:
    from app.llm.base import AllProvidersExhaustedError

    store = SQLiteStore(tmp_path / "daily_retry.db")
    fake = FakeProvider(
        "groq",
        "fake-groq",
        [RateLimitError("requests per day (RPD)", retry_after_s=864.0, is_daily_quota=True)],
    )
    cfg = _make_settings(tmp_path).model_copy(
        update={"primary_provider": "groq", "fallback_providers": []}
    )
    router = LLMRouter(cfg, {"groq": fake}, store)
    with pytest.raises(AllProvidersExhaustedError) as exc_info:
        router.complete("sys", "user", allow_fallback=False)
    assert exc_info.value.retry_after_seconds == 864


def test_cache_key_invalidates_when_system_prompt_changes(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "cache.db")
    fake = FakeProvider(
        "gemini",
        "fake-gemini",
        [
            '{"improved_prompt": "first prompt", "assumptions": []}',
            '{"improved_prompt": "second prompt", "assumptions": []}',
        ],
    )
    router = LLMRouter(_make_settings(tmp_path), {"gemini": fake}, store)

    first, m1 = router.complete_json("build:default", "system v1", "same input", BuildResult, "v4")
    assert first.improved_prompt == "first prompt"
    assert m1.cached is False

    # Same stage, input, and PROMPT_VERSION, but changed system prompt -> cache miss.
    second, m2 = router.complete_json("build:default", "system v2", "same input", BuildResult, "v4")
    assert second.improved_prompt == "second prompt"
    assert m2.cached is False
    assert len(fake.calls) == 2


def test_complete_text_cached_reuses_and_bypasses_with_no_cache(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "cache.db")
    fake = FakeProvider("gemini", "fake-gemini", ["answer one", "answer two"])
    router = LLMRouter(_make_settings(tmp_path), {"gemini": fake}, store)

    t1, m1 = router.complete_text_cached("eval_answer", "sys", "prompt", "gemini:fake")
    t2, m2 = router.complete_text_cached("eval_answer", "sys", "prompt", "gemini:fake")
    assert t1 == t2 == "answer one"
    assert m1.cached is False and m2.cached is True
    assert len(fake.calls) == 1

    t3, m3 = router.complete_text_cached(
        "eval_answer", "sys", "prompt", "gemini:fake", use_cache=False
    )
    assert t3 == "answer two"
    assert m3.cached is False
    assert len(fake.calls) == 2


@pytest.mark.skipif(os.getenv("RUN_LIVE") != "1", reason="Live smoke test requires RUN_LIVE=1")
def test_live_smoke_primary_provider(tmp_path: Path) -> None:
    settings = load_settings()
    providers = build_providers(settings)
    assert providers, "Expected at least one configured provider in .env"
    store = SQLiteStore(tmp_path / "live.db")
    router = LLMRouter(settings, providers, store)

    analysis, meta = router.complete_json(
        stage="analyze",
        system=ANALYZE_PROMPT,
        user="<query>\nWhat is the capital of France?\n</query>",
        schema_cls=AnalysisResult,
        prompt_version=PROMPT_VERSION,
        use_cache=False,
    )
    assert analysis.complexity == "simple"
    assert meta.cached is False
