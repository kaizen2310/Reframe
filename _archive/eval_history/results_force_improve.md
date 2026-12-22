# Reframe Evaluation Results

## Run Fingerprint

- **Prompt version:** `v6` (`arm=full`, `force_improve=True`)
- **Length cap:** `400` words
- **Analyze prompt hash:** `835b69efe23a3f7d`
- **Build prompt hash:** `8e7bab515cdda48e`
- **Answer / Judge / Intent hashes:** `e42d4947566ce4d6` / `fde7d203d57cc887` / `bbf4b3610d645332`
- **Queries hash:** `94e8ef50ac4b8f0e`
- **Merge stages:** `False`
- **Generator:** `gemini` (`gemini-3.5-flash-lite`)
- **Answerer:** `gemini` (`gemini-3.5-flash-lite`)
- **Judge:** `groq` (`openai/gpt-oss-120b`)
- **Seed:** `42`

## Summary Metrics

| Metric | Value |
| :--- | :--- |
| Queries evaluated | 3 |
| Head-to-head improved win rate (excl. ties) | 100.0% (2 wins, 0 losses, 1 ties — 2 decisive of 3 judged; 95% Wilson CI: 34.2%–100.0%, sign-test p=0.5000) (low confidence: <30 decisive) |
| Judge position flip rate | 33.3% (1/3 judged) |
| Intent preservation (all 3, LLM-judged) | 0.0% (0/3 judged) |
| Language & script preserved (LLM-judged) | 100.0% (3/3 judged) |
| No invented constraints (LLM-judged) | 0.0% (0/3 judged) |
| No scope expansion (LLM-judged) | 0.0% (0/3 judged) |
| Deterministic lint flags | 0/3 (script mismatch: 0, output placeholder: 0) |
| Expected passthrough accuracy | 0.0% (0/0) |
| Ambiguous clarification trigger rate | 0/0 |
| Average answer length (judged queries) | improved 2648 chars vs original 1833 chars |
| Routing mismatches | 0/3 |

## Deterministic Lint Flags

No deterministic lint flags recorded.

## Routing Mismatches

No routing mismatches recorded.

## Worst Losses (Original Beat Improved)

No losses recorded in this run.

## Per-Query Breakdown

| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q10 | coding | improve | ok -> ok | tie | yes | N (Y/N/N) | [Position flip: run1=original, run2=improved] 1) A gives a clear, complete setup with origin variants, preflight and ordering tips, directly matching the user’s dev environment \| 2) Response A gives a more accurate, secure, and detailed CORS setup with clear explanations about credentials and header handling, making it more useful and complete. |
| q11 | coding | improve | ok -> ok | improved | no | N (Y/N/N) | Response A provides a more robust, accurate query with null/blank handling, clear explanations, and complete output formatting. |
| q18 | learning | improve | ok -> ok | improved | no | N (Y/N/N) | Response A offers a more thorough, well-structured explanation with detailed IEEE‑754 insight, clearer examples, and practical code fixes, making it more useful and complete. |
