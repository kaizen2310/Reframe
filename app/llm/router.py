"""LLM router with fallback chain, per-provider throttling, retries, daily budget, and cache."""

from __future__ import annotations

import json
import logging
import random
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, tzinfo
from typing import TypeVar
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ValidationError

from app.config import ProviderSettings, Settings
from app.llm.base import (
    AllProvidersExhaustedError,
    InvalidJSONResponseError,
    LLMCallMeta,
    LLMError,
    LLMProvider,
    ProviderAuthError,
    ProviderConnectionError,
    QuotaExhaustedError,
    RateLimitError,
    RetryableLLMError,
    TruncatedResponseError,
)
from app.llm.cache import SQLiteStore
from app.schemas import ProviderQuota

T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger("reframe.router")

_REPAIR_PROMPT = (
    "Your previous output could not be parsed as valid JSON matching the required schema. "
    "Return ONLY valid JSON matching the schema, with no markdown fences and no extra text."
)


def _resolve_tz(tz_name: str) -> tzinfo:
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return UTC


def current_day_key(reset_tz: str, now_utc: datetime | None = None) -> str:
    """Return YYYY-MM-DD in the provider's quota reset timezone."""
    now = now_utc or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    return now.astimezone(_resolve_tz(reset_tz)).strftime("%Y-%m-%d")


def seconds_until_reset(reset_tz: str, now_utc: datetime | None = None) -> int:
    """Return seconds remaining until the next midnight in reset_tz."""
    now = now_utc or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    tz = _resolve_tz(reset_tz)
    local_now = now.astimezone(tz)
    next_midnight = (local_now + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return max(1, int((next_midnight - local_now).total_seconds()))


def strip_json_wrappers(raw: str) -> str:
    """Strip markdown code fences and stray outer quotes around a JSON object."""
    text = raw.strip()

    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].lstrip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    # Handle stray outer single/double quotes wrapping a JSON payload.
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {'"', "'"}:
        inner = text[1:-1].strip()
        try:
            parsed = json.loads(inner)
            if isinstance(parsed, (dict, list)):
                return inner
        except json.JSONDecodeError:
            pass
        if text[0] == '"':
            try:
                unquoted = json.loads(text)
                if isinstance(unquoted, str):
                    candidate = unquoted.strip()
                    parsed_inner = json.loads(candidate)
                    if isinstance(parsed_inner, (dict, list)):
                        return candidate
            except json.JSONDecodeError:
                pass

    return text


def _parse_and_validate(raw: str, schema_cls: type[T]) -> T:
    cleaned = strip_json_wrappers(raw)
    data = json.loads(cleaned)
    return schema_cls.model_validate(data)


class LLMRouter:
    """Routes all LLM requests across providers with resilience, pacing, and caching."""

    def __init__(
        self,
        settings: Settings,
        providers: dict[str, LLMProvider],
        store: SQLiteStore,
        clock: Callable[[], float] | None = None,
        sleeper: Callable[[float], None] | None = None,
        now_fn: Callable[[], datetime] | None = None,
        jitter_fn: Callable[[float], float] | None = None,
        base_backoff_s: float = 1.0,
    ) -> None:
        self.settings = settings
        self.providers = providers
        self.store = store
        self._clock = clock or time.monotonic
        self._sleeper = sleeper or time.sleep
        self._now_fn = now_fn or (lambda: datetime.now(UTC))
        self._jitter_fn = jitter_fn or (lambda hi: random.uniform(0.0, hi))
        self._base_backoff_s = base_backoff_s

        self._throttle_locks: dict[str, threading.Lock] = {}
        self._last_call_ts: dict[str, float] = {}
        self._cooldown_until: dict[str, float] = {}
        self._state_lock = threading.Lock()

    def _get_provider_lock(self, name: str) -> threading.Lock:
        with self._state_lock:
            if name not in self._throttle_locks:
                self._throttle_locks[name] = threading.Lock()
            return self._throttle_locks[name]

    def _wait_for_throttle_slot(self, cfg: ProviderSettings) -> None:
        if cfg.min_interval_s <= 0:
            return
        lock = self._get_provider_lock(cfg.name)
        with lock:
            last = self._last_call_ts.get(cfg.name)
            now = self._clock()
            if last is not None:
                elapsed = now - last
                if elapsed < cfg.min_interval_s:
                    self._sleeper(cfg.min_interval_s - elapsed)
            self._last_call_ts[cfg.name] = self._clock()

    def _candidate_configs(
        self,
        provider_name: str | None,
        allow_fallback: bool,
    ) -> list[ProviderSettings]:
        if provider_name is None:
            return self.settings.provider_chain()
        target = provider_name.strip().lower()
        chain = [self.settings.get_provider(target)]
        if allow_fallback:
            for cfg in self.settings.provider_chain():
                if cfg.name != target:
                    chain.append(cfg)
        return chain

    def _call_with_retries(
        self,
        cfg: ProviderSettings,
        provider: LLMProvider,
        system: str,
        user: str,
        json_mode: bool,
    ) -> str:
        max_attempts = self.settings.llm_max_retries
        max_inline_wait = max(self.settings.llm_timeout_s, 60.0)

        for attempt in range(max_attempts):
            day_key = current_day_key(cfg.reset_tz, self._now_fn())
            calls_used, _ = self.store.get_daily_usage(cfg.name, day_key)
            if calls_used >= cfg.daily_budget:
                raise QuotaExhaustedError(f"{cfg.name} daily budget exhausted")

            self._wait_for_throttle_slot(cfg)
            try:
                text = provider.complete(system=system, user=user, json_mode=json_mode)
                usage = getattr(provider, "last_usage", None)
                tokens = usage.total_tokens if usage is not None else 0
                self.store.increment_daily_usage(cfg.name, day_key, calls=1, tokens=tokens)
                return text
            except TruncatedResponseError:
                self.store.increment_daily_usage(cfg.name, day_key, calls=1, tokens=0)
                raise
            except QuotaExhaustedError as exc:
                self.store.increment_daily_usage(cfg.name, day_key, calls=1, tokens=0)
                cooldown_s = (
                    exc.retry_after_seconds
                    if exc.retry_after_seconds is not None
                    else seconds_until_reset(cfg.reset_tz, self._now_fn())
                )
                self._cooldown_until[cfg.name] = self._clock() + cooldown_s
                raise
            except ProviderAuthError:
                self.store.increment_daily_usage(cfg.name, day_key, calls=1, tokens=0)
                self._cooldown_until[cfg.name] = self._clock() + 300.0
                raise
            except RetryableLLMError as exc:
                if not isinstance(exc, ProviderConnectionError):
                    self.store.increment_daily_usage(cfg.name, day_key, calls=1, tokens=0)
                if isinstance(exc, RateLimitError) and exc.is_daily_quota:
                    wait_seconds = (
                        max(1, int(exc.retry_after_s))
                        if exc.retry_after_s is not None
                        else seconds_until_reset(cfg.reset_tz, self._now_fn())
                    )
                    self._cooldown_until[cfg.name] = self._clock() + wait_seconds
                    raise QuotaExhaustedError(
                        str(exc), retry_after_seconds=wait_seconds
                    ) from exc

                retry_after = exc.retry_after_s if isinstance(exc, RateLimitError) else None
                if retry_after is not None and retry_after > max_inline_wait:
                    self._cooldown_until[cfg.name] = self._clock() + retry_after
                    raise QuotaExhaustedError(
                        f"{cfg.name} requested Retry-After={int(retry_after)}s",
                        retry_after_seconds=max(1, int(retry_after)),
                    ) from exc

                if isinstance(exc, ProviderConnectionError) and attempt >= 1:
                    raise

                if attempt >= max_attempts - 1:
                    raise

                backoff = self._base_backoff_s * (2**attempt)
                jitter = self._jitter_fn(0.5 * backoff)
                delay = max(retry_after or 0.0, backoff + jitter)
                self._sleeper(delay)

        raise LLMError(f"{cfg.name} failed after {max_attempts} attempts")

    def complete(
        self,
        system: str,
        user: str,
        json_mode: bool = False,
        provider_name: str | None = None,
        allow_fallback: bool = True,
    ) -> tuple[str, str, str]:
        """Execute an isolated completion across the fallback chain.

        Returns (response_text, provider_name, model).
        """
        candidates = self._candidate_configs(provider_name, allow_fallback)
        wait_estimates: list[int] = []
        errors: list[str] = []

        for cfg in candidates:
            provider = self.providers.get(cfg.name)
            if provider is None:
                continue

            cooldown_end = self._cooldown_until.get(cfg.name)
            now = self._clock()
            if cooldown_end is not None and now < cooldown_end:
                wait_estimates.append(max(1, int(cooldown_end - now)))
                errors.append(f"{cfg.name}: cooling down")
                continue

            day_key = current_day_key(cfg.reset_tz, self._now_fn())
            calls_used, _ = self.store.get_daily_usage(cfg.name, day_key)
            if calls_used >= cfg.daily_budget:
                wait_estimates.append(seconds_until_reset(cfg.reset_tz, self._now_fn()))
                errors.append(f"{cfg.name}: daily budget reached")
                continue

            try:
                text = self._call_with_retries(cfg, provider, system, user, json_mode)
                return text, cfg.name, provider.model
            except TruncatedResponseError:
                raise
            except (QuotaExhaustedError, ProviderAuthError, RetryableLLMError, LLMError) as exc:
                errors.append(f"{cfg.name}: {exc}")
                logger.warning("Provider %s failed, trying next fallback: %s", cfg.name, exc)
                if isinstance(exc, QuotaExhaustedError):
                    wait_estimates.append(
                        exc.retry_after_seconds
                        if exc.retry_after_seconds is not None
                        else seconds_until_reset(cfg.reset_tz, self._now_fn())
                    )
                elif not isinstance(exc, RetryableLLMError):
                    self._cooldown_until[cfg.name] = self._clock() + 300.0
                    wait_estimates.append(300)
                else:
                    if isinstance(exc, RateLimitError) and exc.retry_after_s is not None:
                        wait_s = max(1, int(exc.retry_after_s))
                    elif isinstance(exc, ProviderConnectionError):
                        wait_s = 60
                    else:
                        wait_s = max(10, int(cfg.min_interval_s or 10))
                    self._cooldown_until[cfg.name] = self._clock() + wait_s
                    wait_estimates.append(wait_s)

        if not errors:
            logger.error("No LLM providers are configured. Check your .env file.")
            raise AllProvidersExhaustedError(
                "No LLM providers are configured. Check your .env file.",
                retry_after_seconds=60,
            )

        retry_after = min(wait_estimates) if wait_estimates else 60
        logger.warning(
            "All LLM providers exhausted (retry_after=%ds): %s",
            retry_after,
            " | ".join(errors),
        )
        raise AllProvidersExhaustedError(
            "All configured LLM providers are temporarily unavailable or out of quota. "
            f"Please retry in about {retry_after} seconds.",
            retry_after_seconds=retry_after,
        )

    def complete_json(
        self,
        stage: str,
        system: str,
        user: str,
        schema_cls: type[T],
        prompt_version: str,
        use_cache: bool = True,
        provider_name: str | None = None,
        allow_fallback: bool = True,
    ) -> tuple[T, LLMCallMeta]:
        """Complete with JSON parsing, schema validation, one repair retry, and caching."""
        if use_cache:
            cached = self.store.get_cached(stage, user, prompt_version, system_prompt=system)
            if cached is not None:
                try:
                    parsed = _parse_and_validate(cached.response_text, schema_cls)
                    return parsed, LLMCallMeta(
                        provider=cached.provider,
                        model=cached.model,
                        cached=True,
                        prompt_version=prompt_version,
                    )
                except (json.JSONDecodeError, ValidationError):
                    pass

        raw, used_provider, used_model = self.complete(
            system=system,
            user=user,
            json_mode=True,
            provider_name=provider_name,
            allow_fallback=allow_fallback,
        )

        try:
            parsed = _parse_and_validate(raw, schema_cls)
        except (json.JSONDecodeError, ValidationError) as first_err:
            repair_user = f"{_REPAIR_PROMPT}\n\nValidation issue: {first_err}\n\nOriginal input:\n{user}"
            repaired_raw, used_provider, used_model = self.complete(
                system=system,
                user=repair_user,
                json_mode=True,
                provider_name=provider_name,
                allow_fallback=allow_fallback,
            )
            try:
                parsed = _parse_and_validate(repaired_raw, schema_cls)
            except (json.JSONDecodeError, ValidationError) as second_err:
                raise InvalidJSONResponseError(
                    f"Provider {used_provider} ({used_model}) returned invalid JSON after repair retry: {second_err}"
                ) from second_err

        self.store.set_cached(
            stage=stage,
            input_text=user,
            prompt_version=prompt_version,
            response_text=parsed.model_dump_json(),
            provider=used_provider,
            model=used_model,
            system_prompt=system,
        )
        return parsed, LLMCallMeta(
            provider=used_provider,
            model=used_model,
            cached=False,
            prompt_version=prompt_version,
        )

    def complete_text_cached(
        self,
        stage: str,
        system: str,
        user: str,
        prompt_version: str,
        use_cache: bool = True,
        provider_name: str | None = None,
        allow_fallback: bool = True,
    ) -> tuple[str, LLMCallMeta]:
        """Complete plain text with SQLite caching (used by eval answerer)."""
        if use_cache:
            cached = self.store.get_cached(stage, user, prompt_version, system_prompt=system)
            if cached is not None:
                return cached.response_text, LLMCallMeta(
                    provider=cached.provider,
                    model=cached.model,
                    cached=True,
                    prompt_version=prompt_version,
                )

        text, used_provider, used_model = self.complete(
            system=system,
            user=user,
            json_mode=False,
            provider_name=provider_name,
            allow_fallback=allow_fallback,
        )
        self.store.set_cached(
            stage=stage,
            input_text=user,
            prompt_version=prompt_version,
            response_text=text,
            provider=used_provider,
            model=used_model,
            system_prompt=system,
        )
        return text, LLMCallMeta(
            provider=used_provider,
            model=used_model,
            cached=False,
            prompt_version=prompt_version,
        )

    def get_quota_status(self) -> list[ProviderQuota]:
        """Return today's quota usage per provider from SQLite."""
        now = self._now_fn()
        items: list[ProviderQuota] = []
        for cfg in self.settings.providers.values():
            day_key = current_day_key(cfg.reset_tz, now)
            calls_used, _ = self.store.get_daily_usage(cfg.name, day_key)
            items.append(
                ProviderQuota(
                    provider=cfg.name,
                    model=cfg.model,
                    configured=cfg.is_configured,
                    calls_used=calls_used,
                    daily_budget=cfg.daily_budget,
                    remaining=max(0, cfg.daily_budget - calls_used),
                    reset_tz=cfg.reset_tz,
                    day_key=day_key,
                )
            )
        return items
