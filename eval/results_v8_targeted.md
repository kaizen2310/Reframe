# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v8` (`arm=full`, `force_improve=False`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `bf78e0c196a353ca`
- **Build prompt hash:** `d60a9c509628751c`
- **Answer / Judge / Intent hashes:** `e42d4947566ce4d6` / `fde7d203d57cc887` / `96915beedd6a2aaf`
- **Queries hash:** `94e8ef50ac4b8f0e`
- **Merge stages:** `False`
- **Generator:** `ollama` (`reframe-qwen35-9b:latest`)
- **Answerer:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge:** `groq` (`openai/gpt-oss-120b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 6 |
| Head-to-head improved win rate (excl. ties) | 40.0% (2 wins, 3 losses, 1 ties — 5 decisive of 6 judged; 95% Wilson CI: 11.8%–76.9%, sign-test p=1.0000) (low confidence: <30 decisive) |
| Judge position flip rate | 16.7% (1/6 judged) |
| Intent preservation (all 3, LLM-judged) | 66.7% (4/6 judged) |
| Language & script preserved (LLM-judged) | 100.0% (6/6 judged) |
| No invented constraints (LLM-judged) | 66.7% (4/6 judged) |
| No scope expansion (LLM-judged) | 100.0% (6/6 judged) |
| Deterministic lint flags | 0/6 (script mismatch: 0, output placeholder: 0) |
| Expected passthrough accuracy | 0.0% (0/0) |
| Ambiguous clarification trigger rate | 0/0 |
| Average answer length (judged queries) | improved 3814 chars vs original 2562 chars |
| Win rate on >25% longer improved answers | 100.0% (1W/0L/1T — 1 decisive of 2) |
| Win rate on length-matched answers (0.8x–1.25x) | 25.0% (1W/3L/0T — 4 decisive of 4) |
| Routing mismatches | 0/6 |

## Deterministic Lint Flags

No deterministic lint flags recorded.

## Routing Mismatches

No routing mismatches recorded.

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| q08 | writing | linkedin post about finishing my first software engineering internship | Response B delivers a concise, genuinely humble LinkedIn post that fits the word limit and focuses on gratitude without unnecessary self‑promotion, making it more aligned with the user’s request. |
| q09 | coding | make my python code faster | Response B offers a more comprehensive, order‑preserving solution that handles duplicates, making it more useful despite minor correctness nuances. |
| q29 | hindi | डेटा एनालिस्ट की नौकरी के लिए एक अच्छी सी कवर लेटर लिखने में मदद करो | Response A offers a more structured, detailed, and clear cover‑letter template that fully addresses the user's requirements, making it more useful despite being slightly longer. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q05 | writing | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B adds credible citations and a references list, enhancing accuracy and completeness while still delivering a clear, neutral, and accessible article. |
| q08 | writing | improve | ok -> ok | original | no | N (Y/N/Y) | Response B delivers a concise, genuinely humble LinkedIn post that fits the word limit and focuses on gratitude without unnecessary self‑promotion, making it more aligned with the user’s request. |
| q09 | coding | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response B offers a more comprehensive, order‑preserving solution that handles duplicates, making it more useful despite minor correctness nuances. |
| q12 | coding | improve | ok -> ok | tie | yes | N (Y/N/Y) | [Position flip: run1=improved, run2=original] 1) Response A provides a complete, well‑documented decorator with full jitter, configurable parameters and a clear example, making it more useful and clearer than B \| 2) A directly meets all specifications with clear, correct code and concise explanation, while B adds unnecessary complexity and minor type errors. |
| q20 | planning | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response B offers a more thorough, well‑structured schedule with explicit resource links, balanced time categories, and extra interview tips, making it slightly more complete and actionable. |
| q29 | hindi | improve | ok -> ok | original | no | Y (Y/Y/Y) | Response A offers a more structured, detailed, and clear cover‑letter template that fully addresses the user's requirements, making it more useful despite being slightly longer. |
