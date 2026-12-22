# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v6` (`arm=merged`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `835b69efe23a3f7d`
- **Build prompt hash:** `8e7bab515cdda48e`
- **Answer / Judge / Intent hashes:** `e42d4947566ce4d6` / `fde7d203d57cc887` / `bbf4b3610d645332`
- **Queries hash:** `94e8ef50ac4b8f0e`
- **Merge stages:** `True`
- **Generator:** `gemini` (`gemini-3.5-flash-lite`)
- **Answerer:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge:** `groq` (`openai/gpt-oss-20b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 30 |
| Head-to-head improved win rate (excl. ties) | 100.0% (14 wins, 0 losses, 10 ties — 14 decisive of 24 judged; 95% Wilson CI: 78.5%–100.0%, sign-test p=0.0001) (low confidence: <30 decisive) |
| Judge position flip rate | 41.7% (10/24 judged) |
| Intent preservation (all 3, LLM-judged) | 4.2% (1/24 judged) |
| Language & script preserved (LLM-judged) | 87.5% (21/24 judged) |
| No invented constraints (LLM-judged) | 12.5% (3/24 judged) |
| No scope expansion (LLM-judged) | 16.7% (4/24 judged) |
| Deterministic lint flags | 5/24 (script mismatch: 2, output placeholder: 3) |
| Expected passthrough accuracy | 83.3% (5/6) |
| Ambiguous clarification trigger rate | 1/2 |
| Average answer length (judged queries) | improved 3072 chars vs original 2404 chars |
| Routing mismatches | 3/30 |

## Deterministic Lint Flags

| ID | Category | Script Mismatch | Output Placeholder | Query |
| :--- | :--- | :--- | :--- | :--- |
| q06 | writing | False | True | draft an email apologizing to a customer for a delayed shipment |
| q22 | data | False | True | how should i clean a messy csv with missing dates and duplicate rows |
| q27 | hinglish | False | True | mujhe Python mein ek web scraper banana hai beginners ke liye samjhao |
| q28 | hinglish | True | False | meri website bahut slow load ho rahi hai, speed kaise badhaun |
| q30 | hinglish | True | False | chai aur coffee mein se roz peene ke liye health ke hisab se kya bette |

## Routing Mismatches

| ID | Category | Expected | Actual | Query | Issue |
| :--- | :--- | :--- | :--- | :--- | :--- |
| q18 | learning | improve | passthrough -> passthrough | why does 0.1 + 0.2 not equal 0.3 in javascript and python | Expected improve (ok) on initial pass, got passthrough |
| q23 | already_good | passthrough | ok -> ok | Act as a senior backend engineer. Review a FastAPI endpoint that accep | Expected passthrough, got ok |
| q26 | ambiguous | clarify | ok -> ok | fix my code it keeps crashing | Expected needs_clarification on initial pass, got ok |

## Worst Losses (Original Beat Improved)

No losses recorded in this run.

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q02 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q03 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q04 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q05 | writing | improve | ok -> ok | tie | yes | N (Y/N/Y) | [Position flip: run1=original, run2=improved] 1) Response A better matches the requested structure, provides more detailed individual actions, and more closely meets the ~600 word length. \| 2) Response A offers slightly more comprehensive coverage of causes, impacts, and both mitigation and adaptation strategies, providing a richer, structured overview. |
| q06 | writing | improve | ok -> ok | improved | no | N (Y/N/N) | Response A more accurately includes the 4‑day delay and offers all requested details. |
| q07 | writing | improve | ok -> ok | tie | yes | N (Y/Y/N) | [Position flip: run1=improved, run2=original] 1) Response A offers a clearer, more detailed set of concrete habits and a fuller exploration of burnout signs, better meeting the audience’s need for practical, actionable guidance. \| 2) Response A offers a slightly more comprehensive set of concrete boundary‑setting habits and deeper context, making it marginally more useful and complete for mid‑career engineers and leads. |
| q08 | writing | improve | ok -> ok | improved | no | N (Y/N/Y) | Response A is concise, under the 180‑word limit, and meets all user requirements while remaining clear and accurate. |
| q09 | coding | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=tie, run2=improved] 1) Both responses contain inaccuracies that prevent fully preserving the original algorithm’s behavior and output order. \| 2) Response A preserves correct order for unique cases and offers a clear, standard O(n) solution, whereas Response B contains logic errors that miscount duplicate and distinct pairs. |
| q10 | coding | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response B offers clearer, more complete guidance with detailed parameter explanations, including important caveats about wildcards and credentials, making it more useful and informative for the user's specific scenario. \| 2) Response B provides a more comprehensive, practical checklist—including origin variations, order, and preflight handling—making it slightly more useful for the user. |
| q11 | coding | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response B provides a clear, accurate query with array aggregation and includes an example output table, enhancing usefulness and clarity. \| 2) Response B provides the same correct query with optional JSON/array aggregation and adds an ORDER BY clause for easier use, making it marginally more useful and clear. |
| q12 | coding | improve | ok -> ok | improved | no | N (Y/N/N) | Response A gives a clearer, fully documented decorator with a working example, matching all user requirements. |
| q13 | research | improve | ok -> ok | improved | no | N (Y/N/N) | Response A provides a more comprehensive, structured comparison covering economics, reliability, land use, scalability, and policy context with detailed data, making it more useful and clear. |
| q14 | research | improve | ok -> ok | improved | no | N (Y/N/N) | A offers a more thorough, detailed comparison tailored to the user's heavy analytics use case. |
| q15 | research | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response A is more detailed, covers risks, specific metabolic outcomes, and study limitations, making it more useful and complete than the shorter Response B. \| 2) Response A provides a concise, evidence‑based summary that directly addresses the requested protocols, outcomes, and limitations with clear structure and precise data, making it more aligned and useful to the user's question. |
| q16 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | Response B provides a clearer, more structured explanation with added call‑stack insight and common pitfalls, making it more useful for a beginner. |
| q17 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | Response A is more detailed, covering analogies, history visualizations, conflict handling, and practical scenarios, making it more useful and complete while remaining clear. |
| q18 | learning | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q19 | planning | improve | ok -> ok | improved | no | N (Y/N/N) | Response A provides a more detailed, cost‑aware itinerary with accurate fees, clear walking routes, and specific budget tips tailored to the user's interests. |
| q20 | planning | improve | ok -> ok | improved | no | N (Y/N/N) | Response B accurately reflects the user’s 1.5‑hour weekdays + 3‑hour weekend schedule and delivers a concise, actionable 4‑week plan covering all key system‑design concepts. |
| q21 | data | improve | ok -> ok | tie | yes | N (Y/Y/N) | [Position flip: run1=original, run2=improved] 1) Response A delivers accurate, data‑driven analysis with clear, actionable steps based directly on the user’s facts, while Response B introduces speculative metrics and evidence not supported by the provided information. \| 2) Response A delivers a detailed, structured analysis with evidence-backed findings and actionable steps, far exceeding the brief, less data‑rich overview in Response B. |
| q22 | data | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response A offers a detailed, customizable cleaning template covering duplicates, mixed dates, and multiple missing‑date strategies, making it more useful and complete. \| 2) Response A is a ready‑to‑run, fully‑specified script that directly handles duplicates, mixed dates, and missing dates with clear logic. |
| q23 | already_good | passthrough | ok -> ok | tie | yes | N (Y/N/Y) | [Position flip: run1=original, run2=improved] 1) Response A lists a broader set of critical validation and security edge cases, providing concrete fixes and code examples that better address the user’s request. \| 2) Response A directly addresses the requested email and ISO‑date validation, header handling, and file‑size limits with concise, focused fixes, matching the user’s requirement more precisely than the broader list in Response B. |
| q24 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q25 | ambiguous | clarify | needs_clarification -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=tie, run2=improved] 1) Both plans are clear, structured, and cover core interview topics, though B adds detailed resources that may not be relevant to all interview contexts. \| 2) Response A offers a detailed, structured 3‑hour study plan with specific topics, resources, and practice tasks, making it more useful, complete, and clearer than Response B. |
| q26 | ambiguous | clarify | ok -> ok | improved | no | N (Y/N/N) | Response A gives a more detailed, structured plan for troubleshooting and fixing the crash, making it more useful and complete. |
| q27 | hinglish | improve | ok -> ok | improved | no | N (N/N/N) | Response B is more comprehensive, includes error handling, best practices, and clearer step‑by‑step guidance, making it more useful for beginners. |
| q28 | hinglish | improve | ok -> ok | improved | no | N (N/N/N) | Response B offers a more comprehensive, structured plan covering image optimization, script handling, critical CSS, minification, bundling, CDN, caching, fonts, and monitoring, making it more useful and complete. |
| q29 | hindi | improve | ok -> ok | improved | no | N (Y/N/N) | Response A provides a more detailed, metric‑rich, and well‑structured cover letter, offering higher usefulness and clarity despite slightly exceeding the requested length. |
| q30 | hinglish | improve | ok -> ok | improved | no | N (N/N/N) | Response A provides a more comprehensive, evidence-based comparison and actionable guidance for the user. |
