# Reframe — Round 2 Findings, Errors & Next-Agent Handoff Notes

This note documents runtime errors, free-tier API constraints, harness/prompt findings, and open next steps observed during Round 1 and Round 2 (`PROMPT_VERSION = "v6"`). Future coding agents should read this alongside [AGENTS.md](AGENTS.md) and [README.md](README.md) before changing prompts, provider settings, or running the evaluation harness.

---

## 1. Current Baseline State (Verified)

- **Code & UI:** App renamed to **Reframe** (`app/main.py`, `app/static/index.html`, `pyproject.toml`, `README.md`), relative `SQLITE_PATH` anchored to project root (`data/reframe.db`), `<` / `>` escaped in XML data tags, `Use this prompt` + `Restore original` flow working, `force_improve` eval flag added, GitHub Actions CI workflow added (`.github/workflows/ci.yml`).
- **Offline Checks:** `uv run ruff check .` passes cleanly; `uv run python -m pytest -v` passes **49 passed, 2 skipped** (`RUN_ASGI=1` and `RUN_LIVE=1` opt-in).
- **Round 1 Archive:** `eval/archive/results_v5_round1.md` and `eval/archive/progress_v5_round1.json`.
- **Completed Round 2 Evals (`--length-cap 400`, swapped double judging):**
  - `v5` dev (`eval/results_v5_dev.md`): **83.3%** (`10W / 2L / 10T`, CI `55.2%–95.3%`, `p=0.0386`), flip `45.5%` (`10/22`), lint `3/22`, passthrough `5/6`.
  - `v6` dev (`eval/results.md`): **85.7%** (`12W / 2L / 8T`, CI `60.1%–96.0%`, `p=0.0129`), flip `36.4%` (`8/22`), lint `2/22` (`0` script mismatches), passthrough `6/6`, clarify `2/2`.
  - `v5` held-out (`eval/results_v5_heldout.md`): **100.0%** (`5W / 0L / 3T`, CI `56.6%–100.0%`, `p=0.0625`), flip `37.5%` (`3/8`), lint `2/8`, passthrough `2/2`.
  - `v6` held-out (`eval/results_v6_heldout.md`): **100.0%** (`7W / 0L / 1T`, CI `64.6%–100.0%`, `p=0.0156`), flip `12.5%` (`1/8`), lint `0/8`, passthrough `2/2`.
  - `force_improve` on `q10,q11,q18` (`eval/results_force_improve.md`): **100.0%** (`2W / 0L / 1T`, CI `34.2%–100.0%`, `p=0.5000`).
  - `naive` dev (`eval/results_naive.md`, judge `qwen/qwen3.8-27b`): **38.1%** (`8W / 13L / 9T`, CI `20.8%–59.1%`, `p=0.3833`), flip `30.0%`, passthrough `0/6`, clarify `0/2`.
  - `merged` dev (`eval/results_merged.md`, judge `openai/gpt-oss-20b`): **100.0%** (`14W / 0L / 10T`, CI `78.5%–100.0%`, `p=0.0001`), flip `41.7%`, lint `5/24` (`2` script mismatches), routing mismatches `3/30` (`q23` leaked, `q26` skipped clarify).

---

## 2. Environment, Provider & Quota Errors Encountered

### A. Windows & Sandbox Mechanics
1. **Use `uv run python -m pytest -v`, NOT `uv run pytest`:** Windows Application Control blocks `.venv\Scripts\pytest.exe` (OS error `4551`). Always invoke `pytest` as `python -m pytest`.
2. **Offline sync in sandbox:** If `pyproject.toml` changes inside a network-restricted sandbox, run `uv lock --offline; uv sync --offline` so `uv run` does not hang trying to contact PyPI.
3. **Host network vs sandbox:** Live LLM calls fail inside the sandbox with `ProviderConnectionError` (`httpcore.ConnectError: [Errno 11001] getaddrinfo failed`). Notice `ProviderConnectionError` intentionally does **not** increment `daily_usage` in SQLite and aborts after 1 retry so offline errors don't burn fake daily budget.

### B. Provider API Findings (Verify Before Long Eval Runs)
1. **Groq free-tier model catalog:** Checking `/v1/models` on the configured Groq key returned only:
   - Working text/JSON models: `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`, `openai/gpt-oss-20b` (plus `openai/gpt-oss-safeguard-20b`, `allam-2-7b`).
   - Do **not** use `llama-3.3-70b-versatile` or `llama-3.1-8b-instant` on this key — Groq returns `404 model_not_found`.
2. **Groq per-model rate limits (critical mismatch with `.env.example`):**
   - Response headers showed `x-ratelimit-limit-requests: 100` (100 RPD **per model**) and `x-ratelimit-limit-tokens: 8000` (8000 TPM), **not** 1000 RPD.
   - A full 30-query `full`/`merged`/`naive` eval costs `66–90` Groq calls (`3` calls per judged query: 2 swapped judges + 1 split intent). Running two full evals on the same day with the same Groq judge model **will** hit the 100 RPD ceiling.
   - **Retry-After parsing fix:** Groq 429 messages say `"Please try again in 14m24s"` (rolling leaky bucket ~14.4 min/token, with `x-ratelimit-reset-requests` up to `24h0m0s`). `_parse_retry_after_from_message` in `app/llm/providers.py` now parses `XhYmZs` and `try again in ...`, and `router.py` preserves `exc.retry_after_seconds` so eval sleeps `~864s` instead of hours until midnight UTC.
   - **TPM spikes:** With `GROQ_MIN_INTERVAL_S=10`, a single large A/B prompt pair (`q11`/`q16`/`q29`) occasionally triggers a brief 10s TPM limit or transient `400 json_validate_failed` (which previously caused `router.py` to put Groq in a `300s` cooldown). If a 10-second pause isn't critical, raising `GROQ_MIN_INTERVAL_S=12` for batch evals reduces TPM retries.
3. **Gemini free-tier behavior:**
   - `gemini-4-hydrogen` hits a tight free-tier RPD cap during multi-query runs (~10–20 calls before 429s start). Use `GEMINI_MODEL=gemini-3.5-flash-lite` with `GEMINI_MIN_INTERVAL_S=6` for 12–30 query dev/eval runs.
4. **Mistral Free Mode:**
   - Returned HTTP `402` (billing/quota limit reached) -> router maps `402` to `QuotaExhaustedError` and cools Mistral down cleanly. Do not rely on Mistral as fallback until its account billing/tier is checked.

### C. Why Evals Took 15+ Minutes (and Fix Applied)
- **Root cause found:** Originally `_evaluate_one()` ran Stage A (`gemini` generate + 2 answers, ~20–25s) and Stage B (`groq` 2 swapped judges + 1 intent check, ~25–30s) sequentially, idling Gemini while waiting on Groq's 10s throttle (and vice versa).
- **Fix applied:** `eval/run_eval.py` now runs Stage B in a single background worker thread (`ThreadPoolExecutor(max_workers=1)`) overlapping Groq judging for query `i` with Gemini Stage A for query `i+1`. This preserved RNG ordering and SQLite thread safety while cutting the 12-query held-out run from `9m46s` (`v5`) to `4m30s` (`v6`).
- **Remaining un-eliminated floor:** At 100 Groq RPD/model (`1` req / `14.4` min once exhausted), running >~32 judged queries on one Groq model in one day forces 14-minute sleeps per call.

---

## 3. Prompt, Routing, Lint & Judge Findings (For Next Iteration)

1. **`Output format` false-positive lint (`q05`, `q06` in `v6` dev):**
   - Even after adding Rule P2, `v6` flagged `q05` and `q06` (`2/22`) because `BUILD_PROMPT` or the model wrote `"ensuring no placeholders..."` / `"with no bracketed placeholders"` inside `Output format`, triggering `\bplaceholders?\b` in `check_deterministic_lint()`. Inspection of the saved answers showed the outputs themselves were completely finished and contained no blanks.
   - **Next fix idea:** Strengthen Rule P2/Examples so `Output format` never mentions the word `"placeholder"` even negatively (or refine the lint after verifying the prompt stops emitting negative mentions).
2. **Stage 1 still over-routes 2–3 short coding/learning queries to `passthrough`:**
   - Under `v6`, `q11` (*"write a sql query to find duplicate user emails"*), `q18` (*"why does 0.1 + 0.2 not equal 0.3 in javascript and python"*), `h03`, and `h10` still routed `passthrough`.
   - The `force_improve` experiment proved `q11` and `q18` **both beat raw (`improved`)** when forced through Stage 2. Keep their `expected_gate: "improve"` labels and refine Stage 1 `ANALYZE_PROMPT` `"simple"` criteria in `v7` (while preserving `q01`–`q04` and `q23`/`q24` passthroughs!).
3. **LLM split-intent check (`INTENT_SYSTEM_PROMPT`) is overly strict:**
   - Combined 3-axis pass rate on `v6` was only `18.2%` (`4/22` dev) and `12.5%` (`1/8` held-out), even though blind human-aligned quality won `12W/2L` (dev) and `7W/0L` (held-out). Adding helpful `[placeholder]` slots (e.g. `[Python version]`, `[audience]`) or structured output steps (e.g. `"before/after snippets"`) gets flagged by Groq as `"invented constraints"` or `"scope expansion"`.
   - Clarify in `INTENT_SYSTEM_PROMPT` that **optional unfilled `[placeholders]`** (which the user explicitly chooses whether to fill) are NOT invented constraints.
4. **LLM judge blind spots on coding (`q09`) & high position-flip rate (`12.5%–45.5%`):**
   - Executing extracted Python code showed `q09` `orig_answer` passed **5/5** duplicate/order test cases while `v6` `improved_answer` failed **4/5** (decrementing `seen[complement]` and reversing tuple order), yet the LLM judge called it a `tie`. For coding eval queries (`q09`, `q12`, `h03`), always keep automated/manual execution checks rather than trusting judge prose alone.
5. **Two-stage `full` beats both `naive` and `merged`:**
   - `naive` hurts net quality (`38.1%`, `8W/13L/9T`) and ruins passthrough (`0/6`) and clarification (`0/2`).
   - `merged` saves 1 Gemini call per query and wins on quality (`14W/0L/10T`), but regresses on script parity (`2` Hinglish -> Devanagari drifts), placeholder leaks (`3` flags), and clarification (`q26` skipped clarification). Keep two-stage `full` as default.

---

## 4. Recommended Next Steps (In Priority Order)

1. **Finish the two quota-blocked Round 2 checks (after daily Groq/Gemini reset, zero code edits needed):**
   - Head-to-head `full` vs `naive` comparison (~44–56 Groq calls; check `openai/gpt-oss-120b` headroom first):
     ```powershell
     uv run python -u eval/run_eval.py --compare-states eval/progress.json eval/progress_naive.json --results eval/results_full_vs_naive.md
     ```
   - 10-query stronger-answerer subset (requires ~40 `gemini-4-hydrogen` calls + ~30 Groq judge calls, e.g., on `openai/gpt-oss-20b`):
     ```powershell
     $env:GEMINI_MODEL='gemini-4-hydrogen'; $env:GEMINI_MIN_INTERVAL_S='15'; $env:GROQ_MODEL='openai/gpt-oss-20b'
     uv run python -u eval/run_eval.py --ids q05,q07,q09,q12,q13,q16,q19,q21,q27,q29 --state eval/progress_stronger_ans.json --results eval/results_stronger_ans.md --reset
     ```
2. **Commit & tag clean checkpoints in Git:**
   - `main` still holds uncommitted Round 1 + Round 2 edits (`AGENTS.md`, `NEXT_STEPS*.md`, `app/`, `eval/`, `tests/`, `README.md`, `.github/`). Clean up any untracked scratch/eval debug files (`eval/results_*.md` you don't want tracked vs what you want committed—note `.gitignore` ignores `eval/progress*.json`), then commit & push to verify `.github/workflows/ci.yml` passes on GitHub.
3. **Iterate cleanly to `v7` (after completing #1 and #2):**
   - Archive `v6` `results.md` / `results_v6_heldout.md` first.
   - Target only the 3 verified `v6` defects:
     1. Eliminate `"no placeholders"` wording inside `Output format` (`q05`, `q06`).
     2. Tighten Stage 1 `ANALYZE_PROMPT` so short open/how-to queries (`q11`, `q18`, `h03`, `h10`) are `"complex"` rather than `"simple"`, without breaking `q23`/`q24` passthroughs.
     3. Refine `INTENT_SYSTEM_PROMPT` so neutral `[placeholders]` are not miscounted as invented constraints (note: changing `INTENT_SYSTEM_PROMPT` updates the fingerprint hash).
   - Add deterministic unit-test assertions for coding eval answers (`q09`, `q12`, `h03`) or keep running a verification script after each coding eval run.
