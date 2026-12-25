# Reframe

> Turn a rough request into a clear, structured prompt without answering it.

Reframe helps you get better results from AI assistants by surfacing missing context,
asking clarifying questions when needed, and shaping a prompt around your goal. It runs
locally, supports Gemini, Groq, Mistral, and Ollama, and keeps prompt creation separate
from answer generation.

[Quick Start](#quick-start) | [Features](#features) | [API](#api) |
[Deployment](#deployment)

Built with FastAPI, Pydantic, OpenAI-compatible LLM APIs, and a dependency-free vanilla
HTML/CSS/JavaScript frontend.

## Why Reframe

A useful prompt needs the right intent, context, constraints, and output format. Reframe
uses a two-stage pipeline to preserve the user's request, identify missing details, and
build an effective prompt.

- **Simple queries pass through unchanged.** Clear requests such as "What is the capital
  of France?" are not rewritten unnecessarily.
- **Ambiguous queries receive clarifying questions.** Reframe asks up to three short
  questions before building the final prompt.
- **Complex queries receive structured prompts.** The output can include `[placeholders]`,
  assumptions, intent metadata, and placeholders that the UI can fill interactively.
- **Multiple response styles are available.** Choose Default, Concise, Detailed, Coding,
  or Research mode.
- **Provider fallback is built in.** Gemini, Groq, Mistral, and local Ollama endpoints can
  be configured as primary or fallback providers.

## Example

**Input**

```text
make my python code faster
```

**Reframe result**

```text
Help me improve the performance of this Python code: [code].
The code currently takes [runtime]. Preserve its behavior and explain each optimization.
```

The result can be copied, used as the next query, or refined by filling in placeholder
fields in the UI.

## Features

- Two-stage intent analysis and prompt construction
- Optional merged Stage 1/Stage 2 call for tighter provider quotas
- Passthrough, clarification, and prompt-building response paths
- Five prompt modes
- Light and dark themes
- 4,000-character query limit
- Per-IP request rate limiting
- SQLite response caching and provider quota tracking
- OpenAI-compatible provider routing and automatic fallback
- Offline test suite with fake LLM providers
- Evaluation harness with deterministic checks and LLM judging

## How It Works

```text
Browser
  |
  | POST /improve
  v
FastAPI endpoint
  |
  +--> Per-IP rate limiter
  |
  +--> Stage 1: analyze intent and ambiguity
  |       |
  |       +--> simple query --> passthrough response
  |       +--> high ambiguity --> clarification questions
  |
  +--> Stage 2: build structured prompt
  |
  +--> SQLite cache + provider router
  |
  v
JSON response
```

With `MERGE_STAGES=true`, Stage 1 and Stage 2 are combined into one provider call. This
uses the quota more efficiently but has the same gate and response behavior.

## Quick Start

### Prerequisites

- Python 3.11 or newer
- [`uv`](https://docs.astral.sh/uv/) recommended, or `pip`
- One configured provider:
  - Google AI Studio/Gemini
  - Groq
  - Mistral
  - Local Ollama

### Install

Using `uv`:

```bash
uv sync
cp .env.example .env
```

Using `pip`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

### Configure a Provider

Edit `.env` and set at least a primary provider plus its credentials and model. The
checked-in [`.env.example`](.env.example) contains defaults and comments for every
supported setting.

Example Gemini configuration:

```dotenv
PRIMARY_PROVIDER=gemini
FALLBACK_PROVIDERS=groq,mistral

GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-4-hydrogen
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
GEMINI_MIN_INTERVAL_S=15
DAILY_BUDGET_GEMINI=250
GEMINI_RESET_TZ=America/Los_Angeles
```

Ollama can be used without an API key:

```dotenv
PRIMARY_PROVIDER=ollama
FALLBACK_PROVIDERS=

OLLAMA_MODEL=qwen3.5:9b
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_REASONING_EFFORT=low
OLLAMA_MIN_INTERVAL_S=5
```

Pull and run the local model first:

```bash
ollama pull qwen3.5:9b
```

### Run Locally

```bash
uv run uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>.

## Web Interface

The interface is served directly by FastAPI from `app/static/index.html`.

- Enter a rough query and select a prompt mode.
- Clarifying questions appear when the analyzer detects a highly ambiguous request.
- Improved prompts can be copied or loaded back into the query field.
- `[bracketed placeholders]` can be filled in interactively.
- The UI preserves the original query for one-step restoration.
- Light/dark theme preference is stored locally in the browser.

## API

### `GET /`

Serves the frontend.

### `GET /health`

Returns server status, active prompt version, and configured providers.

```json
{
  "status": "ok",
  "prompt_version": "v8",
  "configured_providers": ["gemini", "groq"]
}
```

### `GET /quota`

Returns call usage and remaining daily budget for each provider.

```json
{
  "providers": [
    {
      "provider": "gemini",
      "model": "gemini-4-hydrogen",
      "configured": true,
      "calls_used": 12,
      "daily_budget": 250,
      "remaining": 238,
      "reset_tz": "America/Los_Angeles",
      "day_key": "2026-12-25"
    }
  ]
}
```

### `POST /improve`

Request:

```json
{
  "query": "make my python code faster",
  "answers": null,
  "mode": "coding"
}
```

`mode` accepts `default`, `concise`, `detailed`, `coding`, or `research`.

Improved prompt response:

```json
{
  "status": "ok",
  "improved_prompt": "Improve this Python code...",
  "assumptions": ["The code should remain behavior-compatible."],
  "analysis": {
    "task_type": "coding",
    "core_goal": "Improve Python code performance",
    "domain": "software engineering",
    "audience_level": "unknown",
    "implicit_needs": [],
    "constraints": [],
    "missing_info": ["code"],
    "complexity": "complex",
    "ambiguity": "low",
    "clarifying_questions": [],
    "desired_output": "An optimized implementation"
  },
  "meta": {
    "provider": "gemini",
    "model": "gemini-4-hydrogen",
    "cached": false,
    "prompt_version": "v8"
  }
}
```

Clarification response:

```json
{
  "status": "needs_clarification",
  "questions": ["What outcome should this prompt produce?"]
}
```

Passthrough response:

```json
{
  "status": "passthrough",
  "improved_prompt": "What is the capital of France?",
  "reason": "simple query"
}
```

Important status codes:

| Status | Meaning |
| --- | --- |
| `400` | Empty query |
| `413` | Query exceeds 4,000 characters |
| `429` | Per-IP rate limit exceeded |
| `502` | Provider returned invalid or incomplete structured output |
| `503` | All configured providers are exhausted or unavailable |

## Configuration

All supported settings are defined in [`app/config.py`](app/config.py) and documented in
[`.env.example`](.env.example).

| Variable | Purpose | Default |
| --- | --- | --- |
| `PRIMARY_PROVIDER` | First provider used for LLM calls | `gemini` |
| `FALLBACK_PROVIDERS` | Comma-separated fallback chain | `groq,mistral` |
| `MERGE_STAGES` | Combine analysis and prompt building into one call | `false` |
| `LLM_TIMEOUT_S` | Provider request timeout | `60` |
| `LLM_MAX_TOKENS` | Maximum structured response tokens | `4096` |
| `LLM_MAX_RETRIES` | Maximum retries for provider calls | `5` |
| `SQLITE_PATH` | Cache/quota database path | `data/reframe.db` |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins | Localhost ports |
| `RATE_LIMIT_PER_MIN` | Requests allowed per IP in 60 seconds | `30` |
| `LOG_QUERIES` | Log full query text instead of length only | `false` |

Relative `SQLITE_PATH` values are anchored to the repository root, regardless of the
process working directory.

Provider-specific variables follow this pattern:

```dotenv
<PROVIDER>_API_KEY=
<PROVIDER>_MODEL=
<PROVIDER>_BASE_URL=
<PROVIDER>_MIN_INTERVAL_S=
DAILY_BUDGET_<PROVIDER>=
<PROVIDER>_RESET_TZ=
```

For Ollama, only model and base URL settings are required; `OLLAMA_API_KEY` is ignored for
local service configuration.

## Testing

Run the offline unit suite and lint:

```bash
uv run python -m pytest -v
uv run ruff check .
```

Tests use fake providers and do not require API credentials by default.

Optional live and ASGI checks:

```bash
RUN_LIVE=1 uv run python -m pytest -k test_live_smoke_primary_provider
RUN_ASGI=1 uv run python -m pytest -k test_asgi_testclient_end_to_end
```

GitHub Actions runs Ruff and the offline pytest suite for pushes and pull requests to
`main` in [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow.

## Evaluation Harness

The `eval/` directory contains query sets, an evaluation runner, and deterministic code
verification.

```bash
# Run a few development queries
uv run python eval/run_eval.py --ids q05,q09

# Run the development set
uv run python eval/run_eval.py

# Run the held-out set
uv run python eval/run_eval.py \
  --queries eval/queries_heldout.json \
  --state eval/progress_heldout.json \
  --results eval/results_heldout.md

# Verify saved coding answers without an LLM
uv run python eval/verify_code.py --state eval/progress.json
```

Evaluation state and answers are intentionally ignored by Git. Prompt and dataset changes
are fingerprinted, and stale saved runs should be reset rather than resumed.

The harness compares candidate and baseline prompts, swaps judge positions to detect
judge bias, runs intent-preservation checks, and executes selected coding answers. Saved
reports and aggregate numbers in `eval/` should be interpreted as experimental evidence,
not guaranteed production quality.

## Deployment

The included [`render.yaml`](render.yaml) describes a Render web service:

- Python 3.12 runtime
- `pip install -r requirements.txt`
- `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- `/health` health check
- Gemini and Groq environment placeholders

Before deploying publicly, configure `ALLOWED_ORIGINS`, add provider keys, and review the
security and persistence cautions in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Privacy and Safety

- `LOG_QUERIES=false` by default; logs contain mode and query length rather than full text.
- API keys remain server-side in environment variables or `.env`.
- Free-tier Gemini and Mistral plans may use submitted inputs or outputs according to their
  provider policies.
- Do not send confidential, personal, proprietary, or regulated information to hosted
  providers unless that use is authorized.
- The app is not intended to be a public multi-tenant authentication service. It has no
  user accounts and should not be exposed publicly without authentication and deployment
  hardening.
- Relative SQLite paths use the repository root. The database stores cache and quota
  information, not full query text in normal query modes.

## Repository Layout

```text
app/
  main.py                 FastAPI app and routes
  config.py               Environment and provider settings
  pipeline.py             Two-stage routing and gate logic
  prompts.py              Prompt templates and prompt version
  schemas.py              Pydantic request/response models
  llm/                    Provider, router, cache, and base abstractions
  static/                 Frontend HTML and runtime config
eval/
  run_eval.py             Evaluation runner
  verify_code.py          Deterministic code/SQL verification
tests/                    Offline pytest suite
.github/workflows/        GitHub Actions CI
render.yaml               Render deployment definition
```

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) for setup,
test, evaluation, and review guidance.

## License

This project is licensed under the [MIT License](LICENSE).
