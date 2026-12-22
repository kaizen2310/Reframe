# Reframe / Prompt Magic: next steps

Status: all seven build steps from `agents.md` exist. Tests pass (41 passed, 2 opt-in skipped) and `ruff` is clean. The weak spot is the evaluation harness: it cannot yet tell you whether the prompts improve anything.

Rules from `agents.md` still apply: no features outside the spec, ask before deviating, never claim something works unless it was run. Items marked **DECISION** need an answer from the owner before any code is written.

## 1. Verification of the reported issues

Checked by reading the code and running the full test suite. Not checked: any live model call, and the saved `eval/progress.json` (it is gitignored, so it was not in the upload).

| # | Reported issue | Verdict | Evidence |
|---|---|---|---|
| 1 | `progress.json` is not tied to prompt version or model, so reruns reuse stale results | **Confirmed** | `run_evaluation` skips any id already in state (`if item.id in state: continue`). Records store no version, model or seed. `--no-cache` only affects the LLM cache, not this file. |
| 2 | Eval punishes the tool's own placeholders | **Confirmed (mechanism). Cause of the q09 loss is likely but unproven.** | `ANSWER_SYSTEM_PROMPT` tells the answering model to "pick sensible defaults" for unfilled `[placeholders]`. For q09 the model must invent code, while the raw query lets it simply ask for the code. The judge's reason matches this. |
| 3a | Only 7 of 30 queries run; 3 vs 1 is not a "75% win rate" | **Confirmed** | `results.md`: 7 queries, 4 decisive. |
| 3b | "100% intent preserved" includes unjudged queries | **Confirmed** | `intent_rate = intent_ok / total`. Passthrough rows get a deterministic verbatim check; the clarification row (q05) is hardcoded `intent_preserved=True`. So 3 of the 7 were never LLM-judged. |
| 3c | Queries routed somewhere unexpected are not flagged | **Confirmed** | Only two gate metrics exist (passthrough accuracy, clarify trigger rate). q05 has `expected_gate: improve`, stopped at clarification, and was recorded as a tie. |
| 4 | q05 gate result comes from a spec inconsistency | **Partly confirmed** | The spec never labels q05 "high", but it does use "write about climate change" as Stage 2 Example A while defining "high" loosely. The repo's `ANALYZE_PROMPT` already has a rule sending such queries to "medium". So the saved q05 result either predates that rule or Gemini ignored it. Issue 1 makes it impossible to tell. Re-run q05 after fixing issue 1 before changing policy. |
| 5 | "Restore original" does nothing | **Confirmed, and it can never do anything** | `index.html`: the backup is set on improve, the textarea is never changed, and any edit clears the backup (lines ~552, 718-726, 759-763, 805-811). Dead feature. |
| S1 | Name mismatch | **Confirmed** | "Prompt Magic" / `promptmagic` appears in README, `pyproject.toml`, `app/main.py` (title, logger), `app/config.py`, `app/__init__.py`, `index.html`, `.env.example`, `eval/` and tests. |
| S2 | SQLite path relative to launch directory | **Confirmed** | `config.py`: `Path("data/promptmagic.db")`. The `.env` path is anchored to the project root, but `SQLITE_PATH` is not. The eval harness uses the same setting, so cache and budget counters can split too. |
| S3 | Truncation returns 502 instead of trying the next provider | **Confirmed, but deliberate** | `router.complete` re-raises `TruncatedResponseError`. `test_truncation_returns_502_error` asserts the 502. The spec only lists 429, quota and 5xx as fallback triggers. A judgment call, not a bug. |
| S4 | `</query>` can close the data tag | **Confirmed** | `format_*_input` interpolate the query raw. The existing injection test only covers plain "ignore all rules" text, not tag breakout. The eval judge prompts have the same weakness (`<response_a>` etc.). |

Correction to the earlier informal review: it read q09 as "the clarification gate matters more than rewriting". Part of that loss is a harness artifact (issue 2), so do not draw that conclusion until the placeholder fix is in.

### Extra findings (not in the original list)

- **Cache key ignores the system prompt.** `make_cache_key(stage, input_text, prompt_version)` only changes when `PROMPT_VERSION` is bumped. Edit a prompt without bumping it and stale analyses and prompts are served. This compounds issue 1 and may explain q05.
- **`results.md` always prints the current `PROMPT_VERSION`,** even for records produced under older prompt text.
- **Answer calls are never cached** (`router.complete` has no cache; judge calls pass `use_cache=False`), so eval reruns re-pay about 4 calls per query. The spec said reruns use the cache.
- **Length bias is untested.** Improved prompts tend to produce longer answers, and LLM judges tend to prefer those. The judge prompt says not to, but nothing measures it.

## 2. Decisions needed

- **D1: Clarification policy.** Should "write about climate change" (q05) improve directly with placeholders (spec Example A, `expected_gate: improve`) or ask questions first? Pick one, then align `ANALYZE_PROMPT`, the Stage 2 example and `queries.json`.
- **D2: Restore button.** Option A (recommended): add a "Use this prompt" button that copies the improved prompt into the textarea, which makes Restore meaningful and keeps the existing "edit retires backup" rule. Option B: delete Restore. Option A adds a small UI feature beyond the spec, so it needs approval.
- **D3: Final name.** Reframe or Prompt Magic.
- **D4: Truncation.** Keep the 502 (spec-compliant) or try the next provider first.
- **D5: Placeholder fairness in eval.** Option A (recommended, deterministic, no extra calls): add an optional `placeholder_values` field per query in `queries.json`, in the same spirit as `sample_answers`, and substitute them before the improved prompt is answered. Option B: one extra LLM call per query that fills placeholders as a simulated user. Option C: drop the "use defaults" instruction. This extends the harness beyond the spec, so it needs approval.

## 3. Tasks, in order

### Step A: make the eval trustworthy (before any more runs)

- [ ] Delete the local `eval/progress.json` now.
- [ ] Add a run fingerprint (`PROMPT_VERSION`, hash of the analyze and build prompt text, generator, answer and judge provider and model IDs, seed) to the top of `progress.json`. On mismatch, refuse to resume, or discard with a clear message. Add a test.
- [ ] Include a hash of the system prompt in `make_cache_key` (or derive `PROMPT_VERSION` from the prompt text). Update `tests/test_llm.py`. This invalidates the existing cache, which is intended.
- [ ] Print the fingerprint in `results.md` instead of only `PROMPT_VERSION`.
- [ ] Fix the metrics in `render_results_markdown`:
  - intent rate uses judged queries only (`final_status == "ok"`); show the denominator;
  - show "N decisive of M judged" next to the win rate, and mark it low-confidence while decisive is small;
  - add a **routing mismatch** table: expected improve but got passthrough or clarify, expected passthrough but got changed, expected clarify but got neither.
- [ ] Apply D5 in `_evaluate_one`.
- [ ] Add average answer length (improved vs original) to the report so length bias is visible. Optional but cheap.
- [ ] Escape or neutralize angle brackets in judge inputs (see Step C).
- [ ] Update `tests/test_eval.py` for all of the above.

### Step B: run the full evaluation

- [ ] Re-run q05 and q09 first (`--ids q05,q09`) to see whether D1 and D5 changed anything.
- [ ] Run all 30: `uv run python eval/run_eval.py`.
- [ ] Budget estimate: about 4 Gemini calls and 2 Groq calls per improved query, fewer for passthrough. Roughly 90 Gemini and 45 Groq calls for the remaining 23, around 30 minutes at the default throttle. This is well under the daily budgets.
- [ ] Read the routing-mismatch table before the win rate. Treat 30 queries as a smoke test: if you tune prompts against them, hold a few out as a check.

### Step C: hardening

- [ ] Neutralize tag breakout in `format_analyze_input`, `format_build_input`, `format_merge_input` and the eval judge/intent inputs (escape `<` and `>` or use a per-call random delimiter). Add a test with a query containing `</query>`.
- [ ] Anchor `SQLITE_PATH` to the project root when relative (same approach as `_default_env_path`). Add a config test.
- [ ] Apply D4 if the answer is "fall back".

### Step D: product fixes

- [ ] Apply D1 consistently: `ANALYZE_PROMPT`, Stage 2 Example A, `queries.json`, `PROMPT_VERSION` bump.
- [ ] Apply D2 in `app/static/index.html`.

### Step E: rename and docs

- [ ] Apply D3 everywhere listed in the S1 row, including the DB filename default and the logger name. Keep `.env.example` and README in sync.
- [ ] Update the README sections on `eval/progress.json` (now fingerprinted), the new report columns and the routing-mismatch table.
- [ ] Final check: `uv run python -m pytest -v` and `uv run ruff check .` both clean, and say plainly which parts were never run against a live model.

## 4. Definition of done for this round

- A rerun after any prompt change cannot silently reuse old results or old cache entries.
- `results.md` reports judged-only intent rate, the decisive count, and routing mismatches.
- All 30 queries have run once under one fingerprint.
- Restore either works or is gone; one project name everywhere; DB path independent of launch directory.