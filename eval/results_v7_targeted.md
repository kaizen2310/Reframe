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
- **Judge:** `groq` (`openai/gpt-oss-120b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 8 |
| Head-to-head improved win rate (excl. ties) | 66.7% (2 wins, 1 losses, 3 ties — 3 decisive of 6 judged; 95% Wilson CI: 20.8%–93.9%, sign-test p=1.0000) (low confidence: <30 decisive) |
| Judge position flip rate | 50.0% (3/6 judged) |
| Intent preservation (all 3, LLM-judged) | 66.7% (4/6 judged) |
| Language & script preserved (LLM-judged) | 100.0% (6/6 judged) |
| No invented constraints (LLM-judged) | 66.7% (4/6 judged) |
| No scope expansion (LLM-judged) | 83.3% (5/6 judged) |
| Deterministic lint flags | 0/6 (script mismatch: 0, output placeholder: 0) |
| Expected passthrough accuracy | 100.0% (2/2) |
| Ambiguous clarification trigger rate | 0/0 |
| Average answer length (judged queries) | improved 2414 chars vs original 1920 chars |
| Routing mismatches | 0/8 |

## Deterministic Lint Flags

No deterministic lint flags recorded.

## Routing Mismatches

No routing mismatches recorded.

## Worst Losses (Original Beat Improved)

| ID | Category | Query | Judge / Error Reason |
| :--- | :--- | :--- | :--- |
| q08 | writing | linkedin post about finishing my first software engineering internship | Response B is more concise and polished, avoids placeholder text, and fully meets the request while staying clear and humble. |

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q05 | writing | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) Response A is clearer and more accessible, offering concrete practical actions for individuals while fully covering causes and impacts. \| 2) Response A offers a more comprehensive, evidence‑rich overview with clear sections on causes, scientific proof, impacts, and mitigation/adaptation, making it more useful and complete for a general audience |
| q06 | writing | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=improved, run2=tie] 1) A includes the specific 4‑day delay and full contact placeholder, making it more accurate and complete while remaining clear and useful. \| 2) Both drafts equally include all required details, are accurate, clear, and similarly complete. |
| q08 | writing | improve | ok -> ok | original | no | N (Y/N/Y) | Response B is more concise and polished, avoids placeholder text, and fully meets the request while staying clear and humble. |
| q11 | coding | improve | ok -> ok | improved | no | Y (Y/Y/Y) | Response A gives a correct query plus thorough explanation, examples, and performance tips, making it more useful and complete than B. |
| q18 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | Response B offers a more complete, clearly structured explanation with concrete binary conversion steps, code examples, pitfalls, and practical workarounds, making it more useful and thorough for the user. |
| q23 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q24 | already_good | passthrough | passthrough -> passthrough | tie | n/a | n/a (passthrough) | Passed through unchanged (simple/clear query). |
| q29 | hindi | improve | ok -> ok | tie | yes | Y (Y/Y/Y) | [Position flip: run1=original, run2=improved] 1) Response A offers a clearer, more complete Hindi cover‑letter template with well‑structured sections, specific e‑commerce metrics, and detailed skill highlights, making it more useful and precise for the user’s request \| 2) Response A offers a clearer, more detailed and better‑structured cover letter with richer context and formatting, making it more useful and complete. |
