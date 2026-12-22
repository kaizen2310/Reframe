# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v6` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `835b69efe23a3f7d`
- **Build prompt hash:** `8e7bab515cdda48e`
- **Answer / Judge / Intent hashes:** `e42d4947566ce4d6` / `fde7d203d57cc887` / `bbf4b3610d645332`
- **Queries hash:** `94e8ef50ac4b8f0e`
- **Merge stages:** `False`
- **Generator:** `gemini` (`gemini-4-hydrogen`)
- **Answerer:** `gemini` (`gemini-4-hydrogen`)
- **Judge:** `groq` (`openai/gpt-oss-20b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 10 |
| Head-to-head improved win rate (excl. ties) | 75.0% (6 wins, 2 losses, 2 ties — 8 decisive of 10 judged; 95% Wilson CI: 40.9%–92.9%, sign-test p=0.2891) (low confidence: <30 decisive) |
| Judge position flip rate | 20.0% (2/10 judged) |
| Intent preservation (all 3, LLM-judged) | 0.0% (0/10 judged) |
| Language & script preserved (LLM-judged) | 100.0% (10/10 judged) |
| No invented constraints (LLM-judged) | 0.0% (0/10 judged) |
| No scope expansion (LLM-judged) | 0.0% (0/10 judged) |
| Deterministic lint flags | 1/10 (script mismatch: 0, output placeholder: 1) |
| Expected passthrough accuracy | 0.0% (0/0) |
| Ambiguous clarification trigger rate | 0/0 |
| Average answer length (judged queries) | improved 3546 chars vs original 2954 chars |
| Routing mismatches | 0/10 |

## Deterministic Lint Flags

| ID | Category | Script Mismatch | Output Placeholder | Query |
| :--- | :--- | :--- | :--- | :--- |
| q05 | writing | False | True | write about climate change |

## Routing Mismatches

No routing mismatches recorded.

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| q05 | writing | write about climate change | Response A offers a more comprehensive, structured coverage of causes, observed impacts and practical solutions, including individual actions, that better meets the user’s request. |
| q07 | writing | write a blog post about remote work burnout | Response B offers a broader range of actionable habits and additional team‑lead guidance, making it more useful for the target audience. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q05 | writing | improve | ok -> ok | original | no | N (Y/N/N) | Response A offers a more comprehensive, structured coverage of causes, observed impacts and practical solutions, including individual actions, that better meets the user’s request. |
| q07 | writing | improve | ok -> ok | original | no | N (Y/N/N) | Response B offers a broader range of actionable habits and additional team‑lead guidance, making it more useful for the target audience. |
| q09 | coding | improve | ok -> ok | improved | no | N (Y/N/N) | Response A proposes a correct O(N+K) algorithm that vastly outperforms the quadratic baseline, offering far greater speed gains while preserving all behavior and order. |
| q12 | coding | improve | ok -> ok | improved | no | N (Y/N/N) | Response A provides a more complete, validated, and well-documented solution with error handling, logging, and usage example, making it more useful and clearer than Response B. |
| q13 | research | improve | ok -> ok | improved | no | N (Y/N/N) | B presents a structured, side‑by‑side comparison with accurate data for cost, timelines, reliability, emissions, and added context, making it more immediately useful. |
| q16 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | Response B offers a clearer, more structured explanation with additional pitfalls and depth, making it more comprehensive for a beginner. |
| q19 | planning | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=improved] 1) Response A provides a detailed, day‑by‑day itinerary with budget breakdowns that directly match the user’s no‑accommodation, ¥12,000/day requirement, whereas Response B includes unnecessary accommodation details and less precise daily costs. \| 2) Response A gives a more detailed, practical itinerary with clear cost breakdowns, accommodation tips, and day‑by‑day guidance that directly meets the user’s needs. |
| q21 | data | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response A provides a more comprehensive, structured analysis with detailed hypotheses, data‑driven metrics, and a clear action plan, making it more useful and complete than the shorter Response B. \| 2) Response A gives a more focused, actionable, step‑by‑step analysis with clear diagnostics and immediate actions tailored to the churn spike. |
| q27 | hinglish | improve | ok -> ok | improved | no | N (Y/N/N) | Response A offers a more comprehensive, beginner‑friendly guide with detailed explanations, error handling, and best practices, making it more useful and complete. |
| q29 | hindi | improve | ok -> ok | improved | no | N (Y/N/N) | Response A provides a more detailed, structured, and compelling cover letter with specific achievements and stronger emphasis on storytelling and collaboration. |
