# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v7` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `bf78e0c196a353ca`
- **Build prompt hash:** `91b71afb98a6c99a`
- **Answer / Judge / Intent hashes:** `e42d4947566ce4d6` / `fde7d203d57cc887` / `60733cd321e9e991`
- **Queries hash:** `94e8ef50ac4b8f0e`
- **Merge stages:** `False`
- **Generator:** `gemini` (`gemini-3.5-flash-lite`)
- **Answerer:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge:** `groq` (`qwen/qwen3.8-27b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 30 |
| Head-to-head improved win rate (excl. ties) | 76.5% (13 wins, 4 losses, 7 ties — 17 decisive of 24 judged; 95% Wilson CI: 52.7%–90.4%, sign-test p=0.0490) (low confidence: <30 decisive) |
| Judge position flip rate | 29.2% (7/24 judged) |
| Intent preservation (all 3, LLM-judged) | 91.7% (22/24 judged) |
| Language & script preserved (LLM-judged) | 100.0% (24/24 judged) |
| No invented constraints (LLM-judged) | 95.8% (23/24 judged) |
| No scope expansion (LLM-judged) | 91.7% (22/24 judged) |
| Deterministic lint flags | 0/24 (script mismatch: 0, output placeholder: 0) |
| Expected passthrough accuracy | 100.0% (6/6) |
| Ambiguous clarification trigger rate | 2/2 |
| Average answer length (judged queries) | improved 3529 chars vs original 2416 chars |
| Routing mismatches | 0/30 |

## Deterministic Lint Flags

No deterministic lint flags recorded.

## Routing Mismatches

No routing mismatches recorded.

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| q05 | writing | write about climate change | Response A follows the requested tone (neutral, accessible) and structure (causes, impacts, solutions) more closely, whereas Response B includes a 'Scientific Evidence' section not requested and uses a slightly more technical/academic tone in places (e.g., discussing infrared radiation and paleoclimate data). |
| q08 | writing | linkedin post about finishing my first software engineering internship | Response B is more polished and self-contained; it uses natural student phrasing and detailed, specific praise for the mentor, avoiding the awkward bracketed options and slightly clichéd open of Response A. |
| q09 | coding | make my python code faster | Response A provides a correct algorithm that preserves the exact behavior of the original code (including handling of duplicates and total pair count), whereas Response B incorrectly claims to preserve behavior while actually implementing a 'unique pairs' algorithm that returns only unique combinations rather than all index pairs, thus failing the strict requirement to preserve exact behavior. |
| q29 | hindi | डेटा एनालिस्ट की नौकरी के लिए एक अच्छी सी कवर लेटर लिखने में मदद करो | Response B maintains a professional tone suitable for a job application, whereas Response A contains a crude and unprofessional interjection ('मैंने न numpy जैसी...) which makes it unsuitable for a formal cover letter. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q02 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q03 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q04 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q05 | writing | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response A follows the requested tone (neutral, accessible) and structure (causes, impacts, solutions) more closely, whereas Response B includes a 'Scientific Evidence' section not requested and uses a slightly more technical/academic tone in places (e.g., discussing infrared radiation and paleoclimate data). |
| q06 | writing | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=original] 1) Response A includes the specific 4-day delay detail mentioned in the user prompt, whereas Response B omits it. \| 2) Response A uses a more modern and engaging subject line, while both responses successfully include all required details (name, order, delay reason, ETA, and discount code). |
| q07 | writing | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=original] 1) Response A is slightly more aligned with the specific audience and tone, using less hyperbolic metaphors than Response B and providing a clear section on 'warning signs' which aids the empathetic/prescriptive nature of the prompt, while maintaining excellent structure and practical advice. \| 2) Response A is slightly more tailored to the specific audience, offering deeper insights into the 'mid-career' dynamic (e.g., buffering chaos, the burden of reliability) and including a highly practical mental model ('Rule of Replacement') for boundary setting, whereas Response B is good but slightly more generic. |
| q08 | writing | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response B is more polished and self-contained; it uses natural student phrasing and detailed, specific praise for the mentor, avoiding the awkward bracketed options and slightly clichéd open of Response A. |
| q09 | coding | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response A provides a correct algorithm that preserves the exact behavior of the original code (including handling of duplicates and total pair count), whereas Response B incorrectly claims to preserve behavior while actually implementing a 'unique pairs' algorithm that returns only unique combinations rather than all index pairs, thus failing the strict requirement to preserve exact behavior. |
| q10 | coding | improve | ok -> ok | improved | no | N (Y/Y/N) | Response B provides a more accurate and tailored solution, specifically noting that `allow_credentials` should be `False` for token-based auth (unlike Response A which suggests `True` potentially without explanation regarding the wildcard conflict or necessity) and explicitly lists required headers instead of relying on wildcards which can have edge case issues. |
| q11 | coding | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B is better because it correctly identifies the charlie@example.com row as a single element (not a duplicate) in its example output, whereas Response A's example is less detailed and Response B includes a useful performance tip for PostgreSQL 16. |
| q12 | coding | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A provides a fully functional runnable example with proper validation and logging, making it more useful and clear despite being longer; Response B fails to actually implement the function body for the example or show how to define a function that uses the decorator, referencing `maybe_fail()` without definition. |
| q13 | research | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A provides a more comprehensive analysis with a summary table, detailed metrics (CapEx, O&M, specific LCOE ranges including storage), and a clearer structure that aligns well with the request for a pro/con comparison across specific technical dimensions. |
| q14 | research | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=original] 1) Response A provides a clearer, feature-by-feature comparison structure with a table that is easy to read, and offers a more precise architectural explanation of why DuckDB outperforms SQLite for the specific aggregation-heavy use case. \| 2) Response A provides a more practical and accurate assessment, specifically regarding DuckDB's native CSV querying capabilities (which Response B incorrectly implies requires zero-copy Arrow integration) and the real-world performance of point lookups, whereas Response B over-emphasizes theoretical architectural differences that are less relevant to the user's specific 'occasional' lookup needs. |
| q15 | research | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A provides a more comprehensive and clinically responsible answer by including specific contraindications and safety risks (e.g., diabetes, pregnancy, eating disorders), which is crucial health information, while accurately addressing the effectiveness and limitations as requested. |
| q16 | learning | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) Response A is better tailored to the specific user constraint (beginner with basic loops) by explicitly comparing the recursive solution to a loop-based solution for the same task, whereas Response B uses a factorial example that does not leverage the user's existing loop knowledge as effectively. \| 2) Response A is more complete for a beginner, using the classic factorial example to clearly demonstrate how return values propagate up the call stack (summing results), whereas Response B's countdown example only shows side effects (printing) and doesn't fully illustrate the return mechanism. |
| q17 | learning | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A provides ASCII visual diagrams that are essential for understanding the structural difference between merge and rebase, effectively lowering the jargon barrier for the specified learner level. |
| q18 | learning | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A is superior because it includes a step-by-step conversion of 0.1 to binary, directly applying the user's existing binary knowledge to illustrate why the representation is inexact, whereas Response B skips this derivation. |
| q19 | planning | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B is more realistic regarding daily logistics; Response A suggests an impossible travel timeline for Day 3 (visiting the Imperial Palace, grazing in Nishiki Market, and hiking Fushimi Inari in one afternoon), whereas Response B groups locations geographically and provides a more accurate and helpful budget breakdown. |
| q20 | planning | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response B correctly interprets the user's '3 hours/weekend' as a weekly total (10.5h/week), whereas Response A incorrectly assumes it is 3 hours per day (13.5h/week). Response B also provides a structured interview framework and resource list, making it more practical. \| 2) Response B is superior because it correctly calculates the weekly time commit (13.5 hours) and distributes specific topics across all weekend days with time budgets, whereas Response A leaves the weekend with only two days scheduled despite the user offering a 3-hour daily weekend schedule. |
| q21 | data | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A provides a more rigorous, data-driven diagnostic framework (cohort analysis, specific hypothesis testing, and usage drop-off mapping) that is better suited for a B2B SaaS user to uncover the root cause, whereas Response B relies on fewer, more speculative assumptions. |
| q22 | data | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B provides a more robust and production-ready solution, specifically handling mixed date formats with `format='mixed'` (which is critical for the user's specific data), incorporating business-logic deduplication based on `order_id` (more reliable than full-row duplicates for e-commerce), and using safer data ingestion parameters. |
| q23 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q24 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q25 | ambiguous | clarify | needs_clarification -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) Response A allocates significantly more time (45 mins) to algorithm patterns and explicitly encourages 'mock coding out loud,' which is a critical component of a backend engineering interview, whereas Response B only dedicates 30 minutes to coding/behavioral mix. \| 2) Response A provides a more comprehensive resource by including a specific last-minute concept cheat sheet (CAP theorem, HTTP codes) and a detailed morning readiness checklist, making it more actionable and complete for the user's specific constraints. |
| q26 | ambiguous | clarify | needs_clarification -> ok | improved | no | Y (Y/Y/Y) | Response A is more complete and robust, including a proper CLI structure with argparse, logging, error handling, and instructions for both JSON Lines and streaming arrays, whereas Response B is a minimal snippet without proper CLI argument handling. |
| q27 | hinglish | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B is better for beginners because it includes essential error handling (try-except), timeouts, and safe navigation checks that prevent the script from crashing, along with a pedagogical step on inspecting HTML structure. |
| q28 | hinglish | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B provides a more comprehensive and technically superior strategy by including critical metrics (LCP/CLS), specific HTML implementation details (preload, srcset), and server-side optimizations (compression/caching), whereas Response A misses key steps like responsiveness and compression which are essential for a complete fix. |
| q29 | hindi | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response B maintains a professional tone suitable for a job application, whereas Response A contains a crude and unprofessional interjection ('मैंने न numpy जैसी...) which makes it unsuitable for a formal cover letter. |
| q30 | hinglish | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) Response B provides a clearer and more direct recommendation (Green Tea or mild Chai over Coffee) specifically tailored to the user's acidity issue, whereas Response A is slightly more hesitant and suggests black tea which can still cause acidity if not managed carefully. \| 2) Response B provides a more balanced and comprehensive analysis, including the benefits and specific tips (like adding milk to coffee to reduce acid impact) which are valuable for a user deciding between the two, whereas Response A is slightly more dismissive of coffee without explaining mitigation strategies. |
