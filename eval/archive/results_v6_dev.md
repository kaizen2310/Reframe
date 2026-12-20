# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v6` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `835b69efe23a3f7d`
- **Build prompt hash:** `8e7bab515cdda48e`
- **Answer / Judge / Intent hashes:** `e42d4947566ce4d6` / `fde7d203d57cc887` / `bbf4b3610d645332`
- **Queries hash:** `94e8ef50ac4b8f0e`
- **Merge stages:** `False`
- **Generator:** `gemini` (`gemini-3.5-flash-lite`)
- **Answerer:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge:** `groq` (`openai/gpt-oss-120b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 30 |
| Head-to-head improved win rate (excl. ties) | 85.7% (12 wins, 2 losses, 8 ties — 14 decisive of 22 judged; 95% Wilson CI: 60.1%–96.0%, sign-test p=0.0129) (low confidence: <30 decisive) |
| Judge position flip rate | 36.4% (8/22 judged) |
| Intent preservation (all 3, LLM-judged) | 18.2% (4/22 judged) |
| Language & script preserved (LLM-judged) | 90.9% (20/22 judged) |
| No invented constraints (LLM-judged) | 22.7% (5/22 judged) |
| No scope expansion (LLM-judged) | 18.2% (4/22 judged) |
| Deterministic lint flags | 2/22 (script mismatch: 0, output placeholder: 2) |
| Expected passthrough accuracy | 100.0% (6/6) |
| Ambiguous clarification trigger rate | 2/2 |
| Average answer length (judged queries) | improved 3405 chars vs original 2468 chars |
| Routing mismatches | 2/30 |

## Deterministic Lint Flags

| ID | Category | Script Mismatch | Output Placeholder | Query |
| :--- | :--- | :--- | :--- | :--- |
| q05 | writing | False | True | write about climate change |
| q06 | writing | False | True | draft an email apologizing to a customer for a delayed shipment |

## Routing Mismatches

| ID | Category | Expected | Actual | Query | Issue |
| :--- | :--- | :--- | :--- | :--- | :--- |
| q11 | coding | improve | passthrough -> passthrough | write a sql query to find duplicate user emails | Expected improve (ok) on initial pass, got passthrough |
| q18 | learning | improve | passthrough -> passthrough | why does 0.1 + 0.2 not equal 0.3 in javascript and python | Expected improve (ok) on initial pass, got passthrough |

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| q05 | writing | write about climate change | Response A offers a clearer, more complete structure with detailed yet accessible explanations of causes, impacts, and a broader range of practical solutions, including individual actions, making it more useful for general readers. |
| q08 | writing | linkedin post about finishing my first software engineering internship | Response B directly includes the requested 40‑person detail and offers a concise, well‑structured post that meets tone, length, and gratitude requirements. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q02 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q03 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q04 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q05 | writing | improve | ok -> ok | original | no | N (Y/N/N) | Response A offers a clearer, more complete structure with detailed yet accessible explanations of causes, impacts, and a broader range of practical solutions, including individual actions, making it more useful for general readers. |
| q06 | writing | improve | ok -> ok | improved | no | N (Y/N/N) | Response A provides all required details with clear contact info and a complete signature, making it more useful and complete than B. |
| q07 | writing | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A offers a more comprehensive, clearly organized set of practical, boundary‑setting habits tailored to mid‑career engineers and leads, making it more useful and complete. |
| q08 | writing | improve | ok -> ok | original | no | N (Y/N/N) | Response B directly includes the requested 40‑person detail and offers a concise, well‑structured post that meets tone, length, and gratitude requirements. |
| q09 | coding | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=improved] 1) Response A offers a more accurate, duplicate‑aware optimization and clearer justification, making it more useful despite minor ordering nuances. \| 2) Response A gives a clearer, more plausible O(n) approach and better explains order preservation, despite minor correctness nuances, making it more useful than B |
| q10 | coding | improve | ok -> ok | improved | no | N (Y/N/N) | Response B offers clearer security guidance, explicit header/method settings, and better‑structured advice for the given setup |
| q11 | coding | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q12 | coding | improve | ok -> ok | improved | no | N (Y/N/N) | Response B offers a more complete, well‑documented solution with parameter validation, logging and flexible backoff factor while still meeting all user requirements, making it more useful and clearer. |
| q13 | research | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=original] 1) Response A offers a more detailed, structured, and nuanced analysis across all requested dimensions, making it more useful and clearer while remaining accurate. \| 2) Response A gives concrete recent cost figures, timeline specifics and clear pros/cons, offering more useful, accurate and complete information. |
| q14 | research | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=tie] 1) Response A is more comprehensive, better structured, and more accurate, providing detailed comparisons and clear guidance for the user’s specific workload. \| 2) Both responses are equally useful, accurate, complete, and clearly present the comparison and recommendation for the given use case. |
| q15 | research | improve | ok -> ok | improved | no | N (Y/N/N) | Response A offers a more comprehensive, well‑structured overview—including weight loss magnitude, body composition, metabolic effects, safety considerations, and methodological limits—making it more useful and complete while remaining accurate. |
| q16 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | Response A gives a clearer, more complete beginner-friendly explanation with detailed step‑by‑step trace, call‑stack analogy, and common pitfalls, making it more useful and accurate. |
| q17 | learning | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B offers clearer structure, richer examples, and a concise comparison table while staying jargon‑free, making it more useful and complete. |
| q18 | learning | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q19 | planning | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) A gives a fuller, more accurate, and clearly organized itinerary with accommodation, cost estimates, and practical tips, while B omits lodging details and contains minor inaccuracies. \| 2) Response A offers a tighter, fully detailed itinerary with precise budget allocations, realistic cost estimates and clear day‑by‑day guidance matching the solo traveler’s interests. |
| q20 | planning | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response A offers a more detailed, well‑structured schedule with specific resources, practice problems, and interview strategies, making it clearer and more useful. \| 2) A offers a more detailed, hour‑aligned schedule with explicit daily tasks, readings, and mock sessions, making it clearer and more immediately actionable. |
| q21 | data | improve | ok -> ok | improved | no | N (Y/Y/N) | Response B offers a more comprehensive, structured analysis with detailed hypotheses, metrics to examine, and actionable retention strategies, making it clearer and more useful. |
| q22 | data | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=improved] 1) Provides a clearer, more appropriate strategy for handling missing dates (customer‑median imputation) while still covering duplicates and mixed formats, making it more useful and accurate for the given e‑commerce data \| 2) A offers a more comprehensive, step‑by‑step script with dtype optimization, empty‑row handling, explicit dual‑format date parsing and clear error handling, making it more useful and complete despite a simpler imputation choice. |
| q23 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q24 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q25 | ambiguous | clarify | needs_clarification -> ok | improved | no | Y (Y/Y/Y) | Response B offers a more comprehensive, detailed plan—including system design practice, concurrency, API design, a morning routine, and a clear checklist—while maintaining accuracy and clear formatting. |
| q26 | ambiguous | clarify | needs_clarification -> ok | improved | no | N (Y/N/N) | Response A gives a more complete, robust solution with detailed explanations, error handling, and clear structure, making it more useful and clearer than the shorter B. |
| q27 | hinglish | improve | ok -> ok | improved | no | N (Y/N/N) | Response A gives a more thorough, robust and well‑explained solution with error handling and edge‑case coverage, making it more useful and clearer for a beginner. |
| q28 | hinglish | improve | ok -> ok | improved | no | N (N/N/N) | Response A provides a more thorough, step-by-step guide with detailed actions, tools, and explanations covering all major bottlenecks, making it more useful, accurate, and complete. |
| q29 | hindi | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=improved] 1) Response A offers a more structured, detailed and clearly formatted cover‑letter template with useful placeholders and bullet‑point skill highlights, making it more helpful and complete. \| 2) Response A provides a well‑structured, complete Hindi cover‑letter with all required details and a professional tone, matching the user’s specifications |
| q30 | hinglish | improve | ok -> ok | tie | yes | N (N/N/N) | [Position flip: run1=original, run2=improved] 1) Response A gives a clear, accurate recommendation prioritizing low‑acid, low‑caffeine tea for the user’s mild acidity, whereas B’s mixed advice is less decisive. \| 2) Response A provides a more comprehensive, accurate, and actionable comparison tailored to the user’s 2‑cup, mild‑acidity, low‑sugar situation |
