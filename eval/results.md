# Prompt Magic Evaluation Results

- **Prompt version:** `v3`
- **Generator provider:** `gemini` (`gemini-3.5-flash-lite`)
- **Answer provider:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge provider:** `groq` (`openai/gpt-oss-120b`)

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 7 |
| Head-to-head improved win rate (excl. ties) | 75.0% (3 wins, 1 losses, 0 ties) |
| Intent preservation rate | 100.0% (7/7) |
| Expected passthrough accuracy | 100.0% (2/2) |
| Ambiguous clarification trigger rate | 1/1 |

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| q09 | coding | make my python code faster | A correctly requests the missing code and offers relevant generic optimization tips, making it more useful and accurate for the vague request, whereas B assumes details and may mislead the user. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Intent | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | simple_factual | passthrough | passthrough -> passthrough | tie | yes | Passed through unchanged (simple/clear query). |
| q04 | simple_factual | passthrough | passthrough -> passthrough | tie | yes | Passed through unchanged (simple/clear query). |
| q05 | writing | improve | needs_clarification -> needs_clarification | tie | yes | Stopped at clarification gate (no sample_answers). |
| q09 | coding | improve | ok -> ok | original | yes | A correctly requests the missing code and offers relevant generic optimization tips, making it more useful and accurate for the vague request, whereas B assumes details and may mislead the user. |
| q16 | learning | improve | ok -> ok | improved | yes | Response A offers a more thorough, clear, and beginner‑friendly explanation with concrete Python examples, stack‑frame insight, and practice questions, making it more useful and complete. |
| q25 | ambiguous | clarify | needs_clarification -> ok | improved | yes | Response A offers a more detailed, actionable plan with clear timings, checklists, and specific tips, making it more useful and complete while remaining accurate and clear. |
| q27 | hinglish | improve | ok -> ok | improved | yes | Response A offers a more thorough, beginner‑friendly tutorial with detailed explanations, error handling, CSV output and best‑practice guidance, while remaining accurate. |
