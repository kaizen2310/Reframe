# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v8` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `ef79b34f1e5b95ac`
- **Build prompt hash:** `fb553c52cb1aa63d`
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
| Head-to-head improved win rate (excl. ties) | 77.8% (14 wins, 4 losses, 4 ties — 18 decisive of 22 judged; 95% Wilson CI: 54.8%–91.0%, sign-test p=0.0309) (low confidence: <30 decisive) |
| Judge position flip rate | 18.2% (4/22 judged) |
| Intent preservation (all 3, LLM-judged) | 54.5% (12/22 judged) |
| Language & script preserved (LLM-judged) | 95.5% (21/22 judged) |
| No invented constraints (LLM-judged) | 54.5% (12/22 judged) |
| No scope expansion (LLM-judged) | 90.9% (20/22 judged) |
| Deterministic lint flags | 0/22 (script mismatch: 0, output placeholder: 0) |
| Expected passthrough accuracy | 100.0% (2/2) |
| Ambiguous clarification trigger rate | 0/0 |
| Average answer length (judged queries) | improved 2892 chars vs original 2058 chars |
| Win rate on >25% longer improved answers | 90.0% (9W/1L/2T — 10 decisive of 12) |
| Win rate on length-matched answers (0.8x–1.25x) | 62.5% (5W/3L/2T — 8 decisive of 10) |
| Routing mismatches | 0/24 |

## Deterministic Lint Flags

No deterministic lint flags recorded.

## Routing Mismatches

No routing mismatches recorded.

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| e04 | writing | write a short README intro for my CLI tool | Response B provides a clearer, more complete intro with installation and usage examples, making it more useful to developers. |
| e07 | coding | write a python function to group anagrams | A provides a correct, simple solution that fully meets the case‑insensitive, whitespace‑ignoring, order‑preserving requirements without the inaccurate alphabet‑only hashing used in B. |
| e09 | coding | write a regex to extract urls from markdown text | Response A offers a correct, comprehensive regex and clear Python example that accurately captures both markdown links and bare URLs while handling trailing punctuation |
| e16 | planning | plan a weekend trip to Jaipur from Delhi | Response A gives a detailed, budget‑aligned itinerary with clear timings, specific transport options and a per‑person cost breakdown, while B is less precise and contains some inaccuracies. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| e01 | writing | improve | ok -> ok | tie | yes | N (Y/N/Y) | [Position flip: run1=tie, run2=original] 1) Both responses are equally concise, clear, and well‑targeted, offering a similar soft CTA and relevant credentials. \| 2) B offers a clearer, concise CTA and slightly more focused wording while meeting all length and tone requirements. |
| e02 | writing | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=original] 1) Response A is more complete and user‑friendly with clear headings, contact info, and upbeat tone while still staying concise. \| 2) A delivers a concise, upbeat release note that clearly covers all highlights, matching the user’s request for brevity while remaining fully useful and clear. |
| e03 | writing | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A offers a slightly more polished, comprehensive template with clearer formal tone and richer detail, making it marginally more useful and complete. |
| e04 | writing | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response B provides a clearer, more complete intro with installation and usage examples, making it more useful to developers. |
| e05 | coding | improve | ok -> ok | improved | no | N (Y/N/Y) | Response B adds type‑checking and broader edge‑case examples, making it slightly more complete and useful while remaining accurate and clear. |
| e06 | coding | improve | ok -> ok | tie | yes | N (Y/N/Y) | [Position flip: run1=tie, run2=original] 1) Both answers provide correct, clear, and complete PostgreSQL queries with helpful explanations, offering equivalent usefulness and accuracy. \| 2) Response B gives a precise, index‑friendly date range (including an upper bound) and a concise, correct query, making it more accurate and useful while remaining clear. |
| e07 | coding | improve | ok -> ok | original | no | N (Y/N/N) | A provides a correct, simple solution that fully meets the case‑insensitive, whitespace‑ignoring, order‑preserving requirements without the inaccurate alphabet‑only hashing used in B. |
| e08 | coding | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A gives a fuller, clearer implementation with complete example code, custom handler and detailed explanation, making it more useful and comprehensive while remaining accurate. |
| e09 | coding | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response A offers a correct, comprehensive regex and clear Python example that accurately captures both markdown links and bare URLs while handling trailing punctuation |
| e10 | research | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B offers a more comprehensive, structured comparison across multiple criteria and clearer justification for its recommendation, enhancing usefulness and completeness. |
| e11 | research | improve | ok -> ok | improved | no | Y (Y/Y/Y) | A gives a more thorough, well‑structured comparison—including a side‑by‑side table and deeper discussion of caching, offline handling, and team overhead—making it more useful and complete while remaining accurate and clear. |
| e12 | research | improve | ok -> ok | improved | no | N (Y/N/N) | Response A offers a more comprehensive, detailed, and actionable evidence‑based guide while maintaining clarity and accuracy. |
| e13 | learning | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A offers a richer, clearer explanation with analogies, detailed concepts, runnable code, and common pitfalls, making it more useful and complete for the learner. |
| e14 | learning | improve | ok -> ok | improved | no | N (Y/N/Y) | Provides a clear analogy, explains HTTPS handshake, and adds useful, accurate extra context about RSA and common pitfalls without overwhelming technical detail |
| e15 | learning | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B offers a more thorough, structured explanation with analysis rules and pitfalls, giving greater depth and practical guidance while remaining accurate and clear. |
| e16 | planning | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response A gives a detailed, budget‑aligned itinerary with clear timings, specific transport options and a per‑person cost breakdown, while B is less precise and contains some inaccuracies. |
| e17 | analysis | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A offers a more thorough, structured comparison with detailed specs, upgrade advice, and alternative hybrid options, making it more useful and complete. |
| e18 | data | improve | ok -> ok | improved | no | N (Y/N/Y) | Response A is more comprehensive, provides more accurate sample‑size calculations and duration, and includes detailed rollout, risk mitigation, and post‑test analysis guidance. |
| e19 | hinglish | improve | ok -> ok | improved | no | N (Y/N/Y) | Response A provides a more thorough, well‑structured explanation with analogies, detailed comparisons, a table and practical tips, making it clearer and more useful for the beginner. |
| e20 | hinglish | improve | ok -> ok | improved | no | N (N/N/Y) | Response A offers a more detailed, actionable, and comprehensive guide covering structure, content, ATS tips, common mistakes, and recruiter advice, making it more useful and clearer for the user. |
| e21 | hindi | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) Response A offers a more complete, well‑structured formal Hindi email template with all required placeholders and courteous elements, making it slightly more useful and clear. \| 2) Response A is clearer, more complete and free of typographical errors, making it more useful and accurate for the user’s request |
| e22 | hindi | improve | ok -> ok | improved | no | N (Y/N/Y) | Response A offers a clearer, more comprehensive step‑by‑step plan with concrete numbers, budgeting tips, emergency‑fund target, auto‑debit setup, and common pitfalls, making it more useful and complete. |
| e23 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| e24 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
