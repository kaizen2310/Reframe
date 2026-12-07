"""Tests for eval/queries.json structure and eval/run_eval.py harness."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import SecretStr

from app.config import ProviderSettings, Settings
from app.llm.base import LLMProvider, RateLimitError
from app.llm.cache import SQLiteStore
from app.llm.router import LLMRouter
from eval.run_eval import DEFAULT_QUERIES_PATH, EvalQueryItem, run_evaluation


class EvalFakeProvider(LLMProvider):
    """Fake provider supporting generator, answerer, and judge roles in tests."""

    def __init__(self, name: str, model: str, responses: list[object]) -> None:
        self.name = name
        self.model = model
        self._responses = list(responses)
        self.calls: list[tuple[str, str, bool]] = []

    def complete(self, system: str, user: str, json_mode: bool = False) -> str:
        self.calls.append((system, user, json_mode))
        if not self._responses:
            raise AssertionError(f"EvalFakeProvider {self.name} ran out of responses")
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return str(item)


def _analysis(complexity: str = "complex", ambiguity: str = "medium", questions=None) -> str:
    return json.dumps(
        {
            "task_type": "writing",
            "core_goal": "Write clearly.",
            "domain": "general",
            "audience_level": "unknown",
            "implicit_needs": ["structure"],
            "constraints": [],
            "missing_info": ["audience"],
            "complexity": complexity,
            "ambiguity": ambiguity,
            "clarifying_questions": questions or [],
            "desired_output": "essay",
        }
    )


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        primary_provider="gemini",
        fallback_providers=[],
        answer_provider="gemini",
        judge_provider="groq",
        sqlite_path=tmp_path / "eval.db",
        llm_max_retries=1,
        providers={
            "gemini": ProviderSettings(
                name="gemini",
                api_key=SecretStr("k1"),
                model="fake-gemini",
                base_url="https://example.invalid/gemini",
                min_interval_s=0.0,
                daily_budget=50,
            ),
            "groq": ProviderSettings(
                name="groq",
                api_key=SecretStr("k2"),
                model="fake-groq",
                base_url="https://example.invalid/groq",
                min_interval_s=0.0,
                daily_budget=50,
            ),
        },
    )


def test_queries_json_has_30_diverse_queries_including_hindi_hinglish() -> None:
    raw = json.loads(DEFAULT_QUERIES_PATH.read_text(encoding="utf-8"))
    items = [EvalQueryItem.model_validate(entry) for entry in raw]
    assert len(items) == 30
    categories = {item.category for item in items}
    assert {"simple_factual", "writing", "coding", "research", "learning", "planning", "data"} <= categories
    assert {"hindi", "hinglish"} <= categories
    assert sum(1 for item in items if item.category in {"hindi", "hinglish"}) >= 3


def test_eval_harness_resumes_and_writes_results_markdown(tmp_path: Path) -> None:
    queries_file = tmp_path / "queries.json"
    queries_file.write_text(
        json.dumps(
            [
                {
                    "id": "t1",
                    "category": "simple_factual",
                    "expected_gate": "passthrough",
                    "query": "What is the capital of France?",
                },
                {
                    "id": "t2",
                    "category": "writing",
                    "expected_gate": "improve",
                    "query": "write about climate change",
                },
            ]
        ),
        encoding="utf-8",
    )

    cfg = _settings(tmp_path)
    store = SQLiteStore(cfg.sqlite_path)
    gemini = EvalFakeProvider(
        "gemini",
        "fake-gemini",
        [
            _analysis(complexity="simple", ambiguity="low"),  # t1 stage 1
            _analysis(complexity="complex", ambiguity="medium"),  # t2 stage 1
            json.dumps({"improved_prompt": "Role: Writer\nTask: Write essay.", "assumptions": ["a"]}),
            "Original short answer.",
            "Detailed structured answer.",
        ],
    )
    # Seed=42 with random.Random(42).random() = 0.6394 (>= 0.5 -> improved is B).
    groq = EvalFakeProvider(
        "groq",
        "fake-groq",
        [
            json.dumps({"winner": "B", "reason": "Response B is much clearer."}),
            json.dumps({"intent_preserved": True, "reason": "Preserves topic."}),
        ],
    )
    router = LLMRouter(cfg, {"gemini": gemini, "groq": groq}, store)

    state_file = tmp_path / "progress.json"
    results_file = tmp_path / "results.md"

    try:
        records = run_evaluation(
            queries_path=queries_file,
            state_path=state_file,
            results_path=results_file,
            settings=cfg,
            router=router,
            seed=42,
        )
        assert len(records) == 2
        assert records[0].final_status == "passthrough"
        assert records[1].winner == "improved"

        report = results_file.read_text(encoding="utf-8")
        assert "100.0%" in report
        assert "Expected passthrough accuracy" in report

        # Re-running with existing progress file makes zero new provider calls.
        calls_before = len(gemini.calls) + len(groq.calls)
        resumed = run_evaluation(
            queries_path=queries_file,
            state_path=state_file,
            results_path=results_file,
            settings=cfg,
            router=router,
            seed=42,
        )
        assert len(resumed) == 2
        assert len(gemini.calls) + len(groq.calls) == calls_before
    finally:
        store.close()


def test_eval_clarification_includes_sample_answers_in_baseline(tmp_path: Path) -> None:
    queries_file = tmp_path / "queries.json"
    queries_file.write_text(
        json.dumps(
            [
                {
                    "id": "c1",
                    "category": "ambiguous",
                    "expected_gate": "clarify",
                    "query": "help me prepare for tomorrow",
                    "sample_answers": "Backend interview, 2 hours tonight.",
                }
            ]
        ),
        encoding="utf-8",
    )

    cfg = _settings(tmp_path)
    store = SQLiteStore(cfg.sqlite_path)
    gemini = EvalFakeProvider(
        "gemini",
        "fake-gemini",
        [
            _analysis(complexity="complex", ambiguity="high", questions=["What event?"]),
            json.dumps({"improved_prompt": "Role: Interview Coach\nTask: Plan 2h.", "assumptions": []}),
            "Baseline answer with context.",
            "Improved structured answer.",
        ],
    )
    groq = EvalFakeProvider(
        "groq",
        "fake-groq",
        [
            json.dumps({"winner": "B", "reason": "Clearer plan."}),
            json.dumps({"intent_preserved": True, "reason": "Matches clarified request."}),
        ],
    )
    router = LLMRouter(cfg, {"gemini": gemini, "groq": groq}, store)

    try:
        records = run_evaluation(
            queries_path=queries_file,
            state_path=tmp_path / "progress.json",
            results_path=tmp_path / "results.md",
            settings=cfg,
            router=router,
            seed=42,
        )
        assert records[0].winner == "improved"
        assert "Backend interview, 2 hours tonight." in gemini.calls[2][1]
        assert "Backend interview, 2 hours tonight." in groq.calls[0][1]
        assert "Backend interview, 2 hours tonight." in groq.calls[1][1]
    finally:
        store.close()


def test_eval_sleeps_and_continues_on_quota_exhaustion(tmp_path: Path) -> None:
    queries_file = tmp_path / "queries.json"
    queries_file.write_text(
        json.dumps(
            [
                {
                    "id": "t1",
                    "category": "simple_factual",
                    "expected_gate": "passthrough",
                    "query": "What is the capital of France?",
                }
            ]
        ),
        encoding="utf-8",
    )

    cfg = _settings(tmp_path)
    store = SQLiteStore(cfg.sqlite_path)
    now = [100.0]
    slept: list[float] = []

    def fake_clock() -> float:
        return now[0]

    def fake_sleep(seconds: float) -> None:
        slept.append(seconds)
        now[0] += seconds

    gemini = EvalFakeProvider(
        "gemini",
        "fake-gemini",
        [
            RateLimitError("daily/window rate limit", retry_after_s=123),
            _analysis(complexity="simple", ambiguity="low"),
        ],
    )
    router = LLMRouter(cfg, {"gemini": gemini}, store, clock=fake_clock, sleeper=fake_sleep)

    try:
        records = run_evaluation(
            queries_path=queries_file,
            state_path=tmp_path / "progress.json",
            results_path=tmp_path / "results.md",
            settings=cfg,
            router=router,
            sleeper=fake_sleep,
        )
        assert slept == [123]
        assert len(records) == 1
        assert records[0].final_status == "passthrough"
    finally:
        store.close()
