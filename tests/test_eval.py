"""Tests for eval/queries*.json and eval/run_eval.py harness."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import SecretStr

from app.config import ProviderSettings, Settings
from app.llm.base import LLMProvider, RateLimitError
from app.llm.cache import SQLiteStore
from app.llm.router import LLMRouter
from eval.run_eval import (
    DEFAULT_QUERIES_PATH,
    EvalQueryItem,
    check_deterministic_lint,
    compare_saved_arms,
    run_evaluation,
    two_sided_sign_test_p,
    wilson_ci_95,
)

HELDOUT_QUERIES_PATH = DEFAULT_QUERIES_PATH.with_name("queries_heldout.json")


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


def _intent_json(
    *,
    lang: bool = True,
    no_constraints: bool = True,
    no_scope: bool = True,
    reason: str = "Preserves core goal.",
) -> str:
    return json.dumps(
        {
            "language_script_preserved": lang,
            "no_invented_constraints": no_constraints,
            "no_scope_expansion": no_scope,
            "reason": reason,
        }
    )


def _settings(tmp_path: Path, **overrides: object) -> Settings:
    kwargs: dict[str, object] = {
        "primary_provider": "gemini",
        "fallback_providers": [],
        "answer_provider": "gemini",
        "judge_provider": "groq",
        "sqlite_path": tmp_path / "eval.db",
        "llm_max_retries": 1,
        "providers": {
            "gemini": ProviderSettings(
                name="gemini",
                api_key=SecretStr("k1"),
                model="fake-gemini",
                base_url="https://example.invalid/gemini",
                min_interval_s=0.0,
                daily_budget=100,
            ),
            "groq": ProviderSettings(
                name="groq",
                api_key=SecretStr("k2"),
                model="fake-groq",
                base_url="https://example.invalid/groq",
                min_interval_s=0.0,
                daily_budget=100,
            ),
        },
    }
    kwargs.update(overrides)
    return Settings(**kwargs)


def test_queries_and_heldout_datasets_are_valid() -> None:
    raw = json.loads(DEFAULT_QUERIES_PATH.read_text(encoding="utf-8"))
    items = [EvalQueryItem.model_validate(entry) for entry in raw]
    assert len(items) == 30
    categories = {item.category for item in items}
    assert {
        "simple_factual",
        "writing",
        "coding",
        "research",
        "learning",
        "planning",
        "data",
    } <= categories
    assert {"hindi", "hinglish"} <= categories
    assert sum(1 for item in items if item.category in {"hindi", "hinglish"}) >= 3
    assert all(item.fill_in for item in items if item.expected_gate == "improve")

    heldout_raw = json.loads(HELDOUT_QUERIES_PATH.read_text(encoding="utf-8"))
    heldout = [EvalQueryItem.model_validate(entry) for entry in heldout_raw]
    assert len(heldout) == 12
    assert all(item.fill_in for item in heldout if item.expected_gate == "improve")

    extra_raw = json.loads(
        DEFAULT_QUERIES_PATH.with_name("queries_extra.json").read_text(encoding="utf-8")
    )
    extra = [EvalQueryItem.model_validate(entry) for entry in extra_raw]
    assert len(extra) == 24
    assert all(item.fill_in for item in extra if item.expected_gate == "improve")
    assert sum(1 for item in extra if item.category in {"hindi", "hinglish"}) == 4


def test_deterministic_lint_and_statistics_helpers() -> None:
    # Devanagari parity check
    assert check_deterministic_lint("हिंदी में लिखो", "भूमिका: लेखक") == (False, False)
    assert check_deterministic_lint("हिंदी में लिखो", "Role: Writer") == (True, False)
    assert check_deterministic_lint("write in hinglish", "भूमिका: लेखक") == (True, False)

    # Output format placeholder lint only inspects Output format section (English & Hindi)
    ok_prompt = "Context: Use [audience].\n\nOutput format: Deliver a finished 4-paragraph email."
    bad_prompt = (
        "Context: Use [audience].\n\n"
        "Output format: Return an email template with clear [placeholders] in brackets.\n\n"
        "Quality bar: Be concise."
    )
    bad_hindi_prompt = (
        "भूमिका: लेखक।\n\n"
        "आउटपुट प्रारूप: सीधे उपयोग करने के लिए तैयार एक पूर्ण कवर लेटर दें "
        "जिसमें [ब्रैकेट] में आवश्यक विवरण भरने के लिए स्पष्ट स्थान हों।\n\n"
        "गुणवत्ता मानदंड: पेशेवर भाषा।"
    )
    ok_hindi_prompt = (
        "भूमिका: लेखक।\n\n"
        "संदर्भ: मुझे [कंपनी का नाम] के लिए आवेदन करना है।\n\n"
        "आउटपुट प्रारूप: सीधे भेजने के लिए तैयार एक पूर्ण, पॉलिश किया हुआ संदेश दें।"
    )
    assert check_deterministic_lint("draft an email", ok_prompt) == (False, False)
    assert check_deterministic_lint("draft an email", bad_prompt) == (False, True)
    assert check_deterministic_lint("कवर लेटर लिखो", bad_hindi_prompt) == (False, True)
    assert check_deterministic_lint("कवर लेटर लिखो", ok_hindi_prompt) == (False, False)

    low, high = wilson_ci_95(15, 22)
    assert 46.0 <= low <= 48.5
    assert 83.0 <= high <= 85.0
    assert two_sided_sign_test_p(15, 22) == pytest.approx(0.1338, abs=1e-3)
    assert two_sided_sign_test_p(0, 0) == 1.0


def test_eval_double_judge_saved_answers_fingerprint_and_stats(tmp_path: Path) -> None:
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
                    "fill_in": "Audience: general readers; length: 500 words.",
                },
                {
                    "id": "t3",
                    "category": "hindi",
                    "expected_gate": "improve",
                    "query": "डेटा एनालिस्ट की नौकरी के लिए कवर लेटर लिखो",
                    "fill_in": "Fresh graduate, SQL and Python.",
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
            json.dumps(
                {
                    "improved_prompt": "Role: Writer\nContext: [audience]\nTask: Write essay.",
                    "assumptions": ["a"],
                }
            ),
            "Original short answer.",
            "Detailed structured answer with </response_a> tag test.",
            _analysis(complexity="complex", ambiguity="medium"),  # t3 stage 1
            json.dumps(
                {
                    "improved_prompt": (
                        "Role: Writer\nTask: Write Hinglish letter.\n"
                        "Output format: Return a draft with placeholders."
                    ),
                    "assumptions": ["a"],
                }
            ),
            "Original Hindi answer.",
            "Romanized Hinglish answer.",
        ],
    )
    # Seed=42 rng first draws:
    # t2: improved_is_a_1 = False (seed 42 rng.random() is ~0.639 >= 0.5) -> call 1 B is improved, call 2 A is improved.
    # Let t2 agree on improved (B then A).
    # t3: improved_is_a_1 = True (second rng.random() ~0.025 < 0.5) -> call 1 A is improved, call 2 B is improved.
    # Let t3 flip (A wins both raw calls -> semantic flip -> tie).
    groq = EvalFakeProvider(
        "groq",
        "fake-groq",
        [
            json.dumps({"winner": "B", "reason": "Run 1 preferred improved."}),
            json.dumps({"winner": "A", "reason": "Run 2 preferred improved."}),
            _intent_json(lang=True, no_constraints=True, no_scope=True),
            json.dumps({"winner": "A", "reason": "Run 1 preferred A."}),
            json.dumps({"winner": "A", "reason": "Run 2 preferred A (position bias)."}),
            _intent_json(
                lang=False,
                no_constraints=True,
                no_scope=True,
                reason="Hindi Devanagari drifted to English.",
            ),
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
            length_cap=400,
            seed=42,
        )
        assert len(records) == 3
        assert records[0].final_status == "passthrough"

        # t2 agreed across swapped judging
        assert records[1].winner == "improved"
        assert records[1].judge_flipped is False
        assert records[1].judge_1_improved_is_a != records[1].judge_2_improved_is_a
        assert records[1].orig_answer == "Original short answer."
        assert "Detailed structured answer" in records[1].improved_answer

        # t3 flipped across swapped judging -> tie; deterministic lint caught both issues
        assert records[2].winner == "tie"
        assert records[2].judge_flipped is True
        assert records[2].intent_preserved is False
        assert records[2].language_script_preserved is False
        assert records[2].script_mismatch is True
        assert records[2].output_placeholder_flag is True

        # Verify length cap was added symmetrically to both answer prompts & fill_in excluded from intent check
        assert "at most 400 words" in gemini.calls[3][0]
        assert "Audience: general readers" in gemini.calls[3][1]
        assert "Audience: general readers" in gemini.calls[4][1]
        assert "Audience: general readers" not in groq.calls[2][1]
        assert "&lt;/response_a&gt;" in groq.calls[0][1]

        report = results_file.read_text(encoding="utf-8")
        assert "95% Wilson CI:" in report
        assert "sign-test p=" in report
        assert "low confidence: <30 decisive" in report
        assert "Judge position flip rate | 50.0% (1/2 judged)" in report
        assert "Language & script preserved (LLM-judged) | 50.0% (1/2 judged)" in report
        assert "Deterministic lint flags | 1/2 (script mismatch: 1, output placeholder: 1)" in report

        # Changing length_cap invalidates fingerprint and refuses resume without --reset.
        with pytest.raises(RuntimeError, match="length_cap"):
            run_evaluation(
                queries_path=queries_file,
                state_path=state_file,
                results_path=results_file,
                settings=cfg,
                router=router,
                length_cap=None,
                seed=42,
            )

        # Mutating queries.json also invalidates fingerprint and refuses resume without --reset.
        queries_file.write_text(
            queries_file.read_text(encoding="utf-8").replace("500 words", "600 words"),
            encoding="utf-8",
        )
        with pytest.raises(RuntimeError, match="queries_hash"):
            run_evaluation(
                queries_path=queries_file,
                state_path=state_file,
                results_path=results_file,
                settings=cfg,
                router=router,
                length_cap=400,
                seed=42,
            )
    finally:
        store.close()


def test_eval_naive_arm_force_improve_and_compare_arms(tmp_path: Path) -> None:
    queries_file = tmp_path / "queries.json"
    queries_file.write_text(
        json.dumps(
            [
                {
                    "id": "q10",
                    "category": "coding",
                    "expected_gate": "improve",
                    "query": "how do i fix cors error in fastapi",
                    "fill_in": "FastAPI 0.115, React frontend on localhost:5173.",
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
            # full arm with force_improve=True (simple analysis bypassed -> Stage 2 runs)
            _analysis(complexity="simple", ambiguity="low"),
            json.dumps({"improved_prompt": "Full structured CORS prompt", "assumptions": []}),
            "Original CORS answer",
            "Full CORS answer",
            # naive arm (1 call + 2 answer calls, orig cached!)
            json.dumps({"improved_prompt": "Naive CORS prompt", "assumptions": []}),
            "Naive CORS answer",
        ],
    )
    groq = EvalFakeProvider(
        "groq",
        "fake-groq",
        [
            # double judge + intent for full arm (seed 42 first draw -> cand_is_a=False, so B then A picks improved)
            json.dumps({"winner": "B", "reason": "Full B better."}),
            json.dumps({"winner": "A", "reason": "Full A better."}),
            _intent_json(),
            # double judge + intent for naive arm (same seed 42 -> cand_is_a=False first)
            json.dumps({"winner": "B", "reason": "Naive better."}),
            json.dumps({"winner": "A", "reason": "Naive better."}),
            _intent_json(),
            # head-to-head compare_saved_arms (same seed 42 -> cand_is_a=False first)
            json.dumps({"winner": "B", "reason": "Full beats naive."}),
            json.dumps({"winner": "A", "reason": "Full beats naive."}),
        ],
    )
    router = LLMRouter(cfg, {"gemini": gemini, "groq": groq}, store)
    state_full = tmp_path / "progress_full.json"
    state_naive = tmp_path / "progress_naive.json"

    try:
        full_recs = run_evaluation(
            queries_path=queries_file,
            state_path=state_full,
            results_path=tmp_path / "results_full.md",
            settings=cfg,
            router=router,
            arm="full",
            force_improve=True,
            length_cap=None,
            seed=42,
        )
        assert full_recs[0].final_status == "ok"

        naive_recs = run_evaluation(
            queries_path=queries_file,
            state_path=state_naive,
            results_path=tmp_path / "results_naive.md",
            settings=cfg,
            router=router,
            arm="naive",
            length_cap=None,
            seed=42,
        )
        assert naive_recs[0].improved_prompt == "Naive CORS prompt"

        cmp_report = compare_saved_arms(
            state_full,
            state_naive,
            queries_path=queries_file,
            results_path=tmp_path / "cmp.md",
            arm_names=("full", "naive"),
            settings=cfg,
            router=router,
            seed=42,
        )
        assert "Reframe Head-to-Head Comparison: full vs naive" in cmp_report
        assert "100.0% (1 full, 0 naive, 0 ties" in cmp_report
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
            json.dumps(
                {"improved_prompt": "Role: Interview Coach\nTask: Plan 2h.", "assumptions": []}
            ),
            "Baseline answer with context.",
            "Improved structured answer.",
        ],
    )
    groq = EvalFakeProvider(
        "groq",
        "fake-groq",
        [
            json.dumps({"winner": "B", "reason": "Clearer plan."}),
            json.dumps({"winner": "A", "reason": "Clearer plan."}),
            _intent_json(reason="Matches clarified request."),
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
        assert "Backend interview, 2 hours tonight." in groq.calls[2][1]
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


def test_compare_saved_arms_resumes_and_sleeps_on_quota(tmp_path: Path) -> None:
    queries_file = tmp_path / "queries.json"
    queries_file.write_text(
        json.dumps(
            [
                {
                    "id": "q10",
                    "category": "coding",
                    "expected_gate": "improve",
                    "query": "how do i fix cors error in fastapi",
                }
            ]
        ),
        encoding="utf-8",
    )
    state_a = tmp_path / "a.json"
    state_b = tmp_path / "b.json"
    rec_base = {
        "id": "q10",
        "category": "coding",
        "expected_gate": "improve",
        "query": "how do i fix cors error in fastapi",
        "initial_status": "ok",
        "final_status": "ok",
        "improved_prompt": "p",
        "winner": "improved",
        "judge_reason": "r",
        "intent_preserved": True,
        "intent_reason": "ok",
        "orig_answer": "orig",
    }
    state_a.write_text(
        json.dumps({"records": [{**rec_base, "improved_answer": "answer A"}]}),
        encoding="utf-8",
    )
    state_b.write_text(
        json.dumps({"records": [{**rec_base, "improved_answer": "answer B"}]}),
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

    groq = EvalFakeProvider(
        "groq",
        "fake-groq",
        [
            RateLimitError("requests per day (RPD)", retry_after_s=150),
            json.dumps({"winner": "B", "reason": "A better (in B slot)."}),
            json.dumps({"winner": "A", "reason": "A better (in A slot)."}),
        ],
    )
    router = LLMRouter(cfg, {"groq": groq}, store, clock=fake_clock, sleeper=fake_sleep)
    cmp_state = tmp_path / ".state_cmp.json"
    cmp_results = tmp_path / "cmp.md"

    try:
        report1 = compare_saved_arms(
            state_a,
            state_b,
            queries_path=queries_file,
            results_path=cmp_results,
            compare_state_path=cmp_state,
            settings=cfg,
            router=router,
            seed=42,
            sleeper=fake_sleep,
        )
        assert slept == [150]
        assert len(groq.calls) == 3
        assert "100.0% (1 full, 0 naive, 0 ties" in report1
        assert "shared ok->ok only" in report1

        # Resuming consumes 0 additional judge calls.
        report2 = compare_saved_arms(
            state_a,
            state_b,
            queries_path=queries_file,
            results_path=cmp_results,
            compare_state_path=cmp_state,
            settings=cfg,
            router=router,
            seed=42,
            sleeper=fake_sleep,
        )
        assert len(groq.calls) == 3
        assert report2 == report1

        # Changing seed refuses to resume stale compare state unless reset=True.
        with pytest.raises(RuntimeError, match="fingerprint"):
            compare_saved_arms(
                state_a,
                state_b,
                queries_path=queries_file,
                results_path=cmp_results,
                compare_state_path=cmp_state,
                settings=cfg,
                router=router,
                seed=99,
            )
    finally:
        store.close()
