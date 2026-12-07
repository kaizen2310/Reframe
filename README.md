# Prompt Magic

Prompt Magic takes a rough query (for example, `"write about climate change"`) and turns it into a clear, structured prompt that gets better results from an AI assistant—without ever answering the query itself.

- **Simple queries** (factual lookups, short definitions, or already complete prompts) pass through unchanged.
- **Highly ambiguous queries** return up to 3 short clarifying questions first, then rebuild the prompt once you answer.
- **All other queries** return one structured prompt with `[placeholders]` for missing details, a list of assumptions made, and lightweight intent tags.

## Setup from Scratch

### 1. Prerequisites
- Python 3.11+
- [`uv`](https://docs.astral.sh/uv/) (recommended) or `pip`
- At least one free-tier API key (Google AI Studio / Gemini, Groq, or Mistral) or a local [Ollama](https://ollama.com/) instance

### 2. Install Dependencies

Using `uv`:
```powershell
uv sync
```

Or using `pip`:
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure `.env`

Copy `.env.example` to `.env` and fill in your API keys:

```powershell
Copy-Item .env.example .env
```

All model IDs, base URLs, rate-limit intervals, daily budgets, and reset timezones live in `.env`:
- **Primary (`gemini`)**: Google AI Studio OpenAI-compatible endpoint (`https://generativelanguage.googleapis.com/v1beta/openai/`), default model `gemini-4-hydrogen` (or `gemini-3.5-flash-lite` for higher free-tier RPM/RPD), daily reset timezone `America/Los_Angeles`, default `GEMINI_MIN_INTERVAL_S=15`.
- **Secondary & Evaluation Judge (`groq`)**: `https://api.groq.com/openai/v1`, default model `openai/gpt-oss-120b` (or `qwen/qwen3.8-27b` / `openai/gpt-oss-20b`), daily reset timezone `UTC`, default `GROQ_MIN_INTERVAL_S=10`.
- **Spare (`mistral`)**: `https://api.mistral.ai/v1`, default model `mistral-small-latest`, daily reset timezone `UTC`, default `MISTRAL_MIN_INTERVAL_S=10`.
- **Optional offline (`ollama`)**: `http://localhost:11434/v1` (set `OLLAMA_MODEL` to a locally pulled model).

### 4. Run the App

```powershell
uv run python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.

API endpoints:
- `GET /` — Single-file vanilla HTML/CSS/JS frontend (`app/static/index.html`)
- `POST /improve` — Body: `{"query": "...", "answers": "...", "mode": "default|concise|detailed|coding|research"}`
- `GET /health` — Server status, active `prompt_version`, and configured providers
- `GET /quota` — Per-provider daily call counts and remaining budget from SQLite

Set `MERGE_STAGES=true` in `.env` if your primary provider's daily quota is tight and you want Stage 1 and Stage 2 combined into a single LLM call.

## Running Tests & Lint

Unit tests run completely offline using fake providers (no real API calls by default):

```powershell
uv run python -m pytest -v
uv run ruff check .
```

Optional checks:
- `RUN_LIVE=1 uv run python -m pytest -k test_live_smoke_primary_provider` — runs one live call against your configured primary provider.
- `RUN_ASGI=1 uv run python -m pytest -k test_asgi_testclient_end_to_end` — exercises Starlette's full ASGI `TestClient` loopback path.

## Evaluation Harness (`eval/`)

`eval/queries.json` contains 30 messy test queries across writing, coding, research, learning, planning, data, simple factual lookups, already-good prompts, ambiguous queries, and Hindi/Hinglish queries.

Run a subset or the full suite:

```powershell
# Run a small subset first
uv run python eval/run_eval.py --ids q01,q04,q05,q09,q16,q25,q27

# Run all 30 queries (resumes automatically from eval/progress.json)
uv run python eval/run_eval.py

# Bypass SQLite response cache for prompt iterations
uv run python eval/run_eval.py --no-cache
```

### How to Read `eval/results.md`

- **Head-to-head improved win rate (excl. ties):** Share of non-passthrough queries where an independent `JUDGE_PROVIDER` (default Groq, a different model family from Gemini) preferred the answer produced from the improved prompt over the answer from the raw query. Response order (A vs B) is randomized per query to avoid position bias.
- **Intent preservation rate:** Share of queries where the judge confirmed the improved prompt kept the user's original intent, scope, and language without inventing constraints or drifting off-topic.
- **Expected passthrough accuracy:** Share of simple factual / already-clear queries (`expected_gate: "passthrough"`) returned verbatim without unnecessary rewriting.
- **Ambiguous clarification trigger rate:** How often genuinely underspecified queries (`expected_gate: "clarify"`) triggered `needs_clarification` before Stage 2.
- **Worst Losses:** Lists any queries where the original prompt's answer beat the improved prompt's answer, along with the judge's one-line reason—use this table to spot over-engineering or prompt regressions when bumping `PROMPT_VERSION`.

## Privacy & Safety Notes

- **Free-tier training policies:** Free Gemini (Google AI Studio) and Mistral Free Mode tiers may use submitted inputs and outputs to improve their products. **Do not paste confidential, personal, proprietary, or sensitive data into the app.**
- **Local personal use only:** This app is designed to run locally on your own machine (`127.0.0.1` / `localhost`, CORS restricted to local origins, no auth/accounts). Do not expose it to public hosting without adding proper authentication and deployment hardening.
- **No query logging by default:** `LOG_QUERIES=false` is the default, so full user query text is not written to server logs (only query length and response status). API keys stay on the server in `.env` and are never sent to the frontend, logged, or committed to git.
