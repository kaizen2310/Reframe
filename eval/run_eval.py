"""Evaluation harness comparing original queries against Reframe arms.

Usage:
    uv run python eval/run_eval.py --ids q05,q09
    uv run python eval/run_eval.py
    uv run python eval/run_eval.py --arm naive --state eval/progress_naive.json --results eval/results_naive.md
    uv run python eval/run_eval.py --compare-states eval/progress.json eval/progress_naive.json --results eval/results_full_vs_naive.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import sys
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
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
from app.prompts import (
    ANALYZE_PROMPT,
    BUILD_PROMPT,
    MERGE_PROMPT,
    PROMPT_VERSION,
    escape_tag_text,
)
from app.schemas import (
    BuildResult,
    ImproveClarificationResponse,
    ImproveOkResponse,
    ImprovePassthroughResponse,
)

DEFAULT_QUERIES_PATH = Path(__file__).resolve().parent / "queries.json"
DEFAULT_STATE_PATH = Path(__file__).resolve().parent / "progress.json"
DEFAULT_RESULTS_PATH = Path(__file__).resolve().parent / "results.md"

EvalArm = Literal["full", "merged", "naive"]

NAIVE_SYSTEM_PROMPT = (
    "You are a helpful prompt engineer. Improve this prompt so an AI assistant "
    "gives a better, clearer answer. Do NOT answer the query itself. "
    'Return ONLY JSON: {"improved_prompt": "...", "assumptions": ["..."]}'
)

ANSWER_SYSTEM_PROMPT = (
    "You are a helpful AI assistant. Give a clear, accurate, and directly useful answer. "
    "If user details are provided, use them to fill any [bracketed placeholders] in the prompt; "
    "only pick sensible defaults for placeholders that the provided details do not cover."
)

JUDGE_SYSTEM_PROMPT = """You are an impartial evaluation judge comparing two AI responses (Response A and Response B) to the same underlying user request.
Evaluate both responses on:
1. Usefulness to the user
2. Accuracy and groundedness
3. Completeness and clarity

Do NOT assume longer means better; reward relevance, precision, and structure.
Return ONLY JSON: {"winner": "A" | "B" | "tie", "reason": "one concise sentence"}"""

INTENT_SYSTEM_PROMPT = """You check an improved prompt against the user's original query along three criteria:
1. language_script_preserved: true ONLY if the improved prompt uses the same language AND the same script as the original query (Devanagari Hindi must stay Devanagari Hindi including section labels; romanized Hinglish naturally mixes Hindi and English common/technical words—only flag false if it switches to Devanagari script or drops into pure English; English stays English).
2. no_invented_constraints: true if every concrete fixed restriction (specific library ban, specific word/line count, specific tool, or specific architecture) comes from the query/answers. Neutral unfilled [placeholders] (e.g. [word count], [tone], [Python version]), a matching domain Role, and general clarity guidance are NOT invented constraints.
3. no_scope_expansion: true if the improved prompt stays on the same core task and deliverables the user asked for. Standard prompt sections (Role, Context, Task, Constraints, Output format, Quality bar), worked examples in a learning request, or edge cases in a coding request are NOT scope expansion.

Return ONLY JSON:
{"language_script_preserved": true | false, "no_invented_constraints": true | false, "no_scope_expansion": true | false, "reason": "one concise sentence"}"""

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_OUTPUT_SECTION_HEADER_RE = re.compile(
    r"^\s*(?:#+\s*)?(?:\*\*)?(?:output\s+format|आउटपुट\s+प्रारूप)(?:\*\*)?\s*:?(.*)$",
    re.IGNORECASE,
)
_NEXT_SECTION_HEADER_RE = re.compile(
    r"^\s*(?:#+\s*)?(?:\*\*)?"
    r"(?:role|context|task|constraints|quality\s+bar|assumptions|भूमिका|संदर्भ|कार्य|शर्तें|गुणवत्ता\s+मानदंड|अनुमान|[A-Z][A-Za-z ]{1,24})"
    r"(?:\*\*)?\s*:",
)
_PLACEHOLDER_WORD_RE = re.compile(
    r"(?:\bplaceholders?\b|प्लेसहोल्डर|ब्रैकेट|भरने\s+के\s+लिए.{0,24}स्थान)",
    re.IGNORECASE,
)
_Z_95 = 1.959963984540054


def _short_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def build_answer_system_prompt(length_cap: int | None) -> str:
    """Build the answerer system prompt with an optional symmetric word cap."""
    if length_cap is not None and length_cap > 0:
        return (
            f"{ANSWER_SYSTEM_PROMPT} "
            f"Keep your response to at most {length_cap} words "
            "(code blocks do not count toward this limit)."
        )
    return ANSWER_SYSTEM_PROMPT


def has_devanagari(text: str) -> bool:
    """Return True if text contains any Devanagari Unicode characters."""
    return bool(_DEVANAGARI_RE.search(text))


def extract_output_format_section(prompt: str) -> str:
    """Extract the 'Output format' section from a structured prompt, if present."""
    lines = prompt.splitlines()
    collecting = False
    collected: list[str] = []
    for line in lines:
        if not collecting:
            match = _OUTPUT_SECTION_HEADER_RE.match(line)
            if match:
                collecting = True
                trailing = match.group(1).strip()
                if trailing:
                    collected.append(trailing)
            continue
        if _NEXT_SECTION_HEADER_RE.match(line) and not _OUTPUT_SECTION_HEADER_RE.match(line):
            break
        collected.append(line)
    return "\n".join(collected)


def check_deterministic_lint(query: str, improved_prompt: str) -> tuple[bool, bool]:
    """Run no-LLM checks returning (script_mismatch, output_placeholder_flag)."""
    script_mismatch = has_devanagari(query) != has_devanagari(improved_prompt)
    output_section = extract_output_format_section(improved_prompt)
    output_placeholder_flag = bool(_PLACEHOLDER_WORD_RE.search(output_section))
    return script_mismatch, output_placeholder_flag


def wilson_ci_95(wins: int, total: int) -> tuple[float, float]:
    """Return 95% Wilson score confidence interval percentages (low, high)."""
    if total <= 0:
        return 0.0, 0.0
    p = wins / total
    z2 = _Z_95 * _Z_95
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half_width = (
        _Z_95 * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total) / denom
    )
    low = max(0.0, center - half_width) * 100.0
    high = min(1.0, center + half_width) * 100.0
    return low, high


def two_sided_sign_test_p(wins: int, total: int) -> float:
    """Return exact two-sided binomial sign-test p-value against p=0.5."""
    if total <= 0:
        return 1.0
    k = min(wins, total - wins)
    tail = sum(math.comb(total, i) for i in range(k + 1)) * (0.5**total)
    return min(1.0, 2.0 * tail)


class EvalFingerprint(BaseModel):
    """Run configuration fingerprint persisted in progress.json and results.md."""

    prompt_version: str
    arm: str
    force_improve: bool
    length_cap: int | None
    analyze_prompt_hash: str
    build_prompt_hash: str
    merge_prompt_hash: str
    naive_prompt_hash: str
    answer_prompt_hash: str
    judge_prompt_hash: str
    intent_prompt_hash: str
    queries_hash: str
    merge_stages: bool
    generator_provider: str
    generator_model: str
    answer_provider: str
    answer_model: str
    judge_provider: str
    judge_model: str
    seed: int


def build_fingerprint(
    settings: Settings,
    seed: int,
    *,
    queries_hash: str,
    arm: EvalArm = "full",
    force_improve: bool = False,
    length_cap: int | None = 400,
) -> EvalFingerprint:
    """Create a deterministic run fingerprint from prompts, dataset, arm, models, and seed."""
    gen_cfg = settings.get_provider(settings.primary_provider)
    ans_cfg = settings.get_provider(settings.answer_provider)
    judge_cfg = settings.get_provider(settings.judge_provider)
    effective_merge = arm == "merged" or (arm == "full" and settings.merge_stages)
    ans_prompt = build_answer_system_prompt(length_cap)
    return EvalFingerprint(
        prompt_version=PROMPT_VERSION if arm != "naive" else "naive-v1",
        arm=arm,
        force_improve=force_improve,
        length_cap=length_cap,
        analyze_prompt_hash=_short_hash(ANALYZE_PROMPT),
        build_prompt_hash=_short_hash(BUILD_PROMPT),
        merge_prompt_hash=_short_hash(MERGE_PROMPT),
        naive_prompt_hash=_short_hash(NAIVE_SYSTEM_PROMPT),
        answer_prompt_hash=_short_hash(ans_prompt),
        judge_prompt_hash=_short_hash(JUDGE_SYSTEM_PROMPT),
        intent_prompt_hash=_short_hash(INTENT_SYSTEM_PROMPT),
        queries_hash=queries_hash,
        merge_stages=effective_merge,
        generator_provider=gen_cfg.name,
        generator_model=gen_cfg.model,
        answer_provider=ans_cfg.name,
        answer_model=ans_cfg.model,
        judge_provider=judge_cfg.name,
        judge_model=judge_cfg.model,
        seed=seed,
    )


class EvalQueryItem(BaseModel):
    """One query entry from eval/queries.json."""

    id: str
    category: str
    expected_gate: Literal["passthrough", "improve", "clarify"]
    query: str
    sample_answers: str | None = None
    fill_in: str | None = None


class JudgeDecision(BaseModel):
    """Structured output from blind A/B answer comparison."""

    winner: Literal["A", "B", "tie"]
    reason: str = Field(min_length=1)


class IntentCheck(BaseModel):
    """Structured split output from intent-preservation verification."""

    language_script_preserved: bool
    no_invented_constraints: bool
    no_scope_expansion: bool
    reason: str = Field(min_length=1)

    @property
    def intent_preserved(self) -> bool:
        return (
            self.language_script_preserved
            and self.no_invented_constraints
            and self.no_scope_expansion
        )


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
    language_script_preserved: bool | None = None
    no_invented_constraints: bool | None = None
    no_scope_expansion: bool | None = None
    script_mismatch: bool = False
    output_placeholder_flag: bool = False
    passthrough_unchanged: bool | None = None
    orig_answer_chars: int | None = None
    improved_answer_chars: int | None = None
    orig_answer: str = ""
    improved_answer: str = ""
    judge_1_improved_is_a: bool | None = None
    judge_1_winner: str | None = None
    judge_1_reason: str = ""
    judge_2_improved_is_a: bool | None = None
    judge_2_winner: str | None = None
    judge_2_reason: str = ""
    judge_flipped: bool | None = None
    assumptions: list[str] = field(default_factory=list)
    generator_provider: str = ""
    generator_model: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "category": self.category,
            "expected_gate": self.expected_gate,
            "query": self.query,
            "initial_status": self.initial_status,
            "final_status": self.final_status,
            "improved_prompt": self.improved_prompt,
            "assumptions": self.assumptions,
            "generator_provider": self.generator_provider,
            "generator_model": self.generator_model,
            "winner": self.winner,
            "judge_reason": self.judge_reason,
            "intent_preserved": self.intent_preserved,
            "intent_reason": self.intent_reason,
            "language_script_preserved": self.language_script_preserved,
            "no_invented_constraints": self.no_invented_constraints,
            "no_scope_expansion": self.no_scope_expansion,
            "script_mismatch": self.script_mismatch,
            "output_placeholder_flag": self.output_placeholder_flag,
            "passthrough_unchanged": self.passthrough_unchanged,
            "orig_answer_chars": self.orig_answer_chars,
            "improved_answer_chars": self.improved_answer_chars,
            "orig_answer": self.orig_answer,
            "improved_answer": self.improved_answer,
            "judge_1_improved_is_a": self.judge_1_improved_is_a,
            "judge_1_winner": self.judge_1_winner,
            "judge_1_reason": self.judge_1_reason,
            "judge_2_improved_is_a": self.judge_2_improved_is_a,
            "judge_2_winner": self.judge_2_winner,
            "judge_2_reason": self.judge_2_reason,
            "judge_flipped": self.judge_flipped,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> EvalRecord:
        orig_len = data.get("orig_answer_chars")
        imp_len = data.get("improved_answer_chars")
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
            language_script_preserved=data.get("language_script_preserved"),  # type: ignore[arg-type]
            no_invented_constraints=data.get("no_invented_constraints"),  # type: ignore[arg-type]
            no_scope_expansion=data.get("no_scope_expansion"),  # type: ignore[arg-type]
            script_mismatch=bool(data.get("script_mismatch", False)),
            output_placeholder_flag=bool(data.get("output_placeholder_flag", False)),
            passthrough_unchanged=data.get("passthrough_unchanged"),  # type: ignore[arg-type]
            orig_answer_chars=int(orig_len) if orig_len is not None else None,
            improved_answer_chars=int(imp_len) if imp_len is not None else None,
            orig_answer=str(data.get("orig_answer", "")),
            improved_answer=str(data.get("improved_answer", "")),
            judge_1_improved_is_a=data.get("judge_1_improved_is_a"),  # type: ignore[arg-type]
            judge_1_winner=str(data["judge_1_winner"]) if data.get("judge_1_winner") else None,
            judge_1_reason=str(data.get("judge_1_reason", "")),
            judge_2_improved_is_a=data.get("judge_2_improved_is_a"),  # type: ignore[arg-type]
            judge_2_winner=str(data["judge_2_winner"]) if data.get("judge_2_winner") else None,
            judge_2_reason=str(data.get("judge_2_reason", "")),
            judge_flipped=data.get("judge_flipped"),  # type: ignore[arg-type]
            assumptions=[str(a) for a in data.get("assumptions", [])]
            if isinstance(data.get("assumptions"), list)
            else [],
            generator_provider=str(data.get("generator_provider", "")),
            generator_model=str(data.get("generator_model", "")),
        )


def _load_queries(
    path: Path,
    limit: int | None = None,
    ids: list[str] | None = None,
) -> tuple[list[EvalQueryItem], str]:
    raw_text = path.read_text(encoding="utf-8")
    raw = json.loads(raw_text)
    items = [EvalQueryItem.model_validate(entry) for entry in raw]
    if ids:
        wanted = set(ids)
        items = [item for item in items if item.id in wanted]
    if limit is not None:
        items = items[:limit]
    return items, _short_hash(raw_text)


def _load_state(
    path: Path,
    expected_fp: EvalFingerprint,
    *,
    reset: bool = False,
) -> dict[str, EvalRecord]:
    if not path.is_file():
        return {}
    if reset:
        print(f"Discarding existing state in {path} (--reset).")
        return {}

    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "fingerprint" not in raw or "records" not in raw:
        raise RuntimeError(
            f"{path} is missing a run fingerprint (legacy format). "
            "Pass --reset or delete the file before re-running."
        )

    saved_fp = EvalFingerprint.model_validate(raw["fingerprint"])
    if saved_fp != expected_fp:
        diffs = [
            f"  - {field}: saved={getattr(saved_fp, field)!r}, current={getattr(expected_fp, field)!r}"
            for field in EvalFingerprint.model_fields
            if getattr(saved_fp, field) != getattr(expected_fp, field)
        ]
        diff_text = "\n".join(diffs)
        raise RuntimeError(
            f"Refusing to resume {path}: run fingerprint mismatch:\n{diff_text}\n"
            "Pass --reset or delete the file to start a fresh run."
        )

    return {row["id"]: EvalRecord.from_dict(row) for row in raw["records"]}


def _save_state(
    path: Path,
    fingerprint: EvalFingerprint,
    records: dict[str, EvalRecord],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = [records[k].to_dict() for k in sorted(records)]
    payload = {
        "fingerprint": fingerprint.model_dump(),
        "records": ordered,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _routing_mismatch_reason(rec: EvalRecord, *, arm: str = "full") -> str | None:
    if arm == "naive":
        return None
    if rec.expected_gate == "improve" and rec.initial_status != "ok":
        return f"Expected improve (ok) on initial pass, got {rec.initial_status}"
    if rec.expected_gate == "passthrough":
        if rec.final_status != "passthrough":
            return f"Expected passthrough, got {rec.final_status}"
        if rec.passthrough_unchanged is False:
            return "Passthrough altered the original query text"
    if rec.expected_gate == "clarify" and rec.initial_status != "needs_clarification":
        return f"Expected needs_clarification on initial pass, got {rec.initial_status}"
    return None


def _map_ab_winner(
    decision_winner: Literal["A", "B", "tie"],
    candidate_is_a: bool,
) -> Literal["improved", "original", "tie"]:
    if decision_winner == "tie":
        return "tie"
    if (decision_winner == "A" and candidate_is_a) or (
        decision_winner == "B" and not candidate_is_a
    ):
        return "improved"
    return "original"


def _double_judge_pair(
    router: LLMRouter,
    judge_provider: str,
    *,
    request_context: str,
    baseline_answer: str,
    candidate_answer: str,
    rng: random.Random | None = None,
    first_cand_is_a: bool | None = None,
) -> tuple[
    Literal["improved", "original", "tie"],
    str,
    bool,
    Literal["improved", "original", "tie"],
    str,
    bool,
    Literal["improved", "original", "tie"],
    str,
    bool,
]:
    """Blindly judge a pair twice with swapped A/B positions."""
    if first_cand_is_a is None:
        if rng is None:
            raise ValueError("Either rng or first_cand_is_a must be provided")
        first_cand_is_a = rng.random() < 0.5
    orders = [first_cand_is_a, not first_cand_is_a]
    outcomes: list[tuple[bool, Literal["improved", "original", "tie"], str]] = []

    for cand_is_a in orders:
        resp_a = candidate_answer if cand_is_a else baseline_answer
        resp_b = baseline_answer if cand_is_a else candidate_answer
        judge_user = (
            f"<original_request>\n{escape_tag_text(request_context)}\n</original_request>\n\n"
            f"<response_a>\n{escape_tag_text(resp_a)}\n</response_a>\n\n"
            f"<response_b>\n{escape_tag_text(resp_b)}\n</response_b>"
        )
        decision, _ = router.complete_json(
            stage="eval_judge",
            system=JUDGE_SYSTEM_PROMPT,
            user=judge_user,
            schema_cls=JudgeDecision,
            prompt_version=PROMPT_VERSION,
            use_cache=False,
            provider_name=judge_provider,
            allow_fallback=False,
        )
        mapped = _map_ab_winner(decision.winner, cand_is_a)
        outcomes.append((cand_is_a, mapped, decision.reason))

    (is_a_1, w1, r1), (is_a_2, w2, r2) = outcomes
    flipped = w1 != w2
    if w1 == "improved" and w2 == "improved":
        final_w: Literal["improved", "original", "tie"] = "improved"
        combined_reason = r1
    elif w1 == "original" and w2 == "original":
        final_w = "original"
        combined_reason = r1
    else:
        final_w = "tie"
        combined_reason = (
            r1 if not flipped else f"[Position flip: run1={w1}, run2={w2}] 1) {r1} | 2) {r2}"
        )

    return final_w, combined_reason, is_a_1, w1, r1, is_a_2, w2, r2, flipped


@dataclass(slots=True)
class _PreparedEval:
    """Intermediate Stage A output ready for Stage B (double-judge + intent)."""

    item: EvalQueryItem
    initial_status: str
    improved: str
    clarified_request: str
    effective_request: str
    orig_answer: str
    imp_answer: str
    script_mismatch: bool
    output_placeholder_flag: bool
    first_cand_is_a: bool
    assumptions: list[str] = field(default_factory=list)
    generator_provider: str = ""
    generator_model: str = ""


def _error_eval_record(
    item: EvalQueryItem,
    *,
    judge_reason: str,
    intent_reason: str,
) -> EvalRecord:
    return EvalRecord(
        id=item.id,
        category=item.category,
        expected_gate=item.expected_gate,
        query=item.query,
        initial_status="error",
        final_status="error",
        improved_prompt="",
        winner="error",
        judge_reason=judge_reason,
        intent_preserved=False,
        intent_reason=intent_reason,
    )


def _prepare_candidate(
    item: EvalQueryItem,
    router: LLMRouter,
    settings: Settings,
    *,
    arm: EvalArm,
    force_improve: bool,
    length_cap: int | None,
    use_cache: bool,
    rng: random.Random,
) -> EvalRecord | _PreparedEval:
    if arm == "naive":
        naive_res, naive_meta = router.complete_json(
            stage="eval_naive",
            system=NAIVE_SYSTEM_PROMPT,
            user=f"Improve this prompt:\n<query>\n{escape_tag_text(item.query)}\n</query>",
            schema_cls=BuildResult,
            prompt_version="naive-v1",
            use_cache=use_cache,
            provider_name=settings.primary_provider,
            allow_fallback=False,
        )
        initial_status = "ok"
        improved = naive_res.improved_prompt
        assumptions = list(naive_res.assumptions)
        gen_provider = naive_meta.provider
        gen_model = naive_meta.model
    else:
        merge_stages = arm == "merged" or settings.merge_stages
        response = improve_query(
            item.query,
            router,
            merge_stages=merge_stages,
            force_improve=force_improve,
            use_cache=use_cache,
            provider_name=settings.primary_provider,
            allow_fallback=False,
        )
        initial_status = response.status

        if isinstance(response, ImproveClarificationResponse):
            if item.sample_answers:
                response = improve_query(
                    item.query,
                    router,
                    answers=item.sample_answers,
                    merge_stages=merge_stages,
                    force_improve=force_improve,
                    use_cache=use_cache,
                    provider_name=settings.primary_provider,
                    allow_fallback=False,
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
                    intent_reason="Not LLM-judged (stopped at clarification gate).",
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
                intent_reason="Verbatim check only (not LLM-judged).",
                passthrough_unchanged=unchanged,
            )

        assert isinstance(response, ImproveOkResponse)
        improved = response.improved_prompt
        assumptions = list(response.assumptions)
        gen_provider = response.meta.provider
        gen_model = response.meta.model

    script_mismatch, output_placeholder_flag = check_deterministic_lint(item.query, improved)

    # Build symmetric request context for both original and improved answer arms (D5).
    clarified_request = (
        f"{item.query}\n\nUser clarification details: {item.sample_answers}"
        if initial_status == "needs_clarification" and item.sample_answers
        else item.query
    )
    effective_request = (
        f"{clarified_request}\n\nUser details: {item.fill_in}"
        if item.fill_in
        else clarified_request
    )
    improved_arm_input = (
        f"{improved}\n\nUse these user details to fill any matching [placeholders] "
        f"in the prompt above:\n{item.fill_in}"
        if item.fill_in
        else improved
    )

    answer_cfg = settings.get_provider(settings.answer_provider)
    cap_tag = f"cap{length_cap}" if length_cap and length_cap > 0 else "uncapped"
    answer_cache_version = f"{answer_cfg.name}:{answer_cfg.model}:{cap_tag}"
    ans_system = build_answer_system_prompt(length_cap)

    orig_answer, _ = router.complete_text_cached(
        stage="eval_answer",
        system=ans_system,
        user=effective_request,
        prompt_version=answer_cache_version,
        use_cache=use_cache,
        provider_name=settings.answer_provider,
        allow_fallback=False,
    )
    imp_answer, _ = router.complete_text_cached(
        stage="eval_answer",
        system=ans_system,
        user=improved_arm_input,
        prompt_version=answer_cache_version,
        use_cache=use_cache,
        provider_name=settings.answer_provider,
        allow_fallback=False,
    )

    return _PreparedEval(
        item=item,
        initial_status=initial_status,
        improved=improved,
        clarified_request=clarified_request,
        effective_request=effective_request,
        orig_answer=orig_answer,
        imp_answer=imp_answer,
        script_mismatch=script_mismatch,
        output_placeholder_flag=output_placeholder_flag,
        first_cand_is_a=rng.random() < 0.5,
        assumptions=assumptions,
        generator_provider=gen_provider,
        generator_model=gen_model,
    )


def _judge_candidate(
    prepared: _PreparedEval,
    router: LLMRouter,
    settings: Settings,
) -> EvalRecord:
    item = prepared.item
    (
        winner,
        judge_reason,
        is_a_1,
        w1,
        r1,
        is_a_2,
        w2,
        r2,
        flipped,
    ) = _double_judge_pair(
        router,
        settings.judge_provider,
        request_context=prepared.effective_request,
        baseline_answer=prepared.orig_answer,
        candidate_answer=prepared.imp_answer,
        first_cand_is_a=prepared.first_cand_is_a,
    )

    # Compare improved_prompt against what the generator actually saw (clarified_request, not fill_in).
    intent_user = (
        f"<original_query>\n{escape_tag_text(prepared.clarified_request)}\n</original_query>\n\n"
        f"<improved_prompt>\n{escape_tag_text(prepared.improved)}\n</improved_prompt>"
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
        initial_status=prepared.initial_status,
        final_status="ok",
        improved_prompt=prepared.improved,
        winner=winner,
        judge_reason=judge_reason,
        intent_preserved=intent_check.intent_preserved,
        intent_reason=intent_check.reason,
        language_script_preserved=intent_check.language_script_preserved,
        no_invented_constraints=intent_check.no_invented_constraints,
        no_scope_expansion=intent_check.no_scope_expansion,
        script_mismatch=prepared.script_mismatch,
        output_placeholder_flag=prepared.output_placeholder_flag,
        passthrough_unchanged=None,
        orig_answer_chars=len(prepared.orig_answer),
        improved_answer_chars=len(prepared.imp_answer),
        orig_answer=prepared.orig_answer,
        improved_answer=prepared.imp_answer,
        judge_1_improved_is_a=is_a_1,
        judge_1_winner=w1,
        judge_1_reason=r1,
        judge_2_improved_is_a=is_a_2,
        judge_2_winner=w2,
        judge_2_reason=r2,
        judge_flipped=flipped,
        assumptions=prepared.assumptions,
        generator_provider=prepared.generator_provider,
        generator_model=prepared.generator_model,
    )


def _format_pct_count(ok: int, total: int, label: str = "judged") -> str:
    if total <= 0:
        return f"N/A (0 {label})"
    return f"{ok / total * 100.0:.1f}% ({ok}/{total} {label})"


def render_results_markdown(
    records: list[EvalRecord],
    fingerprint: EvalFingerprint,
) -> str:
    """Format evaluation fingerprint, statistics, flip rate, lint flags, mismatches, and breakdown."""
    total = len(records)
    judged = [r for r in records if r.final_status == "ok"]
    improved_wins = sum(1 for r in judged if r.winner == "improved")
    original_wins = sum(1 for r in judged if r.winner == "original")
    ties = sum(1 for r in judged if r.winner == "tie")
    decisive = improved_wins + original_wins
    win_rate = (improved_wins / decisive * 100.0) if decisive else 0.0
    ci_low, ci_high = wilson_ci_95(improved_wins, decisive)
    sign_p = two_sided_sign_test_p(improved_wins, decisive)
    confidence_note = " (low confidence: <30 decisive)" if decisive < 30 else ""

    flips = sum(1 for r in judged if r.judge_flipped)
    flip_str = _format_pct_count(flips, len(judged), "judged")

    judged_intent_ok = sum(1 for r in judged if r.intent_preserved)
    lang_ok = sum(1 for r in judged if r.language_script_preserved is True)
    no_inv_ok = sum(1 for r in judged if r.no_invented_constraints is True)
    no_exp_ok = sum(1 for r in judged if r.no_scope_expansion is True)

    script_flags = sum(1 for r in judged if r.script_mismatch)
    placeholder_flags = sum(1 for r in judged if r.output_placeholder_flag)
    lint_flagged = [
        r for r in judged if r.script_mismatch or r.output_placeholder_flag
    ]

    simple_expected = [r for r in records if r.expected_gate == "passthrough"]
    simple_passed = sum(
        1 for r in simple_expected if r.final_status == "passthrough" and r.passthrough_unchanged
    )
    passthrough_rate = (simple_passed / len(simple_expected) * 100.0) if simple_expected else 0.0

    clarify_expected = [r for r in records if r.expected_gate == "clarify"]
    clarify_triggered = sum(1 for r in clarify_expected if r.initial_status == "needs_clarification")

    len_pairs = [
        (r.improved_answer_chars, r.orig_answer_chars)
        for r in judged
        if r.improved_answer_chars is not None and r.orig_answer_chars is not None
    ]
    if len_pairs:
        avg_imp_len = sum(p[0] for p in len_pairs) / len(len_pairs)
        avg_orig_len = sum(p[1] for p in len_pairs) / len(len_pairs)
        length_str = f"improved {avg_imp_len:.0f} chars vs original {avg_orig_len:.0f} chars"
    else:
        length_str = "N/A (0 judged)"

    def _length_bucket_summary(subset: list[EvalRecord]) -> str:
        sw = sum(1 for r in subset if r.winner == "improved")
        sl = sum(1 for r in subset if r.winner == "original")
        st = sum(1 for r in subset if r.winner == "tie")
        dec = sw + sl
        if dec == 0:
            return f"N/A (0 decisive, {st}T of {len(subset)})"
        return f"{sw / dec * 100.0:.1f}% ({sw}W/{sl}L/{st}T — {dec} decisive of {len(subset)})"

    longer_subset = [
        r
        for r in judged
        if r.improved_answer_chars is not None
        and r.orig_answer_chars is not None
        and r.orig_answer_chars > 0
        and r.improved_answer_chars > r.orig_answer_chars * 1.25
    ]
    matched_subset = [
        r
        for r in judged
        if r.improved_answer_chars is not None
        and r.orig_answer_chars is not None
        and r.orig_answer_chars > 0
        and 0.8 * r.orig_answer_chars <= r.improved_answer_chars <= 1.25 * r.orig_answer_chars
    ]
    longer_win_str = _length_bucket_summary(longer_subset)
    matched_win_str = _length_bucket_summary(matched_subset)

    mismatches = [
        (r, reason)
        for r in records
        if (reason := _routing_mismatch_reason(r, arm=fingerprint.arm)) is not None
    ]
    losses = [r for r in judged if r.winner == "original"]
    errors = [r for r in records if r.winner == "error"]

    lines: list[str] = [
        "# Reframe Evaluation Results",
        "",
        "## Run Fingerprint",
        "",
        f"- **Prompt version:** `{fingerprint.prompt_version}` (`arm={fingerprint.arm}`, `force_improve={fingerprint.force_improve}`)",
        f"- **Length cap:** `{fingerprint.length_cap}` words" if fingerprint.length_cap else "- **Length cap:** `uncapped`",
        f"- **Analyze prompt hash:** `{fingerprint.analyze_prompt_hash}`",
        f"- **Build prompt hash:** `{fingerprint.build_prompt_hash}`",
        f"- **Answer / Judge / Intent hashes:** `{fingerprint.answer_prompt_hash}` / `{fingerprint.judge_prompt_hash}` / `{fingerprint.intent_prompt_hash}`",
        f"- **Queries hash:** `{fingerprint.queries_hash}`",
        f"- **Merge stages:** `{fingerprint.merge_stages}`",
        f"- **Generator:** `{fingerprint.generator_provider}` (`{fingerprint.generator_model}`)",
        f"- **Answerer:** `{fingerprint.answer_provider}` (`{fingerprint.answer_model}`)",
        f"- **Judge:** `{fingerprint.judge_provider}` (`{fingerprint.judge_model}`)",
        f"- **Seed:** `{fingerprint.seed}`",
        "",
        "## Summary Metrics",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Queries evaluated | {total} |",
        (
            f"| Head-to-head improved win rate (excl. ties) | "
            f"{win_rate:.1f}% ({improved_wins} wins, {original_wins} losses, {ties} ties — "
            f"{decisive} decisive of {len(judged)} judged; 95% Wilson CI: "
            f"{ci_low:.1f}%–{ci_high:.1f}%, sign-test p={sign_p:.4f}){confidence_note} |"
        ),
        f"| Judge position flip rate | {flip_str} |",
        f"| Intent preservation (all 3, LLM-judged) | {_format_pct_count(judged_intent_ok, len(judged))} |",
        f"| Language & script preserved (LLM-judged) | {_format_pct_count(lang_ok, len(judged))} |",
        f"| No invented constraints (LLM-judged) | {_format_pct_count(no_inv_ok, len(judged))} |",
        f"| No scope expansion (LLM-judged) | {_format_pct_count(no_exp_ok, len(judged))} |",
        f"| Deterministic lint flags | {len(lint_flagged)}/{len(judged)} (script mismatch: {script_flags}, output placeholder: {placeholder_flags}) |",
        f"| Expected passthrough accuracy | {passthrough_rate:.1f}% ({simple_passed}/{len(simple_expected)}) |",
        f"| Ambiguous clarification trigger rate | {clarify_triggered}/{len(clarify_expected)} |",
        f"| Average answer length (judged queries) | {length_str} |",
        f"| Win rate on >25% longer improved answers | {longer_win_str} |",
        f"| Win rate on length-matched answers (0.8x–1.25x) | {matched_win_str} |",
        f"| Routing mismatches | {len(mismatches)}/{total} |",
        "",
        "## Deterministic Lint Flags",
        "",
    ]

    if lint_flagged:
        lines.extend(
            [
                "| ID | Category | Script Mismatch | Output Placeholder | Query |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for rec in lint_flagged:
            q_escaped = rec.query.replace("|", "\\|").replace("\n", " ")[:70]
            lines.append(
                f"| {rec.id} | {rec.category} | {rec.script_mismatch} | "
                f"{rec.output_placeholder_flag} | {q_escaped} |"
            )
    else:
        lines.append("No deterministic lint flags recorded.")

    lines.extend(["", "## Routing Mismatches", ""])
    if mismatches:
        lines.extend(
            [
                "| ID | Category | Expected | Actual | Query | Issue |",
                "| :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for rec, reason in mismatches:
            q_escaped = rec.query.replace("|", "\\|").replace("\n", " ")[:70]
            lines.append(
                f"| {rec.id} | {rec.category} | {rec.expected_gate} | "
                f"{rec.initial_status} -> {rec.final_status} | {q_escaped} | {reason} |"
            )
    else:
        lines.append("No routing mismatches recorded.")

    lines.extend(["", "## Worst Losses (Original Beat Improved)", ""])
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
            "| ID | Category | Expected | Initial -> Final | Winner | Flip | Intent (L/C/S) | Judge Reason |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for rec in records:
        r_escaped = rec.judge_reason.replace("|", "\\|").replace("\n", " ")
        if rec.final_status == "ok":
            intent_txt = (
                f"{'Y' if rec.intent_preserved else 'N'} "
                f"({'Y' if rec.language_script_preserved else 'N'}/"
                f"{'Y' if rec.no_invented_constraints else 'N'}/"
                f"{'Y' if rec.no_scope_expansion else 'N'})"
            )
            flip_txt = "yes" if rec.judge_flipped else "no"
        else:
            intent_txt = f"n/a ({rec.final_status})"
            flip_txt = "n/a"
        lines.append(
            f"| {rec.id} | {rec.category} | {rec.expected_gate} | "
            f"{rec.initial_status} -> {rec.final_status} | {rec.winner} | {flip_txt} | {intent_txt} | {r_escaped} |"
        )
    lines.append("")
    return "\n".join(lines)


def _compare_fingerprint(
    state_a_text: str,
    state_b_text: str,
    *,
    arm_names: tuple[str, str],
    judge_provider: str,
    judge_model: str,
    seed: int,
) -> dict[str, object]:
    return {
        "state_a_hash": _short_hash(state_a_text),
        "state_b_hash": _short_hash(state_b_text),
        "arm_names": list(arm_names),
        "judge_provider": judge_provider,
        "judge_model": judge_model,
        "judge_prompt_hash": _short_hash(JUDGE_SYSTEM_PROMPT),
        "seed": seed,
    }


def _load_compare_state(
    state_path: Path,
    fingerprint: dict[str, object],
    *,
    reset: bool,
) -> dict[str, dict[str, object]]:
    if reset or not state_path.is_file():
        return {}
    raw = json.loads(state_path.read_text(encoding="utf-8"))
    saved_fp = raw.get("fingerprint")
    if saved_fp != fingerprint:
        raise RuntimeError(
            f"Compare state {state_path} belongs to a different fingerprint; pass --reset to start fresh."
        )
    return {str(r["id"]): r for r in raw.get("records", []) if "id" in r}


def _save_compare_state(
    state_path: Path,
    fingerprint: dict[str, object],
    records: dict[str, dict[str, object]],
) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"fingerprint": fingerprint, "records": list(records.values())}
    state_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _double_judge_with_retry(
    router: LLMRouter,
    judge_provider: str,
    *,
    qid: str,
    request_context: str,
    baseline_answer: str,
    candidate_answer: str,
    first_cand_is_a: bool,
    sleep_on_exhaustion: bool,
    max_short_waits: int,
    sleep_fn: Callable[[float], None],
) -> tuple[str, bool, str]:
    """Run _double_judge_pair with quota-exhaustion sleep/retry."""
    short_waits = 0
    while True:
        try:
            w, reason, _, _, _, _, _, _, flipped = _double_judge_pair(
                router,
                judge_provider,
                request_context=request_context,
                baseline_answer=baseline_answer,
                candidate_answer=candidate_answer,
                first_cand_is_a=first_cand_is_a,
            )
            return w, flipped, reason
        except AllProvidersExhaustedError as exc:
            if not sleep_on_exhaustion:
                raise
            wait_s = exc.retry_after_seconds
            if wait_s <= 60:
                short_waits += 1
                if short_waits > max_short_waits:
                    return "error", False, f"AllProvidersExhaustedError: {exc}"
            print(f"[{qid}] Judge quota exhausted; sleeping {wait_s}s until reset...")
            sleep_fn(wait_s)
        except LLMError as exc:
            return "error", False, f"{type(exc).__name__}: {exc}"


def compare_saved_arms(
    state_a_path: Path,
    state_b_path: Path,
    *,
    queries_path: Path,
    results_path: Path,
    compare_state_path: Path | None = None,
    arm_names: tuple[str, str] = ("full", "naive"),
    seed: int = 42,
    reset: bool = False,
    sleep_on_exhaustion: bool = True,
    max_short_waits: int = 2,
    settings: Settings | None = None,
    router: LLMRouter | None = None,
    sleeper: Callable[[float], None] | None = None,
) -> str:
    """Resumable head-to-head double-judge comparison between two saved arm state files."""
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
    state_a_text = state_a_path.read_text(encoding="utf-8")
    state_b_text = state_b_path.read_text(encoding="utf-8")
    raw_a = json.loads(state_a_text)
    raw_b = json.loads(state_b_text)
    recs_a = {r["id"]: EvalRecord.from_dict(r) for r in raw_a["records"]}
    recs_b = {r["id"]: EvalRecord.from_dict(r) for r in raw_b["records"]}
    items, _ = _load_queries(queries_path)
    rng = random.Random(seed)
    name_a, name_b = arm_names

    judge_cfg = cfg.get_provider(cfg.judge_provider)
    fp = _compare_fingerprint(
        state_a_text,
        state_b_text,
        arm_names=arm_names,
        judge_provider=judge_cfg.name,
        judge_model=judge_cfg.model,
        seed=seed,
    )
    ckpt_path = compare_state_path or results_path.with_name(f".state_{results_path.stem}.json")
    saved = _load_compare_state(ckpt_path, fp, reset=reset)

    rows: list[dict[str, object]] = []
    try:
        for item in items:
            ra = recs_a.get(item.id)
            rb = recs_b.get(item.id)
            if not ra or not rb:
                continue
            ans_a = ra.improved_answer or (
                rb.orig_answer if ra.final_status == "passthrough" else ""
            )
            ans_b = rb.improved_answer or (
                ra.orig_answer if rb.final_status == "passthrough" else ""
            )
            if not ans_a or not ans_b:
                continue

            # Consume one RNG draw per paired item regardless of resume state to preserve A/B order.
            first_cand_is_a = rng.random() < 0.5
            same_gate_ok = (
                ra.final_status == "ok"
                and rb.final_status == "ok"
                and ra.initial_status == rb.initial_status
            )

            if item.id in saved:
                cached_row = dict(saved[item.id])
                cached_row.setdefault("same_gate_ok", same_gate_ok)
                rows.append(cached_row)
                print(f"Comparing {item.id}: already saved ({cached_row['winner']})")
                continue

            req_ctx = (
                f"{item.query}\n\nUser clarification details: {item.sample_answers}"
                if ra.initial_status == "needs_clarification" and item.sample_answers
                else item.query
            )
            if item.fill_in:
                req_ctx = f"{req_ctx}\n\nUser details: {item.fill_in}"

            print(f"Comparing {item.id}: {name_a} vs {name_b}...")
            w, flipped, reason = _double_judge_with_retry(
                active_router,
                cfg.judge_provider,
                qid=item.id,
                request_context=req_ctx,
                baseline_answer=ans_b,
                candidate_answer=ans_a,
                first_cand_is_a=first_cand_is_a,
                sleep_on_exhaustion=sleep_on_exhaustion,
                max_short_waits=max_short_waits,
                sleep_fn=sleep_fn,
            )
            if w == "improved":
                label = name_a
            elif w == "original":
                label = name_b
            elif w == "error":
                label = "error"
            else:
                label = "tie"

            row: dict[str, object] = {
                "id": item.id,
                "category": item.category,
                "winner": label,
                "flipped": flipped,
                "same_gate_ok": same_gate_ok,
                "reason": reason,
            }
            saved[item.id] = row
            _save_compare_state(ckpt_path, fp, saved)
            rows.append(row)
    finally:
        if owns_store:
            store.close()

    def _summarize(
        subset: list[dict[str, object]],
    ) -> tuple[int, int, int, int, float, float, float, float, int]:
        aw = sum(1 for r in subset if r["winner"] == name_a)
        bw = sum(1 for r in subset if r["winner"] == name_b)
        ti = sum(1 for r in subset if r["winner"] == "tie")
        dec = aw + bw
        rt = (aw / dec * 100.0) if dec else 0.0
        lo, hi = wilson_ci_95(aw, dec)
        sp = two_sided_sign_test_p(aw, dec)
        fl = sum(1 for r in subset if r["flipped"])
        return aw, bw, ti, dec, rt, lo, hi, sp, fl

    a_wins, b_wins, ties, decisive, rate, ci_low, ci_high, sign_p, flips = _summarize(rows)
    conf_note = " (low confidence: <30 decisive)" if decisive < 30 else ""

    same_gate_rows = [r for r in rows if r.get("same_gate_ok")]
    sa_w, sb_w, s_ties, s_dec, s_rate, s_lo, s_hi, s_p, _ = _summarize(same_gate_rows)
    s_conf = " (low confidence: <30 decisive)" if s_dec < 30 else ""

    lines = [
        f"# Reframe Head-to-Head Comparison: {name_a} vs {name_b}",
        "",
        f"- **Judge:** `{judge_cfg.name}` (`{judge_cfg.model}`)",
        f"- **Seed:** `{seed}`",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Paired queries compared | {len(rows)} |",
        (
            f"| {name_a} win rate over {name_b} (all paired, excl. ties) | "
            f"{rate:.1f}% ({a_wins} {name_a}, {b_wins} {name_b}, {ties} ties — "
            f"{decisive} decisive; 95% Wilson CI: {ci_low:.1f}%–{ci_high:.1f}%, "
            f"sign-test p={sign_p:.4f}){conf_note} |"
        ),
        (
            f"| {name_a} win rate over {name_b} (shared ok->ok only, excl. ties) | "
            f"{s_rate:.1f}% ({sa_w} {name_a}, {sb_w} {name_b}, {s_ties} ties — "
            f"{s_dec} decisive of {len(same_gate_rows)}; 95% Wilson CI: {s_lo:.1f}%–{s_hi:.1f}%, "
            f"sign-test p={s_p:.4f}){s_conf} |"
        ),
        f"| Judge position flip rate | {_format_pct_count(flips, len(rows), 'pairs')} |",
        "",
        "| ID | Category | Shared ok->ok | Winner | Flip | Judge Reason |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in rows:
        r_esc = str(r["reason"]).replace("|", "\\|").replace("\n", " ")
        gate_txt = "yes" if r.get("same_gate_ok") else "no"
        flip_txt = "yes" if r["flipped"] else "no"
        lines.append(
            f"| {r['id']} | {r['category']} | {gate_txt} | {r['winner']} | {flip_txt} | {r_esc} |"
        )
    lines.append("")
    report = "\n".join(lines)
    results_path.parent.mkdir(parents=True, exist_ok=True)
    results_path.write_text(report, encoding="utf-8")
    return report


def _run_stage_b_with_retry(
    prepared: _PreparedEval,
    router: LLMRouter,
    settings: Settings,
    *,
    sleep_on_exhaustion: bool,
    max_short_waits: int,
    sleep_fn: Callable[[float], None],
) -> EvalRecord:
    short_waits = 0
    while True:
        try:
            return _judge_candidate(prepared, router, settings)
        except AllProvidersExhaustedError as exc:
            if not sleep_on_exhaustion:
                raise
            wait_s = exc.retry_after_seconds
            if wait_s <= 60:
                short_waits += 1
                if short_waits > max_short_waits:
                    return _error_eval_record(
                        prepared.item,
                        judge_reason=f"AllProvidersExhaustedError: {exc}",
                        intent_reason="Evaluation halted after repeated judge provider errors.",
                    )
            print(f"[{prepared.item.id}] Judge quota exhausted; sleeping {wait_s}s until reset...")
            sleep_fn(wait_s)
        except LLMError as exc:
            return _error_eval_record(
                prepared.item,
                judge_reason=f"{type(exc).__name__}: {exc}",
                intent_reason="Evaluation error during judging.",
            )


def run_evaluation(
    *,
    queries_path: Path = DEFAULT_QUERIES_PATH,
    state_path: Path = DEFAULT_STATE_PATH,
    results_path: Path = DEFAULT_RESULTS_PATH,
    limit: int | None = None,
    ids: list[str] | None = None,
    arm: EvalArm = "full",
    force_improve: bool = False,
    length_cap: int | None = 400,
    use_cache: bool = True,
    reset: bool = False,
    sleep_on_exhaustion: bool = True,
    max_short_waits: int = 2,
    seed: int = 42,
    settings: Settings | None = None,
    router: LLMRouter | None = None,
    sleeper: Callable[[float], None] | None = None,
) -> list[EvalRecord]:
    """Run resumable evaluation over queries.json and write results markdown."""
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
    items, queries_hash = _load_queries(queries_path, limit=limit, ids=ids)
    fingerprint = build_fingerprint(
        cfg,
        seed,
        queries_hash=queries_hash,
        arm=arm,
        force_improve=force_improve,
        length_cap=length_cap,
    )
    state = _load_state(state_path, fingerprint, reset=reset)
    pending: tuple[EvalQueryItem, Future[EvalRecord]] | None = None

    def _drain_pending() -> None:
        nonlocal pending
        if pending is None:
            return
        prev_item, fut = pending
        pending = None
        record = fut.result()
        state[prev_item.id] = record
        _save_state(state_path, fingerprint, state)
        print(
            f"  -> [{record.id}] status={record.initial_status}->{record.final_status} "
            f"winner={record.winner} intent={record.intent_preserved}"
        )

    try:
        with ThreadPoolExecutor(max_workers=1) as judge_pool:
            for idx, item in enumerate(items, start=1):
                if item.id in state:
                    print(f"[{idx}/{len(items)}] {item.id}: already saved ({state[item.id].winner})")
                    continue

                short_waits = 0
                while True:
                    try:
                        print(f"[{idx}/{len(items)}] Running {item.id} ({item.category}, arm={arm})...")
                        outcome = _prepare_candidate(
                            item,
                            active_router,
                            cfg,
                            arm=arm,
                            force_improve=force_improve,
                            length_cap=length_cap,
                            use_cache=use_cache,
                            rng=rng,
                        )
                        if isinstance(outcome, EvalRecord):
                            state[item.id] = outcome
                            _save_state(state_path, fingerprint, state)
                            print(
                                f"  -> [{outcome.id}] status={outcome.initial_status}->{outcome.final_status} "
                                f"winner={outcome.winner} intent={outcome.intent_preserved}"
                            )
                        else:
                            # Overlap Groq judging/intent for item i with Gemini Stage A for item i+1.
                            _drain_pending()
                            pending = (
                                item,
                                judge_pool.submit(
                                    _run_stage_b_with_retry,
                                    outcome,
                                    active_router,
                                    cfg,
                                    sleep_on_exhaustion=sleep_on_exhaustion,
                                    max_short_waits=max_short_waits,
                                    sleep_fn=sleep_fn,
                                ),
                            )
                        break
                    except AllProvidersExhaustedError as exc:
                        _save_state(state_path, fingerprint, state)
                        if not sleep_on_exhaustion:
                            raise
                        wait_s = exc.retry_after_seconds
                        if wait_s <= 60:
                            short_waits += 1
                            if short_waits > max_short_waits:
                                state[item.id] = _error_eval_record(
                                    item,
                                    judge_reason=f"AllProvidersExhaustedError: {exc}",
                                    intent_reason="Evaluation halted after repeated provider errors.",
                                )
                                _save_state(state_path, fingerprint, state)
                                print(f"  -> halted after repeated exhaustion: {exc}")
                                break
                        print(f"Daily/rate quota exhausted; sleeping {wait_s}s until reset...")
                        sleep_fn(wait_s)
                    except LLMError as exc:
                        state[item.id] = _error_eval_record(
                            item,
                            judge_reason=f"{type(exc).__name__}: {exc}",
                            intent_reason="Evaluation error.",
                        )
                        _save_state(state_path, fingerprint, state)
                        print(f"  -> error: {exc}")
                        break

            _drain_pending()

        ordered_records = [state[item.id] for item in items if item.id in state]
        results_path.parent.mkdir(parents=True, exist_ok=True)
        results_path.write_text(
            render_results_markdown(ordered_records, fingerprint),
            encoding="utf-8",
        )
        return ordered_records
    finally:
        if pending is not None:
            wait([pending[1]])
        if owns_store:
            store.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Reframe evaluation harness.")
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
    parser.add_argument(
        "--arm",
        choices=["full", "merged", "naive"],
        default="full",
        help="Which prompt-improvement arm to evaluate against raw queries.",
    )
    parser.add_argument(
        "--force-improve",
        action="store_true",
        help="Bypass passthrough/clarification gate to force Stage 2 on selected queries.",
    )
    parser.add_argument(
        "--length-cap",
        type=int,
        default=400,
        help="Symmetric word cap for both answer arms (0 disables cap).",
    )
    parser.add_argument(
        "--compare-states",
        nargs=2,
        type=Path,
        default=None,
        metavar=("STATE_A", "STATE_B"),
        help="Double-judge two saved arm state files head-to-head instead of running a new arm.",
    )
    parser.add_argument(
        "--arm-names",
        nargs=2,
        default=["full", "naive"],
        metavar=("NAME_A", "NAME_B"),
        help="Labels for --compare-states.",
    )
    parser.add_argument(
        "--compare-state",
        type=Path,
        default=None,
        help="Optional checkpoint JSON path for --compare-states.",
    )
    parser.add_argument("--no-cache", action="store_true", help="Bypass SQLite LLM cache.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Discard existing state file if starting a fresh fingerprinted run.",
    )
    parser.add_argument(
        "--generator-provider",
        type=str,
        default="gemini",
        help="Strict generator provider (no fallback). Default: gemini.",
    )
    parser.add_argument(
        "--generator-model",
        type=str,
        default="gemini-3.5-flash-lite",
        help="Exact model ID for generator provider. Default: gemini-3.5-flash-lite.",
    )
    parser.add_argument(
        "--answer-provider",
        type=str,
        default="gemini",
        help="Strict answerer provider (no fallback). Default: gemini.",
    )
    parser.add_argument(
        "--answer-model",
        type=str,
        default="gemini-3.5-flash-lite",
        help="Exact model ID for answerer provider. Default: gemini-3.5-flash-lite.",
    )
    parser.add_argument(
        "--judge-provider",
        type=str,
        default="groq",
        help="Strict judge provider (no fallback). Default: groq.",
    )
    parser.add_argument(
        "--judge-model",
        type=str,
        default="openai/gpt-oss-120b",
        help="Exact model ID for judge provider. Default: openai/gpt-oss-120b.",
    )
    parser.add_argument(
        "--sleep-on-exhaustion",
        action="store_true",
        help="Sleep and retry when quota is exhausted instead of stopping immediately.",
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    base_cfg = load_settings()
    providers = dict(base_cfg.providers)
    gen_name = args.generator_provider.strip().lower()
    ans_name = args.answer_provider.strip().lower()
    judge_name = args.judge_provider.strip().lower()
    for role, pname in (
        ("Generator", gen_name),
        ("Answer", ans_name),
        ("Judge", judge_name),
    ):
        if pname not in providers or not providers[pname].is_configured:
            raise SystemExit(
                f"{role} provider {pname!r} is not configured in .env; stopping (no fallback)."
            )
    providers[gen_name] = providers[gen_name].model_copy(update={"model": args.generator_model})
    providers[ans_name] = providers[ans_name].model_copy(update={"model": args.answer_model})
    providers[judge_name] = providers[judge_name].model_copy(update={"model": args.judge_model})
    eval_cfg = base_cfg.model_copy(
        update={
            "primary_provider": gen_name,
            "answer_provider": ans_name,
            "judge_provider": judge_name,
            "fallback_providers": [],
            "providers": providers,
        }
    )

    if args.compare_states:
        compare_saved_arms(
            args.compare_states[0],
            args.compare_states[1],
            queries_path=args.queries,
            results_path=args.results,
            compare_state_path=args.compare_state,
            arm_names=(args.arm_names[0], args.arm_names[1]),
            seed=args.seed,
            reset=args.reset,
            sleep_on_exhaustion=args.sleep_on_exhaustion,
            settings=eval_cfg,
        )
        print(f"Wrote comparison report to {args.results}")
        return

    ids = [part.strip() for part in args.ids.split(",") if part.strip()] if args.ids else None
    length_cap = args.length_cap if args.length_cap > 0 else None
    run_evaluation(
        queries_path=args.queries,
        state_path=args.state,
        results_path=args.results,
        limit=args.limit,
        ids=ids,
        arm=args.arm,
        force_improve=args.force_improve,
        length_cap=length_cap,
        use_cache=not args.no_cache,
        reset=args.reset,
        sleep_on_exhaustion=args.sleep_on_exhaustion,
        seed=args.seed,
        settings=eval_cfg,
    )
    print(f"Wrote evaluation report to {args.results}")


if __name__ == "__main__":
    main()
