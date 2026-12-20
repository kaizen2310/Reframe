# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v6` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `835b69efe23a3f7d`
- **Build prompt hash:** `8e7bab515cdda48e`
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
| Head-to-head improved win rate (excl. ties) | 100.0% (7 wins, 0 losses, 1 ties — 7 decisive of 8 judged; 95% Wilson CI: 64.6%–100.0%, sign-test p=0.0156) (low confidence: <30 decisive) |
| Judge position flip rate | 12.5% (1/8 judged) |
| Intent preservation (all 3, LLM-judged) | 12.5% (1/8 judged) |
| Language & script preserved (LLM-judged) | 100.0% (8/8 judged) |
| No invented constraints (LLM-judged) | 12.5% (1/8 judged) |
| No scope expansion (LLM-judged) | 37.5% (3/8 judged) |
| Deterministic lint flags | 0/8 (script mismatch: 0, output placeholder: 0) |
| Expected passthrough accuracy | 100.0% (2/2) |
| Ambiguous clarification trigger rate | 0/0 |
| Average answer length (judged queries) | improved 3504 chars vs original 2364 chars |
| Routing mismatches | 2/12 |

## Deterministic Lint Flags

No deterministic lint flags recorded.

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
| h01 | writing | improve | ok -> ok | improved | no | N (Y/N/N) | Response B provides a concrete project example with measurable impact, making it more useful and engaging while still meeting length and tone requirements. |
| h02 | writing | improve | ok -> ok | improved | no | N (Y/N/N) | Response A is more useful and complete, offering specific access details and a clear, firm request while remaining polite. |
| h03 | coding | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| h04 | coding | improve | ok -> ok | improved | no | N (Y/N/N) | A offers more comprehensive, actionable fixes and extra performance tips while remaining accurate and clear |
| h05 | research | improve | ok -> ok | improved | no | N (Y/N/Y) | Response A offers a more comprehensive, nuanced, and clearly structured summary with detailed data, balanced discussion of benefits and challenges, and better addresses the user’s focus on UK/US pilot outcomes. |
| h06 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | Response B offers a clearer, more structured explanation with detailed examples, best‑practice guidance, and broader coverage of when indexes hurt performance, making it more useful and complete while remaining accurate. |
| h07 | planning | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=improved] 1) A offers a consistent vegetarian plan with clear budget breakdown and detailed Sunday prep steps, while B contains a non‑vegetarian suggestion and minor inaccuracies. \| 2) Response A provides a detailed, structured 4‑week menu, precise grocery lists, and step‑by‑step Sunday prep and storage tips, making it more useful and comprehensive. |
| h08 | data | improve | ok -> ok | improved | no | N (Y/N/Y) | B offers a broader, more actionable framework—including statistical and ML methods, business‑rule handling, and edge‑case guidance—making it more useful and complete while remaining clear and accurate. |
| h09 | hinglish | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A gives accurate join conditions, clear examples with sample data and results, and extra useful tips, whereas B contains incorrect join logic and fewer details |
| h10 | hindi | improve | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| h11 | simple_factual | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| h12 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
