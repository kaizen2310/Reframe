"""Evaluation harness comparing original queries against Prompt Magic improved prompts.

Usage:
    uv run python eval/run_eval.py --limit 6
    uv run python eval/run_eval.py --no-cache
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import Settings, load_settings
from app.llm.base import AllProvidersExhaustedError, LLMError
from app.llm.cache import SQLiteStore
from app.llm.providers import build_providers
from app.llm.router import LLMRouter
from app.pipeline import improve_query
from app.prompts import PROMPT_VERSION
from app.schemas import ImproveClarificationResponse, ImproveOkResponse, ImprovePassthroughResponse

DEFAULT_QUERIES_PATH = Path(__file__).resolve().parent / "queries.json"
DEFAULT_STATE_PATH = Path(__file__).resolve().parent / "progress.json"
DEFAULT_RESULTS_PATH = Path(__file__).resolve().parent / "results.md"

ANSWER_SYSTEM_PROMPT = (
    "You are a helpful AI assistant. Give a clear, accurate, and directly useful answer. "
    "If a prompt leaves [bracketed placeholders] unfilled, pick sensible defaults for a typical "
    "user, mention your assumptions briefly, and still answer completely."
)

JUDGE_SYSTEM_PROMPT = """You are an impartial evaluation judge comparing two AI responses (Response A and Response B) to the same underlying user request.
Evaluate both responses on:
1. Usefulness to the user
2. Accuracy and groundedness
3. Completeness and clarity

Do NOT assume longer means better; reward relevance, precision, and structure.
Return ONLY JSON: {"winner": "A" | "B" | "tie", "reason": "one concise sentence"}"""

INTENT_SYSTEM_PROMPT = """You check whether an improved prompt preserves the original user's core intent, scope, and language without inventing facts or dropping what the user asked for.
Return ONLY JSON: {"intent_preserved": true | false, "reason": "one short sentence"}"""


class EvalQueryItem(BaseModel):
    """One query entry from eval/queries.json."""

    id: str
    category: str
    expected_gate: Literal["passthrough", "improve", "clarify"]
    query: str
    sample_answers: str | None = None


class JudgeDecision(BaseModel):
    """Structured output from blind A/B answer comparison."""

    winner: Literal["A", "B", "tie"]
    reason: str = Field(min_length=1)


class IntentCheck(BaseModel):
    """Structured output from intent-preservation verification."""

    intent_preserved: bool
    reason: str = Field(min_length=1)


@dataclass(slots=True)
class EvalRecord:
    """Saved evaluation result for one query."""

    id: str
    category: str
    expected_gate: str
    query: str
    initial_status: str
    final_status: str
    improved_prompt: str
    winner: Literal["improved", "original", "tie", "error"]
    judge_reason: str
    intent_preserved: bool
    intent_reason: str
    passthrough_unchanged: bool | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "category": self.category,
            "expected_gate": self.expected_gate,
            "query": self.query,
            "initial_status": self.initial_status,
            "final_status": self.final_status,
            "improved_prompt": self.improved_prompt,
            "winner": self.winner,
            "judge_reason": self.judge_reason,
            "intent_preserved": self.intent_preserved,
            "intent_reason": self.intent_reason,
            "passthrough_unchanged": self.passthrough_unchanged,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> EvalRecord:
        return cls(
            id=str(data["id"]),
            category=str(data["category"]),
            expected_gate=str(data["expected_gate"]),
            query=str(data["query"]),
            initial_status=str(data["initial_status"]),
            final_status=str(data["final_status"]),
            improved_prompt=str(data["improved_prompt"]),
            winner=str(data["winner"]),  # type: ignore[arg-type]
            judge_reason=str(data["judge_reason"]),
            intent_preserved=bool(data["intent_preserved"]),
            intent_reason=str(data["intent_reason"]),
            passthrough_unchanged=data.get("passthrough_unchanged"),  # type: ignore[arg-type]
        )


def _load_queries(
    path: Path,
    limit: int | None = None,
    ids: list[str] | None = None,
) -> list[EvalQueryItem]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = [EvalQueryItem.model_validate(entry) for entry in raw]
    if ids:
        wanted = set(ids)
        items = [item for item in items if item.id in wanted]
    if limit is not None:
        return items[:limit]
    return items


def _load_state(path: Path) -> dict[str, EvalRecord]:
    if not path.is_file():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {row["id"]: EvalRecord.from_dict(row) for row in raw}


def _save_state(path: Path, records: dict[str, EvalRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = [records[k].to_dict() for k in sorted(records)]
    path.write_text(json.dumps(ordered, indent=2, ensure_ascii=False), encoding="utf-8")


def _evaluate_one(
    item: EvalQueryItem,
    router: LLMRouter,
    settings: Settings,
    *,
    use_cache: bool,
    rng: random.Random,
) -> EvalRecord:
    response = improve_query(
        item.query,
        router,
        merge_stages=settings.merge_stages,
        use_cache=use_cache,
    )
    initial_status = response.status

    if isinstance(response, ImproveClarificationResponse):
        if item.sample_answers:
            response = improve_query(
                item.query,
                router,
                answers=item.sample_answers,
                merge_stages=settings.merge_stages,
                use_cache=use_cache,
            )
        else:
            return EvalRecord(
                id=item.id,
                category=item.category,
                expected_gate=item.expected_gate,
                query=item.query,
                initial_status=initial_status,
                final_status="needs_clarification",
                improved_prompt="",
                winner="tie",
                judge_reason="Stopped at clarification gate (no sample_answers).",
                intent_preserved=True,
                intent_reason="Clarifying questions requested.",
                passthrough_unchanged=None,
            )

    if isinstance(response, ImprovePassthroughResponse):
        unchanged = response.improved_prompt == item.query
        return EvalRecord(
            id=item.id,
            category=item.category,
            expected_gate=item.expected_gate,
            query=item.query,
            initial_status=initial_status,
            final_status="passthrough",
            improved_prompt=response.improved_prompt,
            winner="tie",
            judge_reason="Passed through unchanged (simple/clear query).",
            intent_preserved=unchanged,
            intent_reason="Query returned verbatim." if unchanged else "Query text altered.",
            passthrough_unchanged=unchanged,
        )

    assert isinstance(response, ImproveOkResponse)
    improved = response.improved_prompt
    effective_request = (
        f"{item.query}\n\nUser clarification details: {item.sample_answers}"
        if initial_status == "needs_clarification" and item.sample_answers
        else item.query
    )

    # Answer both prompts using ANSWER_PROVIDER.
    orig_answer, _, _ = router.complete(
        system=ANSWER_SYSTEM_PROMPT,
        user=effective_request,
        json_mode=False,
        provider_name=settings.answer_provider,
        allow_fallback=True,
    )
    imp_answer, _, _ = router.complete(
        system=ANSWER_SYSTEM_PROMPT,
        user=improved,
        json_mode=False,
        provider_name=settings.answer_provider,
        allow_fallback=True,
    )

    # Blind randomized comparison using JUDGE_PROVIDER.
    improved_is_a = rng.random() < 0.5
    resp_a = imp_answer if improved_is_a else orig_answer
    resp_b = orig_answer if improved_is_a else imp_answer

    judge_user = (
        f"<original_request>\n{effective_request}\n</original_request>\n\n"
        f"<response_a>\n{resp_a}\n</response_a>\n\n"
        f"<response_b>\n{resp_b}\n</response_b>"
    )
    decision, _ = router.complete_json(
        stage="eval_judge",
        system=JUDGE_SYSTEM_PROMPT,
        user=judge_user,
        schema_cls=JudgeDecision,
        prompt_version=PROMPT_VERSION,
        use_cache=False,
        provider_name=settings.judge_provider,
        allow_fallback=False,
    )

    if decision.winner == "tie":
        winner: Literal["improved", "original", "tie", "error"] = "tie"
    elif (decision.winner == "A" and improved_is_a) or (
        decision.winner == "B" and not improved_is_a
    ):
        winner = "improved"
    else:
        winner = "original"

    intent_user = (
        f"<original_query>\n{effective_request}\n</original_query>\n\n"
        f"<improved_prompt>\n{improved}\n</improved_prompt>"
    )
    intent_check, _ = router.complete_json(
        stage="eval_intent",
        system=INTENT_SYSTEM_PROMPT,
        user=intent_user,
        schema_cls=IntentCheck,
        prompt_version=PROMPT_VERSION,
        use_cache=False,
        provider_name=settings.judge_provider,
        allow_fallback=False,
    )

    return EvalRecord(
        id=item.id,
        category=item.category,
        expected_gate=item.expected_gate,
        query=item.query,
        initial_status=initial_status,
        final_status="ok",
        improved_prompt=improved,
        winner=winner,
        judge_reason=decision.reason,
        intent_preserved=intent_check.intent_preserved,
        intent_reason=intent_check.reason,
        passthrough_unchanged=None,
    )


def render_results_markdown(
    records: list[EvalRecord],
    settings: Settings,
) -> str:
    """Format evaluation metrics, worst losses, and per-query results as Markdown."""
    total = len(records)
    judged = [r for r in records if r.final_status == "ok"]
    improved_wins = sum(1 for r in judged if r.winner == "improved")
    original_wins = sum(1 for r in judged if r.winner == "original")
    ties = sum(1 for r in judged if r.winner == "tie")
    decisive = improved_wins + original_wins
    win_rate = (improved_wins / decisive * 100.0) if decisive else 0.0

    intent_ok = sum(1 for r in records if r.intent_preserved)
    intent_rate = (intent_ok / total * 100.0) if total else 0.0

    simple_expected = [r for r in records if r.expected_gate == "passthrough"]
    simple_passed = sum(
        1 for r in simple_expected if r.final_status == "passthrough" and r.passthrough_unchanged
    )
    passthrough_rate = (simple_passed / len(simple_expected) * 100.0) if simple_expected else 0.0

    clarify_expected = [r for r in records if r.expected_gate == "clarify"]
    clarify_triggered = sum(1 for r in clarify_expected if r.initial_status == "needs_clarification")

    losses = [r for r in judged if r.winner == "original"]
    errors = [r for r in records if r.winner == "error"]

    lines: list[str] = [
        "# Prompt Magic Evaluation Results",
        "",
        f"- **Prompt version:** `{PROMPT_VERSION}`",
        f"- **Generator provider:** `{settings.primary_provider}` (`{settings.get_provider(settings.primary_provider).model}`)",
        f"- **Answer provider:** `{settings.answer_provider}` (`{settings.get_provider(settings.answer_provider).model}`)",
        f"- **Judge provider:** `{settings.judge_provider}` (`{settings.get_provider(settings.judge_provider).model}`)",
        "",
        "## Summary Metrics",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Queries evaluated | {total} |",
        f"| Head-to-head improved win rate (excl. ties) | {win_rate:.1f}% ({improved_wins} wins, {original_wins} losses, {ties} ties) |",
        f"| Intent preservation rate | {intent_rate:.1f}% ({intent_ok}/{total}) |",
        f"| Expected passthrough accuracy | {passthrough_rate:.1f}% ({simple_passed}/{len(simple_expected)}) |",
        f"| Ambiguous clarification trigger rate | {clarify_triggered}/{len(clarify_expected)} |",
        "",
        "## Worst Losses (Original Beat Improved)",
        "",
    ]

    if losses or errors:
        lines.extend(
            [
                "| ID | Category | Query | Judge / Error Reason |",
                "| :--- | :--- | :--- | :--- |",
            ]
        )
        for rec in [*losses, *errors]:
            q_escaped = rec.query.replace("|", "\\|").replace("\n", " ")[:90]
            r_escaped = rec.judge_reason.replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {rec.id} | {rec.category} | {q_escaped} | {r_escaped} |")
    else:
        lines.append("No losses recorded in this run.")

    lines.extend(
        [
            "",
            "## Per-Query Breakdown",
            "",
            "| ID | Category | Expected | Initial -> Final | Winner | Intent | Judge Reason |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for rec in records:
        r_escaped = rec.judge_reason.replace("|", "\\|").replace("\n", " ")
        intent_txt = "yes" if rec.intent_preserved else "no"
        lines.append(
            f"| {rec.id} | {rec.category} | {rec.expected_gate} | "
            f"{rec.initial_status} -> {rec.final_status} | {rec.winner} | {intent_txt} | {r_escaped} |"
        )
    lines.append("")
    return "\n".join(lines)


def run_evaluation(
    *,
    queries_path: Path = DEFAULT_QUERIES_PATH,
    state_path: Path = DEFAULT_STATE_PATH,
    results_path: Path = DEFAULT_RESULTS_PATH,
    limit: int | None = None,
    ids: list[str] | None = None,
    use_cache: bool = True,
    sleep_on_exhaustion: bool = True,
    max_short_waits: int = 2,
    seed: int = 42,
    settings: Settings | None = None,
    router: LLMRouter | None = None,
    sleeper: Callable[[float], None] | None = None,
) -> list[EvalRecord]:
    """Run resumable evaluation over queries.json and write eval/results.md."""
    cfg = settings or load_settings()
    owns_store = router is None
    if router is None:
        store = SQLiteStore(cfg.sqlite_path)
        providers = build_providers(cfg)
        active_router = LLMRouter(cfg, providers, store)
    else:
        store = router.store
        active_router = router

    sleep_fn = sleeper or time.sleep
    rng = random.Random(seed)
    items = _load_queries(queries_path, limit=limit, ids=ids)
    state = _load_state(state_path)

    try:
        for idx, item in enumerate(items, start=1):
            if item.id in state:
                print(f"[{idx}/{len(items)}] {item.id}: already saved ({state[item.id].winner})")
                continue

            short_waits = 0
            while True:
                try:
                    print(f"[{idx}/{len(items)}] Running {item.id} ({item.category})...")
                    record = _evaluate_one(
                        item,
                        active_router,
                        cfg,
                        use_cache=use_cache,
                        rng=rng,
                    )
                    state[item.id] = record
                    _save_state(state_path, state)
                    print(
                        f"  -> status={record.initial_status}->{record.final_status} "
                        f"winner={record.winner} intent={record.intent_preserved}"
                    )
                    break
                except AllProvidersExhaustedError as exc:
                    _save_state(state_path, state)
                    if not sleep_on_exhaustion:
                        raise
                    wait_s = exc.retry_after_seconds
                    if wait_s <= 60:
                        short_waits += 1
                        if short_waits > max_short_waits:
                            state[item.id] = EvalRecord(
                                id=item.id,
                                category=item.category,
                                expected_gate=item.expected_gate,
                                query=item.query,
                                initial_status="error",
                                final_status="error",
                                improved_prompt="",
                                winner="error",
                                judge_reason=f"AllProvidersExhaustedError: {exc}",
                                intent_preserved=False,
                                intent_reason="Evaluation halted after repeated provider errors.",
                            )
                            _save_state(state_path, state)
                            print(f"  -> halted after repeated exhaustion: {exc}")
                            break
                    print(f"Daily/rate quota exhausted; sleeping {wait_s}s until reset...")
                    sleep_fn(wait_s)
                except LLMError as exc:
                    state[item.id] = EvalRecord(
                        id=item.id,
                        category=item.category,
                        expected_gate=item.expected_gate,
                        query=item.query,
                        initial_status="error",
                        final_status="error",
                        improved_prompt="",
                        winner="error",
                        judge_reason=f"{type(exc).__name__}: {exc}",
                        intent_preserved=False,
                        intent_reason="Evaluation error.",
                    )
                    _save_state(state_path, state)
                    print(f"  -> error: {exc}")
                    break

        ordered_records = [state[item.id] for item in items if item.id in state]
        results_path.parent.mkdir(parents=True, exist_ok=True)
        results_path.write_text(
            render_results_markdown(ordered_records, cfg),
            encoding="utf-8",
        )
        return ordered_records
    finally:
        if owns_store:
            store.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Prompt Magic evaluation harness.")
    parser.add_argument("--queries", type=Path, default=DEFAULT_QUERIES_PATH)
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE_PATH)
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS_PATH)
    parser.add_argument("--limit", type=int, default=None, help="Run only the first N queries.")
    parser.add_argument(
        "--ids",
        type=str,
        default=None,
        help="Comma-separated query IDs to evaluate (e.g. q01,q05,q09).",
    )
    parser.add_argument("--no-cache", action="store_true", help="Bypass SQLite LLM cache.")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    ids = [part.strip() for part in args.ids.split(",") if part.strip()] if args.ids else None
    run_evaluation(
        queries_path=args.queries,
        state_path=args.state,
        results_path=args.results,
        limit=args.limit,
        ids=ids,
        use_cache=not args.no_cache,
        seed=args.seed,
    )
    print(f"Wrote evaluation report to {args.results}")


if __name__ == "__main__":
    main()
