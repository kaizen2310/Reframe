"""OpenAI-compatible LLM provider implementations (Gemini, Groq, Mistral, Ollama)."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

import openai
from openai import OpenAI

from app.config import ProviderSettings, Settings
from app.llm.base import (
    LLMError,
    LLMProvider,
    ProviderAuthError,
    ProviderConnectionError,
    ProviderServerError,
    QuotaExhaustedError,
    RateLimitError,
    TruncatedResponseError,
    UsageStats,
)


def _parse_retry_after(headers: Any) -> float | None:
    if not headers:
        return None
    raw = headers.get("retry-after") or headers.get("Retry-After")
    if not raw:
        return None
    text = str(raw).strip()
    try:
        return max(0.0, float(text))
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        delta = (dt - datetime.now(UTC)).total_seconds()
        return max(0.0, delta)
    except (TypeError, ValueError):
        return None


def _parse_retry_after_from_message(message: str) -> float | None:
    match = re.search(
        r"(?:retry|try\s+again)\s+in\s+(?:(\d+(?:\.\d+)?)h)?(?:(\d+(?:\.\d+)?)m)?(?:(\d+(?:\.\d+)?)s)?",
        message,
        re.IGNORECASE,
    )
    if match and any(match.groups()):
        hours = float(match.group(1) or 0.0)
        minutes = float(match.group(2) or 0.0)
        seconds = float(match.group(3) or 0.0)
        return max(0.0, hours * 3600.0 + minutes * 60.0 + seconds)

    # Gemini OpenAI-compatible 429 payloads may embed {"retryDelay": "28s"}.
    delay_match = re.search(r'"?retryDelay"?\s*:\s*"?(\d+(?:\.\d+)?)s"?', message, re.IGNORECASE)
    if delay_match:
        return max(0.0, float(delay_match.group(1)))

    return None


def _looks_like_daily_quota(message: str, retry_after_s: float | None) -> bool:
    if retry_after_s is not None and retry_after_s <= 120.0:
        return False
    lowered = message.lower()
    markers = ("per day", "perday", "daily", "requests per day", "tokens per day", "rpd", "tpd")
    return any(marker in lowered for marker in markers)


class OpenAICompatibleProvider(LLMProvider):
    """LLMProvider backed by the OpenAI SDK against any OpenAI-compatible base_url."""

    def __init__(
        self,
        settings: ProviderSettings,
        timeout_s: float = 60.0,
        max_tokens: int = 2500,
    ) -> None:
        self.name = settings.name
        self.model = settings.model
        self.max_tokens = max_tokens
        self.reasoning_effort = settings.reasoning_effort
        self.last_usage: UsageStats | None = None
        # Disable SDK-level retries so LLMRouter controls pacing, backoff, and fallback.
        self._client = OpenAI(
            api_key=settings.raw_api_key() or "ollama",
            base_url=settings.base_url,
            timeout=timeout_s,
            max_retries=0,
        )

    def complete(self, system: str, user: str, json_mode: bool = False) -> str:
        """Execute a single isolated chat completion without conversation history."""
        self.last_usage = None
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_tokens": self.max_tokens,
        }
        if self.reasoning_effort is not None:
            kwargs["reasoning_effort"] = self.reasoning_effort
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = self._client.chat.completions.create(**kwargs)
        except openai.RateLimitError as exc:
            msg = str(exc)
            retry_after = _parse_retry_after(getattr(exc.response, "headers", None))
            if retry_after is None:
                retry_after = _parse_retry_after_from_message(msg)
            daily = _looks_like_daily_quota(msg, retry_after) and (
                retry_after is None or retry_after > 120
            )
            raise RateLimitError(
                f"{self.name} rate limited: {msg}",
                retry_after_s=retry_after,
                is_daily_quota=daily,
            ) from exc
        except openai.AuthenticationError as exc:
            raise ProviderAuthError(f"{self.name} authentication failed") from exc
        except openai.PermissionDeniedError as exc:
            raise ProviderAuthError(f"{self.name} permission denied") from exc
        except openai.APITimeoutError as exc:
            raise ProviderServerError(f"{self.name} timed out") from exc
        except openai.APIConnectionError as exc:
            raise ProviderConnectionError(f"{self.name} connection error") from exc
        except openai.APIStatusError as exc:
            status = exc.status_code
            if status == 429:
                msg = str(exc)
                retry_after = _parse_retry_after(getattr(exc.response, "headers", None))
                if retry_after is None:
                    retry_after = _parse_retry_after_from_message(msg)
                daily = _looks_like_daily_quota(msg, retry_after) and (
                    retry_after is None or retry_after > 120
                )
                raise RateLimitError(
                    f"{self.name} rate limited (429): {msg}",
                    retry_after_s=retry_after,
                    is_daily_quota=daily,
                ) from exc
            if status == 402:
                raise QuotaExhaustedError(f"{self.name} quota/billing limit reached (402)") from exc
            if status in (401, 403):
                raise ProviderAuthError(f"{self.name} auth error ({status})") from exc
            if status >= 500:
                raise ProviderServerError(f"{self.name} server error ({status})") from exc
            raise LLMError(f"{self.name} request failed ({status})") from exc
        except openai.OpenAIError as exc:
            raise ProviderServerError(f"{self.name} client error: {type(exc).__name__}") from exc

        usage = getattr(response, "usage", None)
        if usage is not None:
            self.last_usage = UsageStats(
                prompt_tokens=int(getattr(usage, "prompt_tokens", 0) or 0),
                completion_tokens=int(getattr(usage, "completion_tokens", 0) or 0),
                total_tokens=int(getattr(usage, "total_tokens", 0) or 0),
            )

        if not response.choices:
            raise ProviderServerError(f"{self.name} returned no completion choices")

        choice = response.choices[0]
        if choice.finish_reason == "length":
            raise TruncatedResponseError(
                f"{self.name} ({self.model}) output was truncated (finish_reason='length')"
            )

        content = choice.message.content if choice.message else None
        if not content or not content.strip():
            raise ProviderServerError(f"{self.name} ({self.model}) returned empty content")
        return content


def build_providers(settings: Settings) -> dict[str, LLMProvider]:
    """Instantiate LLMProvider instances for all configured providers."""
    built: dict[str, LLMProvider] = {}
    for name, cfg in settings.providers.items():
        if cfg.is_configured:
            built[name] = OpenAICompatibleProvider(
                cfg,
                timeout_s=settings.llm_timeout_s,
                max_tokens=settings.llm_max_tokens,
            )
    return built
