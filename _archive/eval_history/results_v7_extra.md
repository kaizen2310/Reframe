# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v7` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `bf78e0c196a353ca`
- **Build prompt hash:** `91b71afb98a6c99a`
- **Answer / Judge / Intent hashes:** `e42d4947566ce4d6` / `fde7d203d57cc887` / `96915beedd6a2aaf`
- **Queries hash:** `e0320f3ed3701c80`
- **Merge stages:** `False`
- **Generator:** `gemini` (`gemini-3.5-flash-lite`)
- **Answerer:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge:** `groq` (`openai/gpt-oss-120b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 24 |
| Head-to-head improved win rate (excl. ties) | 84.6% (11 wins, 2 losses, 9 ties — 13 decisive of 22 judged; 95% Wilson CI: 57.8%–95.7%, sign-test p=0.0225) (low confidence: <30 decisive) |
| Judge position flip rate | 40.9% (9/22 judged) |
| Intent preservation (all 3, LLM-judged) | 68.2% (15/22 judged) |
| Language & script preserved (LLM-judged) | 95.5% (21/22 judged) |
| No invented constraints (LLM-judged) | 72.7% (16/22 judged) |
| No scope expansion (LLM-judged) | 100.0% (22/22 judged) |
| Deterministic lint flags | 0/22 (script mismatch: 0, output placeholder: 0) |
| Expected passthrough accuracy | 100.0% (2/2) |
| Ambiguous clarification trigger rate | 0/0 |
| Average answer length (judged queries) | improved 3088 chars vs original 1969 chars |
| Win rate on >25% longer improved answers | 83.3% (10W/2L/5T — 12 decisive of 17) |
| Win rate on length-matched answers (0.8x–1.25x) | 100.0% (1W/0L/4T — 1 decisive of 5) |
| Routing mismatches | 0/24 |

## Deterministic Lint Flags

No deterministic lint flags recorded.

## Routing Mismatches

No routing mismatches recorded.

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| e04 | writing | write a short README intro for my CLI tool | Response B gives a concise, accurate intro and adds installation and quick‑start usage, making it more useful and complete. |
| e17 | analysis | help me decide whether to buy a laptop or build a desktop | Response B gives clearer, more actionable specs and concrete model suggestions while covering all trade‑offs, making it more useful and complete. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| e01 | writing | improve | ok -> ok | tie | yes | N (Y/N/Y) | [Position flip: run1=original, run2=improved] 1) Response A is more concise, directly matches the landing‑page focus, stays within the word limit and provides a single clear CTA, making it more useful and on‑target. \| 2) Response A offers multiple subject line options and a clear, concise email that meets the length, tone, and CTA requirements, making it more useful. |
| e02 | writing | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=original] 1) Response A is better organized with clear sections and includes all requested highlights, making it more useful and readable for non‑technical users \| 2) A delivers the exact requested highlights in a clear, concise, and upbeat format without unnecessary extra sections. |
| e03 | writing | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=tie, run2=original] 1) Both messages are equally polite, clear, complete, and useful for declining the offer while keeping the door open \| 2) Response A offers a slightly clearer, more complete template with specific placeholders and a courteous closing that better fulfills the request |
| e04 | writing | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response B gives a concise, accurate intro and adds installation and quick‑start usage, making it more useful and complete. |
| e05 | coding | improve | ok -> ok | tie | yes | N (Y/N/Y) | [Position flip: run1=tie, run2=original] 1) Both answers provide correct, iterative flatten functions that meet the requirements, with comparable accuracy, completeness, and clarity. \| 2) Response B provides a correct iterative solution without over‑general input checks that could break tuple handling, delivering accurate, complete, and clear code. |
| e06 | coding | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) A gives a correct, simple query that meets the exact requirements without adding unintended filters, making it more accurate and directly useful. \| 2) A provides a more robust solution with a date spine to include zero‑activity months, detailed explanation, and performance tips, making it more useful and complete while still meeting the core request |
| e07 | coding | improve | ok -> ok | improved | no | Y (Y/Y/Y) | B offers a more thorough, well‑documented solution with extra test cases and complexity analysis while remaining accurate and clear. |
| e08 | coding | improve | ok -> ok | improved | no | Y (Y/Y/Y) | A offers a more thorough, production‑ready guide with clear setup, proxy handling, and custom response details, making it more useful and complete despite a minor header nuance. |
| e09 | coding | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=original] 1) Response A gives clearer explanation, handles nested parentheses and provides a complete extraction example, making it more useful despite minor escaping artifacts \| 2) Response A offers a clearer, more robust regex and extraction code with thorough explanation and stronger trailing‑punctuation handling, while B’s pattern is less clear and likely contains syntax errors. |
| e10 | research | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A gives a more thorough, accurate, and well‑structured comparison aligned with the developer’s priorities, while B is less detailed and recommends a less suitable option |
| e11 | research | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A offers a more thorough, well‑structured analysis with detailed criteria, a clear pros/cons table, and concrete recommendation, making it more useful and complete while remaining accurate. |
| e12 | research | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=tie, run2=improved] 1) Both responses are similarly accurate, comprehensive, and clearly present evidence‑based guidance, making them equally useful \| 2) Response A offers more comprehensive, clearly organized, and actionable guidance while maintaining accurate, evidence‑based nuance. |
| e13 | learning | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A offers a clearer, more comprehensive, and well-structured explanation with detailed examples and common pitfalls, making it more useful and complete for the learner. |
| e14 | learning | improve | ok -> ok | improved | no | N (Y/N/Y) | Response A offers a clearer, more comprehensive analogy, accurate HTTPS details, and additional context like key management, making it more useful and complete for the user. |
| e15 | learning | improve | ok -> ok | improved | no | N (Y/N/Y) | B offers a richer, more complete explanation with analogies, pitfalls, and extra context while remaining accurate and clear, making it more useful for the student |
| e16 | planning | improve | ok -> ok | tie | yes | N (Y/N/Y) | [Position flip: run1=original, run2=improved] 1) A gives a fuller, budget‑focused itinerary with detailed timings, cost breakdown and clear recommendations, making it more useful and complete. \| 2) Response A offers a more detailed, timed itinerary with practical tips and specific accommodation/food suggestions, making it more immediately usable despite lacking a full budget table. |
| e17 | analysis | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response B gives clearer, more actionable specs and concrete model suggestions while covering all trade‑offs, making it more useful and complete. |
| e18 | data | improve | ok -> ok | improved | no | Y (Y/Y/Y) | provides a more comprehensive, actionable plan with detailed checklist and best‑practice guidance while remaining accurate and clear |
| e19 | hinglish | improve | ok -> ok | improved | no | N (Y/N/Y) | Response B offers a clearer structure, adds a helpful comparison table and covers isolation and use‑case details, making it more complete and user‑friendly for a beginner. |
| e20 | hinglish | improve | ok -> ok | improved | no | Y (Y/Y/Y) | A offers a more detailed, actionable guide with sample resume layout and specific bullet examples, making it more useful and complete. |
| e21 | hindi | improve | ok -> ok | improved | no | N (N/Y/Y) | Response B is more accurate and clearer, with proper placeholders and includes helpful return‑date detail, making it more useful and complete. |
| e22 | hindi | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) Response A gives a clearer, realistic step-by-step budgeting plan with appropriate emergency‑fund target and investment guidance tailored to the user’s income \| 2) Response A offers a more detailed, concrete budget breakdown, actionable steps (auto‑debit, emergency fund allocation) and practical tips, making it more useful and clearer for the user. |
| e23 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| e24 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
