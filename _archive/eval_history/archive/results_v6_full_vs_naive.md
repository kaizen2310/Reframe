# Reframe Head-to-Head Comparison: full vs naive

- **Judge:** `groq` (`openai/gpt-oss-120b`)
- **Seed:** `42`

| Metric | Value |
| :--- | :--- |
| Paired queries compared | 30 |
| full win rate over naive (all paired, excl. ties) | 70.0% (14 full, 6 naive, 10 ties — 20 decisive; 95% Wilson CI: 48.1%–85.5%, sign-test p=0.1153) (low confidence: <30 decisive) |
| full win rate over naive (shared ok->ok only, excl. ties) | 71.4% (10 full, 4 naive, 6 ties — 14 decisive of 20; 95% Wilson CI: 45.4%–88.3%, sign-test p=0.1796) (low confidence: <30 decisive) |
| Judge position flip rate | 30.0% (9/30 pairs) |

| ID | Category | Shared ok->ok | Winner | Flip | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | simple_factual | no | tie | no | Both responses correctly state Paris, offering equal accuracy, clarity, and usefulness. |
| q02 | simple_factual | no | naive | no | Response B gives a more accurate, detailed and context‑rich answer while remaining clear and useful. |
| q03 | simple_factual | no | full | no | Response A provides the correct answer plus additional useful context while remaining clear and accurate |
| q04 | simple_factual | no | naive | no | Response B adds practical context and examples, making it more useful while remaining accurate and clear. |
| q05 | writing | yes | tie | yes | [Position flip: run1=original, run2=improved] 1) Response A provides a more complete, clearly structured article with detailed causes, impacts, and practical solutions, staying neutral and accessible. \| 2) Response A offers clearer structure, concise bullet points, and accessible explanations that best serve a general audience while remaining accurate and comprehensive. |
| q06 | writing | yes | full | no | Response B is slightly more complete and clear, offering explicit contact details and a concise apology while covering all required information. |
| q07 | writing | yes | full | no | B adds a clear symptom‑check section and concrete, well‑structured habits, giving slightly more practical guidance for both engineers and leads. |
| q08 | writing | yes | tie | yes | [Position flip: run1=improved, run2=original] 1) Response A stays within the requested length, maintains a humble, genuine tone, thanks the mentor, and avoids unnecessary self‑promotion, making it more useful and appropriately focused. \| 2) Response A is a complete, polished LinkedIn post that meets word limit, includes thanks to Priya, and is ready to publish, making it more useful and clear than B's draft with placeholder text. |
| q09 | coding | yes | naive | no | Response B gives a more thorough explanation and handles duplicate and order considerations more explicitly, making it more useful and complete despite some subtle ordering nuances. |
| q10 | coding | yes | naive | no | Response B adds practical tips (including IP variant origin and a request model) and a clear parameter breakdown, making it marginally more useful and complete while remaining accurate and clear. |
| q11 | coding | no | tie | yes | [Position flip: run1=improved, run2=original] 1) Response A adds useful flexibility with json_agg and clarifies alternatives, offering slightly richer guidance while remaining accurate and clear. \| 2) Response A gives a direct, accurate query with array_agg for user IDs and clear explanation, matching the request more precisely than B's optional json_agg approach |
| q12 | coding | yes | full | no | Response B adds useful input validation and an optional max_delay while remaining accurate, complete, and clear |
| q13 | research | yes | naive | no | Response B adds concrete cost and emissions figures and clearer quantitative comparisons, enhancing usefulness while maintaining accuracy and completeness. |
| q14 | research | yes | full | no | Response A is more comprehensive, includes a comparison table and deeper coverage of concurrency, storage, and memory aspects while remaining clear and accurate |
| q15 | research | yes | tie | yes | [Position flip: run1=original, run2=improved] 1) Response A offers a more comprehensive, clearly organized synthesis of recent RCTs/meta‑analyses on 16:8 and 5:2 fasting, covering weight loss, metabolic effects, limitations versus calorie restriction, and safety considerations. \| 2) Response A offers a more detailed, clearly structured summary of RCT and meta‑analysis findings, weight‑loss and metabolic outcomes, and methodological limitations relevant to the user's request. |
| q16 | learning | yes | full | no | B provides a more complete, clear explanation with call‑stack details and common pitfalls, making it more useful for a beginner. |
| q17 | learning | yes | full | no | Response A gives clear analogies, accurate command steps, a comparison table, and practical safety tips, making it more useful, complete, and clear for the target learner. |
| q18 | learning | no | tie | yes | [Position flip: run1=original, run2=improved] 1) Response A offers a more thorough, structured explanation with detailed IEEE‑754 breakdown and broader practical mitigation examples, making it more useful and complete. \| 2) Response A gives clearer, more directly useful explanations and examples for both languages, includes concrete approximations and Python-specific guidance, making it more helpful for the intermediate user. |
| q19 | planning | yes | tie | yes | [Position flip: run1=original, run2=improved] 1) A gives a richer, more structured itinerary with detailed daily schedules, cost breakdowns, transport tips, and total budgeting, making it more useful and clearer. \| 2) Response A offers a more accurate, thorough itinerary with realistic cost details and extra money‑saving tips, while maintaining clear, well‑structured formatting. |
| q20 | planning | yes | full | no | Response A provides a detailed day‑by‑day plan, specific resources, practice problems, and interview strategies, making it more useful, accurate, complete, and clearer. |
| q21 | data | yes | tie | yes | [Position flip: run1=original, run2=improved] 1) Response A offers a clearer, more detailed, and directly actionable analysis of the churn spike, covering likely causes, specific mitigation steps, and monitoring plans tailored to the described SaaS context. \| 2) Response A offers a more thorough, data‑driven diagnosis with clear metrics to examine and concrete, prioritized actions, making it more useful, accurate, and complete. |
| q22 | data | yes | full | no | Response B provides a correct, ready‑to‑run script without the invalid pandas argument found in A, making it more accurate and practically useful despite being less extensive. |
| q23 | already_good | no | full | no | A gives more accurate, security‑focused edge cases (e.g., streaming file handling, encoding detection, expansion‑bomb limits, ReDoS avoidance) with clear, correct fixes, while B’s size check reads the whole file into memory and is less precise |
| q24 | already_good | no | tie | yes | [Position flip: run1=tie, run2=original] 1) Both tables meet the word limit, are accurate, clear, and equally useful \| 2) A offers slightly clearer, more precise phrasing while fully meeting length constraints. |
| q25 | ambiguous | no | full | no | Response B gives a targeted, detailed 3‑hour study plan and interview checklist directly relevant to a backend engineering interview, whereas A is generic day‑planning. |
| q26 | ambiguous | no | full | no | Response A directly addresses the MemoryError by proposing a streaming solution with ijson, providing clear, accurate, and complete code, whereas Response B merely requests more information. |
| q27 | hinglish | yes | full | no | Response A offers more robust error handling, edge‑case safeguards, and clearer step‑by‑step explanations, making it more useful and complete. |
| q28 | hinglish | yes | full | no | Response A offers a more detailed, structured, and actionable optimization plan with specific code suggestions and expected outcomes, making it more useful and complete. |
| q29 | hindi | yes | naive | no | Response A offers a more complete, well‑structured cover‑letter template with detailed placeholders and clear sections, making it more useful despite being slightly longer than the target. |
| q30 | hinglish | yes | tie | yes | [Position flip: run1=original, run2=improved] 1) Response A provides a clearer, more accurate and comprehensive comparison with specific data and practical guidance. \| 2) Response A offers a more detailed, Hindi‑language, goal‑specific comparison and actionable schedule that directly addresses the user’s habits and acidity concerns. |
