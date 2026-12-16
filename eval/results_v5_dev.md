# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v5` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `a013c549c468cd1b`
- **Build prompt hash:** `0319dffbb7cf5f5a`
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
| Head-to-head improved win rate (excl. ties) | 83.3% (10 wins, 2 losses, 10 ties — 12 decisive of 22 judged; 95% Wilson CI: 55.2%–95.3%, sign-test p=0.0386) (low confidence: <30 decisive) |
| Judge position flip rate | 45.5% (10/22 judged) |
| Intent preservation (all 3, LLM-judged) | 4.5% (1/22 judged) |
| Language & script preserved (LLM-judged) | 86.4% (19/22 judged) |
| No invented constraints (LLM-judged) | 18.2% (4/22 judged) |
| No scope expansion (LLM-judged) | 4.5% (1/22 judged) |
| Deterministic lint flags | 3/22 (script mismatch: 1, output placeholder: 3) |
| Expected passthrough accuracy | 83.3% (5/6) |
| Ambiguous clarification trigger rate | 2/2 |
| Average answer length (judged queries) | improved 3479 chars vs original 2552 chars |
| Routing mismatches | 4/30 |

## Deterministic Lint Flags

| ID | Category | Script Mismatch | Output Placeholder | Query |
| :--- | :--- | :--- | :--- | :--- |
| q06 | writing | False | True | draft an email apologizing to a customer for a delayed shipment |
| q08 | writing | False | True | linkedin post about finishing my first software engineering internship |
| q29 | hindi | True | True | डेटा एनालिस्ट की नौकरी के लिए एक अच्छी सी कवर लेटर लिखने में मदद करो |

## Routing Mismatches

| ID | Category | Expected | Actual | Query | Issue |
| :--- | :--- | :--- | :--- | :--- | :--- |
| q10 | coding | improve | passthrough -> passthrough | how do i fix cors error in fastapi | Expected improve (ok) on initial pass, got passthrough |
| q11 | coding | improve | passthrough -> passthrough | write a sql query to find duplicate user emails | Expected improve (ok) on initial pass, got passthrough |
| q18 | learning | improve | passthrough -> passthrough | why does 0.1 + 0.2 not equal 0.3 in javascript and python | Expected improve (ok) on initial pass, got passthrough |
| q23 | already_good | passthrough | ok -> ok | Act as a senior backend engineer. Review a FastAPI endpoint that accep | Expected passthrough, got ok |

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| q08 | writing | linkedin post about finishing my first software engineering internship | Response B delivers a ready-to-use, concise LinkedIn post that meets all user specifications, whereas A leaves placeholders and is incomplete. |
| q23 | already_good | Act as a senior backend engineer. Review a FastAPI endpoint that accepts a CSV upload (max | Response A offers more accurate, comprehensive, and clearly explained edge cases with practical code fixes, covering key security and validation concerns like memory limits, encoding, row caps, and safe email handling. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q02 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q03 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q04 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q05 | writing | improve | ok -> ok | improved | no | N (Y/N/N) | Response B offers a clearer, well‑structured layout with a helpful table, distinct observed vs. projected facts, and concise actionable steps, making it more useful and accessible. |
| q06 | writing | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response A is more complete and professional, adding contact details and clearer instructions while covering all required points. \| 2) Response A is clearer and more ready-to-send, with concise wording and all required details without unnecessary placeholders. |
| q07 | writing | improve | ok -> ok | tie | yes | N (Y/Y/N) | [Position flip: run1=improved, run2=original] 1) Response A provides a more structured, comprehensive blog post with clear sections, concrete boundary‑setting habits for both engineers and leads, and a stronger empathetic, practical tone that aligns closely with the request. \| 2) Response A delivers an empathetic, narrative tone with concrete, well‑structured habits that directly address the target audience, making it more useful and aligned with the request. |
| q08 | writing | improve | ok -> ok | original | no | N (Y/N/N) | Response B delivers a ready-to-use, concise LinkedIn post that meets all user specifications, whereas A leaves placeholders and is incomplete. |
| q09 | coding | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=tie] 1) Response A offers a more complete, correct counting of all duplicate pair combinations despite minor ordering concerns, making it more accurate and useful. \| 2) both answers propose faster hash‑based solutions but each misrepresents the original pair‑generation semantics, so neither is fully accurate or useful |
| q10 | coding | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q11 | coding | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q12 | coding | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=improved] 1) A directly satisfies the requested configurable max_attempts and exception tuple with concise, correct code and clear explanation, making it more immediately useful \| 2) Response A gives a fuller, well‑documented, configurable decorator with clear usage example and explanations, making it more useful, accurate, and complete than B |
| q13 | research | improve | ok -> ok | improved | no | N (Y/N/N) | B offers a clearer, table‑driven comparison with more precise cost and CapEx ranges and comprehensive coverage of policy, scalability, and technical factors, making it more useful and accurate. |
| q14 | research | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response A offers a richer, well‑structured comparison with tables, trade‑off analysis, and clear decision criteria, making it more useful and complete. \| 2) Response A gives a concise, directly actionable comparison and clear recommendation tailored to the user's workload, making it more immediately useful while remaining accurate and well‑structured. |
| q15 | research | improve | ok -> ok | improved | no | N (Y/N/N) | Response A offers a more comprehensive, clearly organized overview—including detailed efficacy data, metabolic effects, risk considerations, and a comparison table—while remaining accurate and well‑grounded, making it more useful and complete for the user. |
| q16 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | Response A offers a clearer, more thorough explanation with analogies, detailed call‑stack discussion, step‑by‑step code trace and common pitfalls, making it more useful for a beginner. |
| q17 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | Response A gives clear analogies, visual diagrams, step‑by‑step commands, safe‑use guidelines and self‑check questions, making it more useful, accurate, and complete for the target learner. |
| q18 | learning | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q19 | planning | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) Response A gives a detailed, day‑by‑day itinerary with specific cheap ramen and street‑food options, clear timing, and practical budget tips that directly match the solo traveler’s interests \| 2) Response A provides a more complete, clearly organized itinerary with accommodation tips, detailed budget breakdowns and timed activities, offering greater usefulness despite a few minor inaccuracies |
| q20 | planning | improve | ok -> ok | improved | no | N (Y/N/N) | Response A provides a correct, well‑structured 4‑week plan that aligns with the user's available hours and includes clear milestones and resources, while B miscalculates the weekend time. |
| q21 | data | improve | ok -> ok | improved | no | N (Y/N/N) | Response A offers a more thorough, structured diagnostic framework and concrete mitigation steps, making it more useful, accurate, and complete. |
| q22 | data | improve | ok -> ok | tie | yes | N (Y/Y/N) | [Position flip: run1=original, run2=improved] 1) Response A provides correct, focused code and clear steps without introducing inaccurate Pandas arguments, making it more accurate and reliable. \| 2) Response A offers a more thorough, production‑ready pipeline with dtype handling, business‑logic deduplication, timezone fixes, and validation checks, making it more useful and complete. |
| q23 | already_good | passthrough | ok -> ok | original | no | N (Y/N/N) | Response A offers more accurate, comprehensive, and clearly explained edge cases with practical code fixes, covering key security and validation concerns like memory limits, encoding, row caps, and safe email handling. |
| q24 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q25 | ambiguous | clarify | needs_clarification -> ok | tie | yes | N (Y/Y/N) | [Position flip: run1=improved, run2=original] 1) A offers a more detailed, structured, and comprehensive 3‑hour plan with specific topics, examples, and actionable tips, making it more useful and clearer for the interview preparation. \| 2) Response A offers a clear, well‑structured three‑hour plan plus concrete behavioral prep and sleep advice, giving the user a more complete and immediately actionable roadmap. |
| q26 | ambiguous | clarify | needs_clarification -> ok | improved | no | N (Y/N/N) | Response B offers a more complete, production‑ready solution with detailed error handling, CLI usage, and clear sections while remaining accurate and clear. |
| q27 | hinglish | improve | ok -> ok | improved | no | N (Y/N/N) | Provides fuller explanations, error handling, and best‑practice guidance while remaining accurate and clear. |
| q28 | hinglish | improve | ok -> ok | improved | no | N (N/N/N) | Response A offers a more comprehensive, detailed, and actionable guide with diagnostics, metrics, and advanced optimizations, making it more useful and complete. |
| q29 | hindi | improve | ok -> ok | tie | yes | N (N/N/N) | [Position flip: run1=original, run2=improved] 1) Response A provides a concise, well‑structured Hindi cover letter that fits the 250‑word limit and required details, whereas B adds extra mixed‑language content and tips that exceed the request. \| 2) A offers a complete draft with subject line and practical tailoring tips, giving clearer and more useful guidance for the requested cover letter |
| q30 | hinglish | improve | ok -> ok | tie | yes | N (N/N/N) | [Position flip: run1=original, run2=improved] 1) Provides a concise, Hindi‑language answer directly addressing the user’s acidity concerns and cup habit, making it more immediately useful despite being less detailed than B \| 2) Response A offers a more comprehensive, accurate, and clearly structured comparison with actionable recommendations, whereas B is shorter and less detailed. |
