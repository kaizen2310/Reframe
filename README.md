# Reframe

Reframe takes a rough query (for example, `"write about climate change"`) and turns it into a clear, structured prompt that gets better results from an AI assistant—without ever answering the query itself.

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
- **Optional offline (`ollama`)**: `http://localhost:11434/v1` (set `OLLAMA_MODEL` to a locally pulled model; `OLLAMA_REASONING_EFFORT=low` and `OLLAMA_MIN_INTERVAL_S=5` keep local thinking models light on laptop hardware).

Relative `SQLITE_PATH` values (default `data/reframe.db`) are anchored to the project root regardless of which working directory you launch from.

### 4. Run the App

```powershell
uv run uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser. In the UI, **Use this prompt** loads the generated prompt into the query box so you can refine it or click **Restore original** to jump back to what you typed (manual edits retire the backup).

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
- GitHub Actions CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs `ruff check .` and the offline `pytest` suite automatically on `push` and `pull_request` (no API keys or live calls).

## Evaluation Harness (`eval/`)

`eval/queries.json` contains 30 messy dev queries across writing, coding, research, learning, planning, data, simple factual lookups, already-good prompts, ambiguous queries, and Hindi/Hinglish queries. `eval/queries_heldout.json` adds a 12-query held-out set evaluated only once per prompt version. Queries expecting improvement carry a `fill_in` field supplied symmetrically to both the original and improved answer arms so `[placeholders]` are evaluated fairly.

Run a subset, a baseline arm, or the full suite:

```powershell
# Run a small subset first
uv run python eval/run_eval.py --ids q05,q09

# Run all 30 dev queries (resumes automatically from eval/progress.json)
uv run python eval/run_eval.py

# Run the held-out set
uv run python eval/run_eval.py --queries eval/queries_heldout.json --state eval/progress_v6_heldout.json --results eval/results_v6_heldout.md

# Run baseline arms (naive or merged) and compare two saved states head-to-head
uv run python eval/run_eval.py --arm naive --state eval/progress_naive.json --results eval/results_naive.md
uv run python eval/run_eval.py --arm merged --state eval/progress_merged.json --results eval/results_merged.md
uv run python eval/run_eval.py --compare-states eval/progress.json eval/progress_naive.json --results eval/results_full_vs_naive.md

# Bypass gate for specific queries or adjust symmetric answer word cap (0 disables)
uv run python eval/run_eval.py --ids q10,q11,q18 --force-improve
uv run python eval/run_eval.py --length-cap 400 --reset

# Run deterministic unit checks on saved coding answers (q09, q12, h03) — zero LLM calls
uv run python eval/verify_code.py --state eval/progress.json
```

### Run Fingerprinting (`eval/progress.json`)

`eval/progress.json` records a **Run Fingerprint** (`prompt_version`, `arm`, `force_improve`, `length_cap`, SHA-256 hashes of `ANALYZE_PROMPT`, `BUILD_PROMPT`, `MERGE_PROMPT`, `NAIVE_SYSTEM_PROMPT`, `ANSWER_SYSTEM_PROMPT`, `JUDGE_SYSTEM_PROMPT`, `INTENT_SYSTEM_PROMPT`, and the `queries*.json` file, plus `merge_stages`, provider/model IDs, and RNG `seed`). If any of those change between runs, `eval/run_eval.py` refuses to resume stale results unless you pass `--reset` or delete the state file.

### Evaluation Results (`v6`, 400-word cap, swapped double judging)

- **Setup:** Both original and candidate prompts were answered with `gemini-3.5-flash-lite` under a symmetric `--length-cap 400` word limit (code blocks excluded). Each judged pair was scored twice in swapped A/B positions by a separate Groq model family (disagreements resolve to `tie`, making judge position bias measurable as flip rate), alongside a 3-axis split intent check (`language_script_preserved`, `no_invented_constraints`, `no_scope_expansion`) and deterministic no-LLM lints (Devanagari parity and `"placeholder"` in `Output format`).

| Run | Judge (`groq`) | Decisive / Judged | Win Rate vs Raw (excl. ties) | 95% Wilson CI | Sign-test p | Flip Rate | Lint Flags | Passthrough (`q23`/simple) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`v5` dev** (`eval/results_v5_dev.md`) | `openai/gpt-oss-120b` | 12 / 22 | 83.3% (10W / 2L / 10T) | 55.2%–95.3% | 0.0386 | 45.5% (10/22) | 3/22 | 83.3% (5/6) |
| **`v6` dev** (`eval/results.md`) | `openai/gpt-oss-120b` | 14 / 22 | 85.7% (12W / 2L / 8T) | 60.1%–96.0% | 0.0129 | 36.4% (8/22) | 2/22 | 100.0% (6/6) |
| **`v5` held-out** (`eval/results_v5_heldout.md`) | `openai/gpt-oss-120b` | 5 / 8 | 100.0% (5W / 0L / 3T) | 56.6%–100.0% | 0.0625 | 37.5% (3/8) | 2/8 | 100.0% (2/2) |
| **`v6` held-out** (`eval/results_v6_heldout.md`) | `openai/gpt-oss-120b` | 7 / 8 | 100.0% (7W / 0L / 1T) | 64.6%–100.0% | 0.0156 | 12.5% (1/8) | 0/8 | 100.0% (2/2) |
| **`naive` dev** (`eval/results_naive.md`) | `qwen/qwen3.8-27b` | 21 / 30 | 38.1% (8W / 13L / 9T) | 20.8%–59.1% | 0.3833 | 30.0% (9/30) | 0/30 | 0.0% (0/6) |
| **`merged` dev** (`eval/results_merged.md`) | `openai/gpt-oss-20b` | 14 / 24 | 100.0% (14W / 0L / 10T) | 78.5%–100.0% | 0.0001 | 41.7% (10/24) | 5/24 | 83.3% (5/6) |

- **Key takeaways:**
  - `naive` prompt rewriting hurt overall (`38.1%`, `8W / 13L / 9T` on 21 decisive of 30; CI `20.8%–59.1%`), losing especially on simple lookups, already-good prompts, ambiguous requests, and Hinglish/Hindi.
  - Two-stage `v6` fixed `q23` (`100%` passthrough on both dev `6/6` and held-out `2/2`), achieved `0` Devanagari script mismatches across dev and held-out, dropped held-out lint flags to `0/8` (from `2/8` on `v5`), and outperformed single-call `merged` on lint flags (`2/22` vs `5/24`), clarification rate (`2/2` vs `1/2`), and split intent (`18.2%`, `4/22` vs `4.2%`, `1/24`).
  - Forcing Stage 2 (`--force-improve` on `q10`, `q11`, `q18`) won on `q11` and `q18` (`2 wins, 0 losses, 1 tie` on 2 decisive of 3; CI `34.2%–100.0%`), confirming they should keep their `improve` labels while tightening Stage 1 in a future prompt revision.
  - Executing saved coding answers revealed bugs the LLM judge missed: for `q09`, the original `find_pairs` passed 5/5 duplicate and order tests while the improved `find_pairs` failed 4/5 despite a judge tie; for `q12`, the original usage example contained a `SyntaxError` while the improved code compiled and passed retry tests.
- **Limitations:** Every run has fewer than 30 decisive pairs (`low confidence`), uses free-tier `gemini-3.5-flash-lite` as the answerer, relies on an LLM judge with non-trivial position bias (`12.5%–45.5%` flip rates), and `naive`/`merged` used different Groq judge models (`qwen/qwen3.8-27b` and `openai/gpt-oss-20b`) due to Groq's `100` RPD per-model limit. Direct head-to-head `full` vs `naive` (`--compare-states`) and the 10-query stronger-answerer subset (`gemini-4-hydrogen`) remain to be run once daily free-tier quotas reset.

### How to Read `eval/results.md`

- **Run Fingerprint:** Exact prompt version, arm, prompt/dataset hashes, length cap, models, and seed that produced the report.
- **Head-to-head improved win rate (excl. ties):** Share of decisive LLM-judged pairs where both swapped A/B judge passes agreed on the candidate (`improved`) vs `original`, alongside the 95% Wilson CI and exact two-sided sign-test p-value (flagged `low confidence` below 30 decisive pairs).
- **Judge position flip rate:** Share of judged queries where the first and reversed-order judge calls disagreed on the semantic winner.
- **Split intent preservation (LLM-judged only):** `language_script_preserved`, `no_invented_constraints`, and `no_scope_expansion` reported separately and combined (`all 3`) over `final_status == "ok"` queries.
- **Deterministic lint flags:** No-LLM checks flagging Devanagari script mismatches and `"placeholder"` inside `Output format`.
- **Routing Mismatches & Worst Losses:** Lists every gate disagreement with `expected_gate` and every query where the original answer won.

## Privacy & Safety Notes

- **Free-tier training policies:** Free Gemini (Google AI Studio) and Mistral Free Mode tiers may use submitted inputs and outputs to improve their products. **Do not paste confidential, personal, proprietary, or sensitive data into the app.**
- **Local personal use only:** This app is designed to run locally on your own machine (`127.0.0.1` / `localhost`, CORS restricted to local origins, no auth/accounts). Do not expose it to public hosting without adding proper authentication and deployment hardening.
- **No query logging by default:** `LOG_QUERIES=false` is the default, so full user query text is not written to server logs (only query length and response status). API keys stay on the server in `.env` and are never sent to the frontend, logged, or committed to git.
