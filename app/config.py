"""Application configuration loaded from environment variables and .env."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field, SecretStr, field_validator

KNOWN_PROVIDERS = ("gemini", "groq", "mistral", "ollama")
VALID_REASONING_EFFORTS = ("none", "minimal", "low", "medium", "high")


def parse_dotenv(path: Path) -> dict[str, str]:
    """Parse a .env file into a dictionary without mutating os.environ."""
    if not path.is_file():
        return {}

    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, raw_val = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        values[key] = _clean_env_value(raw_val.strip())
    return values


def _clean_env_value(raw_val: str) -> str:
    if len(raw_val) >= 2 and raw_val[0] == raw_val[-1] and raw_val[0] in {'"', "'"}:
        return raw_val[1:-1]
    # Strip inline comments only when unquoted and preceded by whitespace.
    for idx, ch in enumerate(raw_val):
        if ch == "#" and idx > 0 and raw_val[idx - 1].isspace():
            return raw_val[:idx].rstrip()
    return raw_val


def _parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None or raw.strip() == "":
        return default
    norm = raw.strip().lower()
    if norm in {"1", "true", "yes", "on"}:
        return True
    if norm in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"Invalid boolean setting value: {raw!r}")


def _parse_csv(raw: str | None, default: list[str]) -> list[str]:
    if raw is None:
        return list(default)
    items = [part.strip() for part in raw.split(",") if part.strip()]
    return items


class ProviderSettings(BaseModel):
    """Configuration for a single LLM provider, populated from .env."""

    name: str
    api_key: SecretStr | None = None
    model: str = ""
    base_url: str = ""
    min_interval_s: float = Field(default=10.0, ge=0.0)
    daily_budget: int = Field(default=100, ge=0)
    reset_tz: str = "UTC"
    reasoning_effort: str | None = None

    @field_validator("name")
    @classmethod
    def _normalize_name(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("reasoning_effort")
    @classmethod
    def _validate_reasoning_effort(cls, value: str | None) -> str | None:
        if value is None:
            return None
        norm = value.strip().lower()
        if not norm:
            return None
        if norm not in VALID_REASONING_EFFORTS:
            raise ValueError(
                f"Invalid reasoning_effort {value!r}; expected one of {VALID_REASONING_EFFORTS}"
            )
        return norm

    @property
    def is_configured(self) -> bool:
        """Return True when model, base_url, and credentials (when required) are present."""
        has_endpoint = bool(self.model.strip() and self.base_url.strip())
        if not has_endpoint:
            return False
        if self.name == "ollama":
            return True
        return bool(self.api_key and self.api_key.get_secret_value().strip())

    def raw_api_key(self) -> str:
        """Return the raw API key string for server-side request headers only."""
        if self.api_key is None:
            return ""
        return self.api_key.get_secret_value()


class Settings(BaseModel):
    """Top-level application settings."""

    primary_provider: str = "gemini"
    fallback_providers: list[str] = Field(default_factory=lambda: ["groq", "mistral"])
    answer_provider: str = "gemini"
    judge_provider: str = "groq"
    merge_stages: bool = False

    llm_timeout_s: float = Field(default=60.0, gt=0.0)
    llm_max_tokens: int = Field(default=4096, ge=2000)
    llm_max_retries: int = Field(default=5, ge=1, le=10)

    sqlite_path: Path = Field(default_factory=lambda: _project_root() / "data" / "reframe.db")
    allowed_origins: list[str] = Field(
        default_factory=lambda: ["http://127.0.0.1:8000", "http://localhost:8000"]
    )
    rate_limit_per_min: int = Field(default=30, ge=1)
    log_queries: bool = False

    providers: dict[str, ProviderSettings] = Field(default_factory=dict)

    @field_validator("sqlite_path")
    @classmethod
    def _anchor_sqlite_path(cls, value: Path) -> Path:
        if str(value) == ":memory:" or value.is_absolute():
            return value
        return (_project_root() / value).resolve()

    def get_provider(self, name: str) -> ProviderSettings:
        """Return settings for a provider name or raise KeyError if unknown."""
        key = name.strip().lower()
        if key not in self.providers:
            raise KeyError(f"Unknown provider: {name!r}")
        return self.providers[key]

    def provider_chain(self) -> list[ProviderSettings]:
        """Return primary + fallback providers in deduplicated order."""
        ordered_names = [self.primary_provider, *self.fallback_providers]
        seen: set[str] = set()
        chain: list[ProviderSettings] = []
        for raw_name in ordered_names:
            name = raw_name.strip().lower()
            if not name or name in seen:
                continue
            seen.add(name)
            if name in self.providers:
                chain.append(self.providers[name])
        return chain


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _default_env_path() -> Path:
    return _project_root() / ".env"


def load_settings(env_path: Path | None = None) -> Settings:
    """Load application settings from environment variables with .env fallback."""
    file_values = parse_dotenv(env_path if env_path is not None else _default_env_path())

    def get_var(key: str, default: str | None = None) -> str | None:
        if key in os.environ:
            return os.environ[key]
        return file_values.get(key, default)

    primary = (get_var("PRIMARY_PROVIDER", "gemini") or "gemini").strip().lower()
    fallbacks = [
        p.lower() for p in _parse_csv(get_var("FALLBACK_PROVIDERS"), ["groq", "mistral"])
    ]
    answer_provider = (get_var("ANSWER_PROVIDER", primary) or primary).strip().lower()
    judge_provider = (get_var("JUDGE_PROVIDER", "groq") or "groq").strip().lower()

    provider_names = list(KNOWN_PROVIDERS)
    for extra in [primary, *fallbacks, answer_provider, judge_provider]:
        if extra and extra not in provider_names:
            provider_names.append(extra)

    providers: dict[str, ProviderSettings] = {}
    for name in provider_names:
        prefix = name.upper()
        raw_key = get_var(f"{prefix}_API_KEY", "") or ""
        default_reasoning = "low" if name == "ollama" else None
        raw_reasoning = get_var(f"{prefix}_REASONING_EFFORT", default_reasoning)
        providers[name] = ProviderSettings(
            name=name,
            api_key=SecretStr(raw_key) if raw_key.strip() else None,
            model=(get_var(f"{prefix}_MODEL", "") or "").strip(),
            base_url=(get_var(f"{prefix}_BASE_URL", "") or "").strip(),
            min_interval_s=float(get_var(f"{prefix}_MIN_INTERVAL_S", "10") or "10"),
            daily_budget=int(get_var(f"{prefix}_DAILY_BUDGET") or get_var(f"DAILY_BUDGET_{prefix}", "100") or "100"),
            reset_tz=(get_var(f"{prefix}_RESET_TZ", "UTC") or "UTC").strip(),
            reasoning_effort=raw_reasoning,
        )

    return Settings(
        primary_provider=primary,
        fallback_providers=fallbacks,
        answer_provider=answer_provider,
        judge_provider=judge_provider,
        merge_stages=_parse_bool(get_var("MERGE_STAGES"), False),
        llm_timeout_s=float(get_var("LLM_TIMEOUT_S", "60") or "60"),
        llm_max_tokens=int(get_var("LLM_MAX_TOKENS", "4096") or "4096"),
        llm_max_retries=int(get_var("LLM_MAX_RETRIES", "5") or "5"),
        sqlite_path=Path(
            (get_var("SQLITE_PATH", "data/reframe.db") or "data/reframe.db").strip()
        ),
        allowed_origins=_parse_csv(
            get_var("ALLOWED_ORIGINS"),
            ["http://127.0.0.1:8000", "http://localhost:8000"],
        ),
        rate_limit_per_min=int(get_var("RATE_LIMIT_PER_MIN", "30") or "30"),
        log_queries=_parse_bool(get_var("LOG_QUERIES"), False),
        providers=providers,
    )
