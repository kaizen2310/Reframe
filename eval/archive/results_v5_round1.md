# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v5`
- **Analyze prompt hash:** `a013c549c468cd1b`
- **Build prompt hash:** `0319dffbb7cf5f5a`
- **Merge stages:** `False`
- **Generator:** `gemini` (`gemini-3.5-flash-lite`)
- **Answerer:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge:** `groq` (`openai/gpt-oss-120b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 30 |
| Head-to-head improved win rate (excl. ties) | 68.2% (15 wins, 7 losses, 0 ties — 22 decisive of 22 judged) |
| Intent preservation rate (LLM-judged only) | 95.5% (21/22 judged) |
| Expected passthrough accuracy | 83.3% (5/6) |
| Ambiguous clarification trigger rate | 2/2 |
| Average answer length (judged queries) | improved 4800 chars vs original 3437 chars |
| Routing mismatches | 4/30 |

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
| q06 | writing | draft an email apologizing to a customer for a delayed shipment | Response A is clearer and more accurate, avoiding unnecessary placeholders while fully covering the required details. |
| q08 | writing | linkedin post about finishing my first software engineering internship | B offers a polished, ready-to-use post without placeholders, making it more immediately useful and clear. |
| q09 | coding | make my python code faster | Response B gives a correct O(n) solution that fully preserves duplicate pairings and order, while A’s code mishandles duplicates and is less accurate |
| q13 | research | what are the pros and cons of nuclear energy vs solar right now | Response A offers richer, more nuanced coverage of cost, timelines, reliability, storage, and emissions with concrete recent examples and policy context, making it more useful and complete while remaining accurate and clear. |
| q23 | already_good | Act as a senior backend engineer. Review a FastAPI endpoint that accepts a CSV upload (max | B offers a clearer, more comprehensive set of edge cases including header validation and ReDoS, with practical fixes |
| q26 | ambiguous | fix my code it keeps crashing | A gives clear, concise solutions for both array and JSON‑lines formats, making it more immediately useful and easier to follow, while still being accurate. |
| q29 | hindi | डेटा एनालिस्ट की नौकरी के लिए एक अच्छी सी कवर लेटर लिखने में मदद करो | Provides a concise, fully Hindi cover letter that matches the requested length and includes all required details without extra unrelated sections. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Intent | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q02 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q03 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q04 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q05 | writing | improve | ok -> ok | improved | yes | Response B offers a more complete, well-structured overview with clear definitions, a helpful table, and broader actionable guidance, enhancing usefulness and clarity. |
| q06 | writing | improve | ok -> ok | original | yes | Response A is clearer and more accurate, avoiding unnecessary placeholders while fully covering the required details. |
| q07 | writing | improve | ok -> ok | improved | yes | Response A offers a more comprehensive, well‑structured set of concrete, audience‑specific habits and leadership guidance, making it more useful and complete while maintaining clear, accurate advice. |
| q08 | writing | improve | ok -> ok | original | yes | B offers a polished, ready-to-use post without placeholders, making it more immediately useful and clear. |
| q09 | coding | improve | ok -> ok | original | yes | Response B gives a correct O(n) solution that fully preserves duplicate pairings and order, while A’s code mishandles duplicates and is less accurate |
| q10 | coding | improve | passthrough -> passthrough | tie | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q11 | coding | improve | passthrough -> passthrough | tie | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q12 | coding | improve | ok -> ok | improved | yes | A offers a more complete, well‑explained decorator with examples, configurable jitter, clear documentation, and preserves metadata, making it more useful and clearer than B |
| q13 | research | improve | ok -> ok | original | yes | Response A offers richer, more nuanced coverage of cost, timelines, reliability, storage, and emissions with concrete recent examples and policy context, making it more useful and complete while remaining accurate and clear. |
| q14 | research | improve | ok -> ok | improved | yes | Response B offers a more thorough, well-structured comparison—including a detailed table, architectural insights, and clear decision criteria—making it more useful and complete while remaining accurate. |
| q15 | research | improve | ok -> ok | improved | yes | Response B is more comprehensive, adding safety considerations, a clear comparison table, and nuanced discussion of autophagy and contraindications while maintaining accuracy and clarity. |
| q16 | learning | improve | ok -> ok | improved | yes | Response A gives a clearer, more complete beginner-friendly explanation with analogies, call‑stack details, pitfalls and self‑check questions, making it more useful while remaining accurate. |
| q17 | learning | improve | ok -> ok | improved | yes | A gives clearer analogies, visual commit diagrams, detailed step‑by‑step guidance and safety rules, making it more useful, accurate, and complete for the learner. |
| q18 | learning | improve | passthrough -> passthrough | tie | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q19 | planning | improve | ok -> ok | improved | yes | Response A offers a more thorough, organized plan with accommodation tips, transport strategy, detailed daily schedules, cost breakdowns, and practical saving advice, making it more useful and clearer. |
| q20 | planning | improve | ok -> ok | improved | yes | Response A correctly aligns with the user’s available time, offers a clear weekly/tabled structure, and provides precise, actionable resources, whereas B miscalculates the weekend hours and thus is less accurate. |
| q21 | data | improve | ok -> ok | improved | yes | Response B offers a more systematic checklist, diagnostic matrix, and detailed short‑ and long‑term actions, making it more comprehensive and clearer for the user. |
| q22 | data | improve | ok -> ok | improved | yes | Response A is more comprehensive, clearer, and provides robust handling (dtype control, numeric conversion, email cleanup, validation) despite minor inaccuracies, making it more useful. |
| q23 | already_good | passthrough | ok -> ok | original | yes | B offers a clearer, more comprehensive set of edge cases including header validation and ReDoS, with practical fixes |
| q24 | already_good | passthrough | passthrough -> passthrough | tie | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q25 | ambiguous | clarify | needs_clarification -> ok | improved | yes | Response A offers a more detailed, structured, and actionable 3‑hour plan with clear timings, specific topics, and practical tips, making it more useful and complete. |
| q26 | ambiguous | clarify | needs_clarification -> ok | original | yes | A gives clear, concise solutions for both array and JSON‑lines formats, making it more immediately useful and easier to follow, while still being accurate. |
| q27 | hinglish | improve | ok -> ok | improved | yes | Response B adds error handling, best‑practice tips, and self‑check questions, making it more complete and useful while remaining accurate and clear. |
| q28 | hinglish | improve | ok -> ok | improved | yes | Response B offers a more thorough, structured guide with diagnostics, metrics, and additional optimizations, making it more useful and complete while remaining accurate and clear. |
| q29 | hindi | improve | ok -> ok | original | yes | Provides a concise, fully Hindi cover letter that matches the requested length and includes all required details without extra unrelated sections. |
| q30 | hinglish | improve | ok -> ok | improved | no | Response A provides a more thorough, accurate, and clearly organized comparison with specific actionable guidance, making it more useful and complete for the user’s situation. |
