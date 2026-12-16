"""Tests for .env parsing and application configuration."""

from pathlib import Path

import pytest

from app.config import load_settings, parse_dotenv


def test_parse_dotenv_handles_comments_quotes_and_exports(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        '# comment line\n'
        'GEMINI_API_KEY="secret-val"\n'
        "export GROQ_MODEL='llama-3.3-70b-versatile'\n"
        "MISTRAL_BASE_URL=https://api.mistral.ai/v1 # trailing note\n"
        'QUOTED_HASH="value#kept"\n'
        "BLANK_KEY=\n",
        encoding="utf-8",
    )

    parsed = parse_dotenv(env_file)
    assert parsed["GEMINI_API_KEY"] == "secret-val"
    assert parsed["GROQ_MODEL"] == "llama-3.3-70b-versatile"
    assert parsed["MISTRAL_BASE_URL"] == "https://api.mistral.ai/v1"
    assert parsed["QUOTED_HASH"] == "value#kept"
    assert parsed["BLANK_KEY"] == ""


def test_defaults_do_not_hardcode_model_ids_urls_or_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for var in [
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
        "GEMINI_BASE_URL",
        "GROQ_API_KEY",
        "GROQ_MODEL",
        "GROQ_BASE_URL",
        "MISTRAL_API_KEY",
        "MISTRAL_MODEL",
        "MISTRAL_BASE_URL",
        "OLLAMA_MODEL",
        "OLLAMA_BASE_URL",
    ]:
        monkeypatch.delenv(var, raising=False)

    settings = load_settings(env_path=tmp_path / "missing.env")
    for name in ("gemini", "groq", "mistral", "ollama"):
        provider = settings.get_provider(name)
        assert provider.model == ""
        assert provider.base_url == ""
        assert provider.api_key is None
        assert provider.is_configured is False


def test_env_overrides_dotenv_and_masks_secret_in_repr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "GEMINI_API_KEY=from-file-secret\n"
        "GEMINI_MODEL=gemini-4-hydrogen\n"
        "GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/\n"
        "DAILY_BUDGET_GEMINI=250\n"
        "GEMINI_MIN_INTERVAL_S=15\n"
        "GEMINI_RESET_TZ=America/Los_Angeles\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GEMINI_API_KEY", "override-secret-value")

    settings = load_settings(env_path=env_file)
    gemini = settings.get_provider("gemini")
    assert gemini.is_configured is True
    assert gemini.raw_api_key() == "override-secret-value"
    assert "override-secret-value" not in repr(gemini)
    assert "override-secret-value" not in str(settings)
    assert gemini.daily_budget == 250
    assert gemini.min_interval_s == 15.0
    assert gemini.reset_tz == "America/Los_Angeles"


def test_ollama_configured_without_api_key(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "OLLAMA_MODEL=llama3.2\nOLLAMA_BASE_URL=http://localhost:11434/v1\n",
        encoding="utf-8",
    )

    settings = load_settings(env_path=env_file)
    ollama = settings.get_provider("ollama")
    assert ollama.is_configured is True
    assert ollama.raw_api_key() == ""
    assert ollama.reasoning_effort == "low"


def test_provider_reasoning_effort_override_and_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OLLAMA_REASONING_EFFORT", "none")
    settings = load_settings(env_path=tmp_path / "missing.env")
    assert settings.get_provider("ollama").reasoning_effort == "none"
    assert settings.get_provider("gemini").reasoning_effort is None

    monkeypatch.setenv("OLLAMA_REASONING_EFFORT", "invalid-tier")
    with pytest.raises(ValueError, match="reasoning_effort"):
        load_settings(env_path=tmp_path / "missing.env")


def test_provider_chain_deduplicates_and_preserves_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PRIMARY_PROVIDER", "gemini")
    monkeypatch.setenv("FALLBACK_PROVIDERS", "groq, gemini, mistral")

    settings = load_settings(env_path=tmp_path / "missing.env")
    assert [p.name for p in settings.provider_chain()] == ["gemini", "groq", "mistral"]


def test_invalid_max_tokens_below_2000_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LLM_MAX_TOKENS", "500")
    with pytest.raises(ValueError):
        load_settings(env_path=tmp_path / "missing.env")


def test_relative_sqlite_path_anchored_to_project_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SQLITE_PATH", raising=False)
    monkeypatch.chdir(tmp_path)
    settings = load_settings(env_path=tmp_path / "missing.env")
    expected = Path(__file__).resolve().parent.parent / "data" / "reframe.db"
    assert settings.sqlite_path == expected.resolve()

