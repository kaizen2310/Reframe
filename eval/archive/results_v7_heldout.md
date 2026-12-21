# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v7` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `bf78e0c196a353ca`
- **Build prompt hash:** `91b71afb98a6c99a`
- **Answer / Judge / Intent hashes:** `e42d4947566ce4d6` / `fde7d203d57cc887` / `60733cd321e9e991`
- **Queries hash:** `a2baa7d4c0462a11`
- **Merge stages:** `False`
- **Generator:** `gemini` (`gemini-3.5-flash-lite`)
- **Answerer:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge:** `groq` (`openai/gpt-oss-20b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 12 |
| Head-to-head improved win rate (excl. ties) | 71.4% (5 wins, 2 losses, 3 ties — 7 decisive of 10 judged; 95% Wilson CI: 35.9%–91.8%, sign-test p=0.4531) (low confidence: <30 decisive) |
| Judge position flip rate | 30.0% (3/10 judged) |
| Intent preservation (all 3, LLM-judged) | 60.0% (6/10 judged) |
| Language & script preserved (LLM-judged) | 90.0% (9/10 judged) |
| No invented constraints (LLM-judged) | 60.0% (6/10 judged) |
| No scope expansion (LLM-judged) | 100.0% (10/10 judged) |
| Deterministic lint flags | 0/10 (script mismatch: 0, output placeholder: 0) |
| Expected passthrough accuracy | 100.0% (2/2) |
| Ambiguous clarification trigger rate | 0/0 |
| Average answer length (judged queries) | improved 3100 chars vs original 2040 chars |
| Routing mismatches | 0/12 |

## Deterministic Lint Flags

No deterministic lint flags recorded.

## Routing Mismatches

No routing mismatches recorded.

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| h01 | writing | write a cover letter for a junior backend developer role | Response A better links logistics challenges and provides more specific context relevant to the startup. |
| h03 | coding | write a python function to validate an indian phone number | Response B precisely meets the minimal requirement with a simple, correct regex and clear code, while Response A adds unnecessary complexity and inconsistencies. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| h01 | writing | improve | ok -> ok | original | no | N (Y/N/Y) | Response A better links logistics challenges and provides more specific context relevant to the startup. |
| h02 | writing | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A is slightly more complete, includes legal entitlement and health concern, making it a bit more helpful and precise. |
| h03 | coding | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response B precisely meets the minimal requirement with a simple, correct regex and clear code, while Response A adds unnecessary complexity and inconsistencies. |
| h04 | coding | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=original] 1) Response A provides a more complete and clear solution with detailed diagnosis, code, and instructions for profiling, making it more useful than B. \| 2) Response A offers a concise, minimal‑change solution that directly addresses the issue with clear, actionable code, whereas Response B is more verbose and adds extra steps that may be unnecessary for the user’s needs. |
| h05 | research | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) Response A concisely summarizes relevant UK and US pilot studies, productivity and burnout outcomes, directly addressing the user’s request. \| 2) Response A offers a more comprehensive, structured analysis of the 2022–2025 UK and US pilot studies, covering productivity, burnout, and operational insights, thereby providing greater usefulness and clarity. |
| h06 | learning | improve | ok -> ok | improved | no | N (Y/N/Y) | Response B gives a more thorough, structured explanation with deeper insights into B‑trees and index trade‑offs. |
| h07 | planning | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B offers a more comprehensive, budget‑grounded plan with detailed grocery lists, meal schedules, and storage instructions, making it more useful and complete for the user. |
| h08 | data | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=original] 1) Response A offers a more comprehensive, step‑by‑step solution with multiple methods, clear code, and practical treatment guidance, making it more useful and complete for the user’s needs. \| 2) Response A gives a focused, robust, seasonality-aware approach with clear code and handling for calendar effects, better suited to the user’s needs. |
| h09 | hinglish | improve | ok -> ok | improved | no | N (N/N/Y) | Response A is more thorough, provides sample data, outputs, and MySQL-specific tips, making it far more helpful for a beginner. |
| h10 | hindi | improve | ok -> ok | improved | no | N (Y/N/Y) | Response A delivers a clearer, humor‑rich message within the requested 3‑4 lines, directly addressing the friend’s age and college ties. |
| h11 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| h12 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
