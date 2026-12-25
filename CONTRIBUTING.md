# Contributing to Reframe

Thank you for contributing. This guide covers local setup, validation, evaluation, and pull
request expectations.

## Development Setup

### 1. Install prerequisites

- Python 3.11 or newer
- [`uv`](https://docs.astral.sh/uv/) recommended
- Git
- An LLM provider account or a local Ollama installation for live testing

### 2. Create a local environment

```bash
uv sync
cp .env.example .env
```

For a pip-based environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Never commit `.env`, API keys, SQLite databases, or evaluation state files.

### 3. Run the app

```bash
uv run uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. The default CORS settings allow this origin.

## Repository Conventions

- Python uses 3.11 syntax and Ruff formatting/lint conventions.
- Pydantic models belong in `app/schemas.py` unless a feature-specific schema is clearly
  better colocated with that feature.
- Provider-independent pipeline behavior belongs in `app/pipeline.py`.
- Environment settings belong in `app/config.py`.
- Prompt changes belong in `app/prompts.py` and should bump `PROMPT_VERSION`.
- Keep provider credentials and secret values in environment variables only.
- Preserve the existing response statuses:
  - `ok`
  - `needs_clarification`
  - `passthrough`

## Running Checks

Run the smallest relevant test set while developing, then run the complete offline suite
before opening a pull request.

```bash
uv run ruff check .
uv run python -m pytest -v
```

Run one test module:

```bash
uv run python -m pytest tests/test_api_pipeline.py -v
```

The default suite uses fake providers and does not call external APIs.

Optional live smoke test:

```bash
RUN_LIVE=1 uv run python -m pytest -k test_live_smoke_primary_provider -v
```

Optional ASGI loopback test:

```bash
RUN_ASGI=1 uv run python -m pytest -k test_asgi_testclient_end_to_end -v
```

Live tests require valid provider configuration and may consume provider quota.

## Tests

Tests live in `tests/` and should cover behavior, not implementation details.

Add or update tests when a change:

- Adds or changes an API endpoint or response field
- Changes routing, fallback, caching, or quota behavior
- Changes prompt gates or response status selection
- Changes configuration parsing
- Fixes a user-visible bug

Prefer extending existing test modules and use fake providers rather than live API calls.

## Evaluation Changes

Reframe includes an evaluation harness to measure prompt-quality changes.

Run a focused subset:

```bash
uv run python eval/run_eval.py --ids q05,q09
```

Run the complete development set:

```bash
uv run python eval/run_eval.py
```

Run against a held-out set:

```bash
uv run python eval/run_eval.py \
  --queries eval/queries_heldout.json \
  --state eval/progress_heldout.json \
  --results eval/results_heldout.md
```

If a prompt or dataset fingerprint changes, reset stale state instead of resuming it:

```bash
uv run python eval/run_eval.py --reset
```

Run deterministic verification after saved coding answers are generated:

```bash
uv run python eval/verify_code.py --state eval/progress.json
```

Evaluation state, generated answers, and SQLite databases are ignored and should not be
committed.

### Interpreting Evaluation Results

- LLM judge results can contain position bias.
- Low counts of decisive pairs should not be presented as strong evidence.
- Deterministic verification is more reliable for coding and SQL behavior.
- Results from dev queries should be separated from held-out and extra-set results.
- Do not add query-specific examples or rules to prompts to game evaluation data.

## Pull Request Checklist

Before opening a pull request:

- [ ] The change has focused tests.
- [ ] `uv run ruff check .` passes.
- [ ] `uv run python -m pytest -v` passes without live provider calls.
- [ ] `.env` and secrets are not included.
- [ ] SQLite, evaluation state, and generated answer files are not included.
- [ ] Prompt changes update `PROMPT_VERSION`.
- [ ] Public API or configuration changes update `README.md`.
- [ ] Deployment changes update [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).
- [ ] Evaluation-impact claims include the relevant state/results and limitations.

## Commit and PR Guidance

Keep commits focused and PR descriptions explicit:

- What changed
- Why it changed
- How behavior was verified
- Whether provider, API, or environment behavior changed
- Any follow-up work or known limitations
