"""Provider-agnostic LLM interface, usage metadata, and exception types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(slots=True)
class UsageStats:
    """Token counts returned by a provider call."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class LLMCallMeta(BaseModel):
    """Metadata attached to every pipeline completion."""

    provider: str
    model: str
    cached: bool
    prompt_version: str


class LLMError(Exception):
    """Base exception for LLM layer errors."""


class RetryableLLMError(LLMError):
    """Transient provider error eligible for bounded retry."""


class RateLimitError(RetryableLLMError):
    """Raised when a provider returns HTTP 429."""

    def __init__(
        self,
        message: str,
        retry_after_s: float | None = None,
        is_daily_quota: bool = False,
    ) -> None:
        super().__init__(message)
        self.retry_after_s = retry_after_s
        self.is_daily_quota = is_daily_quota


class ProviderServerError(RetryableLLMError):
    """Raised on provider 5xx responses, network failures, or timeouts."""


class ProviderConnectionError(ProviderServerError):
    """Raised when the client cannot reach the provider over the network."""


class QuotaExhaustedError(LLMError):
    """Raised when a provider's daily quota or billing allowance is exhausted."""

    def __init__(self, message: str, retry_after_seconds: int | None = None) -> None:
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class ProviderAuthError(LLMError):
    """Raised when provider authentication or authorization fails."""


class TruncatedResponseError(LLMError):
    """Raised when provider output stopped due to finish_reason='length'."""


class InvalidJSONResponseError(LLMError):
    """Raised when JSON parsing/validation fails even after one repair retry."""


class AllProvidersExhaustedError(LLMError):
    """Raised when every configured provider is unavailable or out of quota."""

    def __init__(self, message: str, retry_after_seconds: int) -> None:
        super().__init__(message)
        self.retry_after_seconds = max(1, retry_after_seconds)


class LLMProvider(ABC):
    """Abstract interface implemented by every LLM backend."""

    name: str
    model: str
    last_usage: UsageStats | None = None

    @abstractmethod
    def complete(self, system: str, user: str, json_mode: bool = False) -> str:
        """Run a single isolated completion and return raw text."""
