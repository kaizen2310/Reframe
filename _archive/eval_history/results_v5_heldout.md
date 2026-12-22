# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v5` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `a013c549c468cd1b`
- **Build prompt hash:** `0319dffbb7cf5f5a`
- **Answer / Judge / Intent hashes:** `e42d4947566ce4d6` / `fde7d203d57cc887` / `bbf4b3610d645332`
- **Queries hash:** `a2baa7d4c0462a11`
- **Merge stages:** `False`
- **Generator:** `gemini` (`gemini-3.5-flash-lite`)
- **Answerer:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge:** `groq` (`openai/gpt-oss-120b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 12 |
| Head-to-head improved win rate (excl. ties) | 100.0% (5 wins, 0 losses, 3 ties — 5 decisive of 8 judged; 95% Wilson CI: 56.6%–100.0%, sign-test p=0.0625) (low confidence: <30 decisive) |
| Judge position flip rate | 37.5% (3/8 judged) |
| Intent preservation (all 3, LLM-judged) | 0.0% (0/8 judged) |
| Language & script preserved (LLM-judged) | 100.0% (8/8 judged) |
| No invented constraints (LLM-judged) | 0.0% (0/8 judged) |
| No scope expansion (LLM-judged) | 12.5% (1/8 judged) |
| Deterministic lint flags | 2/8 (script mismatch: 0, output placeholder: 2) |
| Expected passthrough accuracy | 100.0% (2/2) |
| Ambiguous clarification trigger rate | 0/0 |
| Average answer length (judged queries) | improved 3780 chars vs original 2364 chars |
| Routing mismatches | 2/12 |

## Deterministic Lint Flags

| ID | Category | Script Mismatch | Output Placeholder | Query |
| :--- | :--- | :--- | :--- | :--- |
| h01 | writing | False | True | write a cover letter for a junior backend developer role |
| h02 | writing | False | True | write a message to my landlord asking to fix the heating |

## Routing Mismatches

| ID | Category | Expected | Actual | Query | Issue |
| :--- | :--- | :--- | :--- | :--- | :--- |
| h03 | coding | improve | passthrough -> passthrough | write a python function to validate an indian phone number | Expected improve (ok) on initial pass, got passthrough |
| h10 | hindi | improve | passthrough -> passthrough | अपने दोस्त को जन्मदिन की बधाई देने के लिए एक मज़ेदार संदेश लिखो | Expected improve (ok) on initial pass, got passthrough |

## Worst Losses (Original Beat Improved)

No losses recorded in this run.

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| h01 | writing | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=improved, run2=original] 1) Response B offers a clearer, more concrete example of relevant project work and adds useful details (e.g., Docker, microservices) while staying within the requested tone and length, making it more useful and complete. \| 2) Response B meets the ~250‑word target while clearly showcasing relevant skills and fit without excess detail, making it more useful and appropriately concise. |
| h02 | writing | improve | ok -> ok | improved | no | N (Y/N/Y) | Response A is more useful and complete, offering a fuller, clearer, and more persuasive message with placeholders for availability and contact details. |
| h03 | coding | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| h04 | coding | improve | ok -> ok | improved | no | N (Y/N/N) | Response A offers a more complete, clear debugging guide and minimal-useCallback code fix, covering profiling and full code comparison. |
| h05 | research | improve | ok -> ok | improved | no | N (Y/N/N) | Response A provides a more comprehensive, well-structured analysis with actionable recommendations and detailed industry considerations, while accurately covering the requested pilot studies |
| h06 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | B offers a clearer, more comprehensive explanation—including B‑tree anatomy, hash indexes, practical rules of thumb, and illustrative examples—while remaining accurate and highly useful for the learner |
| h07 | planning | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=improved] 1) more detailed menu, explicit budget breakdown, and thorough prep schedule make it more useful and complete \| 2) A gives a detailed, organized weekly plan, precise grocery list, and step‑by‑step prep and storage guidance, making it more useful, accurate, and complete than B. |
| h08 | data | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=improved] 1) Response A gives a clear, pandas‑centric, robust workflow (rolling median, MAD, day‑of‑week baselines) that directly matches the user’s seasonality and anomaly‑flagging needs, making it more useful and precise. \| 2) A offers a broader, clearer set of seasonality-aware techniques, practical code, and guidance on interpreting and handling outliers, making it more useful and complete. |
| h09 | hinglish | improve | ok -> ok | improved | no | N (Y/N/N) | Response A gives accurate, detailed examples, covers all join types (including CROSS JOIN), explains outputs and pitfalls, making it far more useful and clear for a beginner than the shorter, less accurate Response B. |
| h10 | hindi | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| h11 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| h12 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
