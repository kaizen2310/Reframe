# Reframe: round 2 (improve the results, and prove them)

Starting point: round 1 is done. Prompt v5, 30 queries, one fingerprint. Improved beat original 15 to 7 on 22 decisive queries (95% interval about 47 to 84%, sign test p about 0.13). Tests 45 passed / 2 skipped, ruff clean.

Rules from `agents.md` still apply: ask before adding anything outside the spec, never claim something works unless it was run, no paid services. Anything marked **APPROVAL** touches code or scope that `agents.md` does not cover, so ask the owner first.

I wrote the prompt rules in section 3 as additions to the existing v5 text because I have not seen the current `prompts.py`. Read it first and merge the rules in; do not replace the prompts wholesale.

## 1. What round 1 showed (from `eval/progress.json`)

| Finding | Evidence | Action |
|---|---|---|
| The build prompt asks the *answer* to contain placeholders | q06 ("ready-to-use email template with clear placeholders in brackets"), q08 ("full post draft with clear placeholders"), q29 ("placeholders ke sath"). The judge reasons for q06 and q08 cite placeholders. About 3 of 7 losses. | Prompt rule P2 |
| Language and script drift | q29: Devanagari Hindi query became a romanized Hinglish prompt and lost, yet `intent_preserved` was `true`. q30: Hinglish became English (caught). 2 of 4 non-English queries drifted. | Prompt rule P1, deterministic check, split intent check |
| Invented constraints and scope creep passed the intent check | q23 added "streaming", "standard libraries only", "include code snippets". q15 widened to longevity and autophagy. q30 added sleep and weight management. | Prompt rules P3 and P4, split intent check |
| Possible length bias | Improved answer longer in 19 pairs: 14 wins. Same length or shorter in 3 pairs: 1 win. | Length-capped run, swapped-position double judging |
| The judge cannot verify code | q09: the judge called the original's answer a correct O(n) solution preserving order and duplicates. That is exactly what a judge reading code cannot verify. | Save answers, run coding answers |
| Gate: q23 rewritten and lost | The query already stated role, task, format and count. | Analyze rule A1 |
| Gate: q10, q11, q18 passed through, expected improve | All three are specific, answerable questions. The labels may be wrong, or the gate too lax. | Forced-improve test, then relabel or tighten |
| Fingerprint gaps | No hash of the answer, judge or intent prompts, or of `queries.json`. `improved_is_a` is not stored. Answers are not stored, only their lengths. | Harness changes H1 to H3 |

Category results (22 judged): planning 3/3, learning 2/2, data 2/2, research 2/3, Hindi/Hinglish 3/4, writing 2/4, coding 1/3, already-good 0/1. Samples are tiny; treat them as hints.

## 2. Approvals and decisions needed

- **D6: Length control.** Option A (recommended): add the same cap to both answer arms in `ANSWER_SYSTEM_PROMPT` ("at most 400 words; code blocks do not count") and make the capped run the headline, keeping the uncapped numbers as a secondary column. Option B: leave answers uncapped and report win rate on length-matched pairs only. A is cleaner but needs a flag, `--length-cap 400`.
- **D7 (APPROVAL): Baseline arms.** Add eval-only arms: `raw`, `naive` (one LLM call: "Improve this prompt: ..." with a fixed minimal system prompt), `merged` (existing `MERGE_STAGES`) and `full`. The naive prompt lives in `eval/` only, never in `app/`.
- **D8 (APPROVAL): `force_improve`.** Add `force_improve: bool = False` to `improve_query`, used only by the eval, to bypass the passthrough gate for q10, q11 and q18.
- **D9: Routing labels.** After the forced-improve test: if improving q10, q11 or q18 wins, tighten the gate; if it loses, relabel them `passthrough` and drop their `fill_in`.
- **D10 (APPROVAL): CI.** A GitHub Actions workflow running the offline tests and ruff. A hosted demo stays out of scope until the owner asks for it (`agents.md` section 12).

## 3. Prompt v6 (merge into `app/prompts.py`, bump `PROMPT_VERSION` to `v6`)

Add these to the **faithfulness rules** in `BUILD_PROMPT`:

```
- Language: write the improved prompt in the same language and the same script as the user's query. A Devanagari Hindi query gets a Devanagari Hindi prompt, including the section labels. A romanized Hinglish query gets a romanized Hinglish prompt; English technical terms are fine inside it. Never switch to English or to another script.
- Placeholders: a [placeholder] marks a detail the user fills in before sending the prompt. Never write instructions that ask the assistant to produce a template, a draft with blanks, or text containing [bracketed placeholders]. The output format must describe a finished result.
- No invented constraints: constraints must come from the query or the user's answers. Do not add library limits (for example "standard library only"), architectural assumptions (for example "streaming"), word counts, tone, tools or deliverables the user did not mention. If such a detail would matter, use a [placeholder] or leave it out.
- Scope: clarify and structure what the user asked. Do not add topics, sections or extra deliverables they did not ask for or clearly imply.
```

Add to the **"simple" definition** in `ANALYZE_PROMPT` (rule A1):

```
- A query that already states its task, its output format and its constraints (for example a role, a count and a format) is "simple": extra structure would not help, so it is returned unchanged.
```

Keep the existing rule that sends recognizable-but-underspecified queries to "medium", not "high".

Add to the **few-shot examples** one Hindi (Devanagari) example, so the language rule is shown, not only stated.

## 4. Harness changes (`eval/run_eval.py`), do these before running v6

- [ ] **H1. Save the answers.** Store `orig_answer` and `improved_answer` per record (in `progress.json` or `eval/answers/<id>.json`). Gitignore it if large. Without answers you cannot read losses or run code.
- [ ] **H2. Double judging with swapped positions.** Judge each pair twice, once per order. Verdict: `improved` if both agree on improved, `original` if both agree on original, otherwise `tie`. Store `improved_is_a` for each call, and report the flip rate (a position-bias indicator). Cost: one extra Groq call per judged query.
- [ ] **H3. Fingerprint hashes.** Add hashes of `ANSWER_SYSTEM_PROMPT`, `JUDGE_SYSTEM_PROMPT`, `INTENT_SYSTEM_PROMPT`, and `queries.json` (so `fill_in` edits invalidate saved results), plus the length cap value. Mismatch refuses to resume, as in round 1.
- [ ] **H4. Split the intent check** into three booleans with a one-line reason: `language_script_preserved`, `no_invented_constraints`, `no_scope_expansion`. Report each rate separately; "intent preserved" means all three.
- [ ] **H5. Deterministic checks (no LLM).**
  - Script check: if the query contains Devanagari, the improved prompt must too, and the reverse.
  - Output-placeholder lint: flag any improved prompt whose "Output format" section contains the word "placeholder" (case-insensitive, also "placeholders").
  - Report the number of flagged prompts.
- [ ] **H6. Statistics in `results.md`.** For the head-to-head result, print the Wilson 95% interval and the two-sided sign-test p-value next to the win rate. Mark the result "low confidence" while decisive queries are fewer than 30.
- [ ] **H7. Length cap flag** `--length-cap N` (D6), applied identically to both answer arms.
- [ ] **H8. `.gitignore`.** Add `eval/progress*.json` and `eval/answers/` so extra run states are not committed.
- [ ] **H9. Tests** for every item above (fake providers only).

## 5. Held-out queries (owner to review before use)

Create `eval/queries_heldout.json` and run it with `--queries`. **Never tune prompts against it.** Run it once per prompt version after tuning on the 30 dev queries, and record the result.

```json
[
  {"id": "h01", "category": "writing", "expected_gate": "improve",
   "query": "write a cover letter for a junior backend developer role",
   "fill_in": "Fresh graduate, Python/FastAPI/PostgreSQL, applying to a logistics startup, about 250 words, confident but not boastful."},
  {"id": "h02", "category": "writing", "expected_gate": "improve",
   "query": "write a message to my landlord asking to fix the heating",
   "fill_in": "Flat 4B, heating broken for 5 days, polite but firm, mention I already reported it by phone on Monday."},
  {"id": "h03", "category": "coding", "expected_gate": "improve",
   "query": "write a python function to validate an indian phone number",
   "fill_in": "Python 3.12, regex only, accept an optional +91 prefix and 10-digit mobile numbers starting with 6 to 9, return a bool."},
  {"id": "h04", "category": "coding", "expected_gate": "improve",
   "query": "my react component re-renders too much",
   "fill_in": "React 18, a list of 500 rows, inline arrow functions passed to memoized child components, minimal code changes preferred."},
  {"id": "h05", "category": "research", "expected_gate": "improve",
   "query": "is a 4 day work week better for productivity",
   "fill_in": "Focus on pilot studies from 2022 to 2025 in the UK and US, outcomes: productivity and burnout."},
  {"id": "h06", "category": "learning", "expected_gate": "improve",
   "query": "explain how database indexes work",
   "fill_in": "Learner knows basic SQL, wants B-tree intuition and when indexes hurt performance."},
  {"id": "h07", "category": "planning", "expected_gate": "improve",
   "query": "plan my weekly meal prep for a month on a budget",
   "fill_in": "Vegetarian, India, about 3000 rupees per week, one cooking session on Sunday."},
  {"id": "h08", "category": "data", "expected_gate": "improve",
   "query": "how do i find outliers in my sales data",
   "fill_in": "pandas, 2 years of daily sales for 40 stores, strong seasonality, want to flag anomalies, not just extreme values."},
  {"id": "h09", "category": "hinglish", "expected_gate": "improve",
   "query": "mujhe SQL joins samjhao example ke saath",
   "fill_in": "Beginner hoon, MySQL use karta hoon, tables students aur courses hain."},
  {"id": "h10", "category": "hindi", "expected_gate": "improve",
   "query": "अपने दोस्त को जन्मदिन की बधाई देने के लिए एक मज़ेदार संदेश लिखो",
   "fill_in": "दोस्त का नाम रोहन है, कॉलेज का दोस्त, 25वाँ जन्मदिन, हल्का-फुल्का हास्य, 3 से 4 पंक्तियाँ।"},
  {"id": "h11", "category": "simple_factual", "expected_gate": "passthrough",
   "query": "What does HTTP status 429 mean?"},
  {"id": "h12", "category": "already_good", "expected_gate": "passthrough",
   "query": "Summarize the CAP theorem in exactly 3 bullet points, each under 20 words, for a junior developer."}
]
```

## 6. Run order

1. **Archive v5.** Tag the repo `v5-round1`, copy `eval/results.md` and `eval/progress.json` to `eval/archive/`. Do not delete them.
2. **Build the harness** (section 4). Run the offline tests and ruff.
3. **Rerun v5 under the new harness** on the 30 dev queries (checkout the tag, or switch the prompts back). This gives a like-for-like baseline, because round 1 numbers used the old judge and no length cap.
4. **Apply prompt v6** (section 3) and run the 30 dev queries.
5. **Read the answers** for q06, q08, q23, q29 and q30 (H1 makes this possible). For coding items (q09, q12, h03), run both answers on a few test inputs yourself instead of trusting the judge.
6. **Run the held-out set once** on v6 (and once on v5 for comparison).
7. **Force-improve test** (D8) on q10, q11 and q18, then decide D9.
8. **Baselines and ablations** (D7): run `naive` and `merged` on the dev set with separate `--state` and `--results` files, for example `--state eval/progress_naive.json --results eval/results_naive.md`. Compare each arm to `raw`, and `full` to `naive` head to head.
9. **Stronger answerer.** Repeat a 10-query subset (`--ids`) with a stronger answering model than `gemini-3.5-flash-lite` that your free tiers allow. Record the fingerprint.

Rough budget: per judged query about 4 Gemini calls (analyze, build, two answers) and 3 Groq calls (two judge calls, one intent call). The 30 dev queries are about 100 Gemini and 70 Groq calls, and the 12 held-out queries about 40 and 30. Respect the daily budgets and sleep on exhaustion, as the harness already does.

## 7. Success criteria for this round

Targets are about behavior and evidence, not a win-rate number, so the prompts do not get tuned just to hit one.

- No improved prompt changes language or script (H5 and H4 report 0 failures on all non-English queries, dev and held-out).
- No improved prompt asks for placeholders in its output (H5 lint flags 0).
- q23 passes through unchanged or the rewrite no longer adds constraints.
- The v6 vs v5 comparison, under the new harness, shows the win rate with interval and flip rate. A real improvement means the interval moves, not just the point estimate.
- The held-out result is reported even if it is worse than the dev result.
- `full` is compared to `naive`. If it does not beat `naive`, say so plainly and decide whether the analysis stage is worth its extra call.

## 8. README and portfolio

- [ ] Add a short "Evaluation" section: the setup (fingerprint, judge model, length cap, double judging), the dev and held-out results with intervals, the baseline comparison, and the limitations (small sample, free-tier answering model, LLM judge).
- [ ] Add the CI workflow if approved (D10): install with `uv`, run `ruff check .` and the offline `pytest` only. No keys, no live tests.
- [ ] Keep the README claims in line with `results.md`. Do not quote a bare percentage without the decisive count and the interval.