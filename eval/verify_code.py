"""Deterministic code-execution verifier for saved coding evaluation answers.

Usage:
    uv run python eval/verify_code.py --state eval/progress.json
    uv run python eval/verify_code.py --state eval/progress_v6_heldout.json --ids h03
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sqlite3
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

SUPPORTED_CODING_IDS = ("q09", "q11", "q12", "h03")

_EXPLICIT_PYTHON_FENCE_RE = re.compile(
    r"```(?:python|py)\s*\r?\n(.*?)```",
    re.IGNORECASE | re.DOTALL,
)
_ANY_FENCE_RE = re.compile(
    r"```(?:\w+)?\s*\r?\n(.*?)```",
    re.IGNORECASE | re.DOTALL,
)
_SQL_FENCE_RE = re.compile(
    r"```sql\s*\r?\n(.*?)```",
    re.IGNORECASE | re.DOTALL,
)

# Subprocess harness executed in isolation for each extracted answer arm.
_SUBPROCESS_HARNESS = r"""
import ast
import functools
import inspect
import json
import re
import sys
import time
from unittest.mock import patch

payload = json.loads(sys.stdin.read())
qid = payload["qid"]
blocks = payload["blocks"]

result = {
    "syntax_ok": True,
    "syntax_error": None,
    "tests_passed": 0,
    "tests_total": 0,
    "failures": [],
}

if not blocks:
    result["syntax_ok"] = False
    result["syntax_error"] = "No Python code block found in answer."
    print(json.dumps(result))
    sys.exit(0)

# 1. Check AST syntax across every extracted Python block (catches broken usage examples too).
parsed_blocks = []
for idx, block in enumerate(blocks, start=1):
    try:
        tree = ast.parse(block)
        parsed_blocks.append((idx, block, tree))
    except SyntaxError as exc:
        result["syntax_ok"] = False
        result["syntax_error"] = f"Block {idx} SyntaxError at line {exc.lineno}: {exc.msg}"
        result["failures"].append(result["syntax_error"])
        print(json.dumps(result))
        sys.exit(0)

# Pick the primary block defining a function (prefer the first block with a top-level def).
target_block = blocks[0]
for _, block, tree in parsed_blocks:
    if any(isinstance(node, ast.FunctionDef) for node in tree.body):
        target_block = block
        break

# Strip `if __name__ == "__main__":` before exec so example drivers don't run or block.
tree = ast.parse(target_block)
filtered_body = []
for node in tree.body:
    if isinstance(node, ast.If):
        test_src = ast.unparse(node.test)
        if "__name__" in test_src and "__main__" in test_src:
            continue
    filtered_body.append(node)
tree.body = filtered_body
ast.fix_missing_locations(tree)

ns: dict[str, object] = {"__name__": "verified_module"}
try:
    exec(compile(tree, "<extracted>", "exec"), ns)
except Exception as exc:
    result["failures"].append(f"Module import/exec failed: {type(exc).__name__}: {exc}")
    print(json.dumps(result))
    sys.exit(0)


def _find_fn(candidates, predicate=None):
    for name in candidates:
        obj = ns.get(name)
        if callable(obj):
            return obj
    for name, obj in ns.items():
        if name.startswith("_") or not callable(obj) or inspect.isclass(obj):
            continue
        if getattr(obj, "__module__", None) != "verified_module" and getattr(obj, "__module__", None) is not None:
            # Allow functions defined via exec (their __module__ is None or 'verified_module')
            if hasattr(obj, "__code__"):
                pass
            else:
                continue
        if predicate is None or predicate(name, obj):
            return obj
    return None


if qid == "q09":
    def ref_find_pairs(nums, target):
        pairs = []
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                if nums[i] + nums[j] == target:
                    pairs.append((nums[i], nums[j]))
        return pairs

    fn = _find_fn(["find_pairs"])
    if fn is None:
        result["failures"].append("Could not locate find_pairs function.")
    else:
        cases = [
            ("empty", [], 5),
            ("single_half", [3], 6),
            ("duplicate_self_pair", [3, 3, 3], 6),
            ("order_and_dups", [1, 4, 4, 1], 5),
            ("mixed_negatives", [2, -1, 5, 3, 2, 0, 5], 5),
        ]
        result["tests_total"] = len(cases)
        for label, nums, target in cases:
            expected = ref_find_pairs(nums, target)
            try:
                actual = fn(list(nums), target)
                if list(actual) == expected:
                    result["tests_passed"] += 1
                else:
                    result["failures"].append(
                        f"{label}: expected {expected}, got {actual}"
                    )
            except Exception as exc:
                result["failures"].append(f"{label}: raised {type(exc).__name__}: {exc}")

elif qid == "q12":
    fn = _find_fn(["retry", "retry_with_backoff"])
    if fn is None:
        result["failures"].append("Could not locate retry decorator function.")
    else:
        sig = inspect.signature(fn)
        params = set(sig.parameters)
        exc_kw = next((k for k in ("exceptions", "retryable_exceptions", "exception_types") if k in params), None)
        attempts_kw = next((k for k in ("max_attempts", "retries", "max_retries") if k in params), None)
        delay_kw = next((k for k in ("initial_delay", "base_delay", "delay") if k in params), None)

        def make_decorator(max_attempts, exc_tuple):
            kw = {}
            if attempts_kw:
                kw[attempts_kw] = max_attempts
            if exc_kw:
                kw[exc_kw] = exc_tuple
            if delay_kw:
                kw[delay_kw] = 0.01
            return fn(**kw)

        result["tests_total"] = 4
        with patch.object(time, "sleep", return_value=None):
            # Case 1: succeeds on 3rd attempt
            try:
                calls = [0]

                @make_decorator(3, (ValueError,))
                def flaky_ok():
                    '''Doc kept.'''
                    calls[0] += 1
                    if calls[0] < 3:
                        raise ValueError("boom")
                    return "ok"

                if flaky_ok() == "ok" and calls[0] == 3:
                    result["tests_passed"] += 1
                else:
                    result["failures"].append(f"flaky_ok: calls={calls[0]}")
            except Exception as exc:
                result["failures"].append(f"flaky_ok raised {type(exc).__name__}: {exc}")

            # Case 2: preserves metadata via functools.wraps
            try:
                if flaky_ok.__name__ == "flaky_ok" and flaky_ok.__doc__ == "Doc kept.":
                    result["tests_passed"] += 1
                else:
                    result["failures"].append(
                        f"metadata not preserved: name={flaky_ok.__name__!r}, doc={flaky_ok.__doc__!r}"
                    )
            except Exception as exc:
                result["failures"].append(f"metadata check raised {type(exc).__name__}: {exc}")

            # Case 3: exhausts max_attempts and re-raises
            try:
                fail_calls = [0]

                @make_decorator(2, (ConnectionError,))
                def always_fail():
                    fail_calls[0] += 1
                    raise ConnectionError("down")

                try:
                    always_fail()
                    result["failures"].append("always_fail did not raise")
                except ConnectionError:
                    if fail_calls[0] == 2:
                        result["tests_passed"] += 1
                    else:
                        result["failures"].append(f"always_fail calls={fail_calls[0]}, expected 2")
            except Exception as exc:
                result["failures"].append(f"always_fail raised unexpected {type(exc).__name__}: {exc}")

            # Case 4: non-retryable exception fails immediately on attempt 1
            try:
                nr_calls = [0]

                @make_decorator(4, (ConnectionError,))
                def non_retryable():
                    nr_calls[0] += 1
                    raise KeyError("fatal")

                try:
                    non_retryable()
                    result["failures"].append("non_retryable did not raise")
                except KeyError:
                    if nr_calls[0] == 1:
                        result["tests_passed"] += 1
                    else:
                        result["failures"].append(f"non_retryable retried ({nr_calls[0]} calls)")
            except Exception as exc:
                result["failures"].append(f"non_retryable raised unexpected {type(exc).__name__}: {exc}")

elif qid == "h03":
    fn = _find_fn(
        ["validate_indian_phone", "is_valid_indian_phone", "validate_phone", "is_valid_phone"],
        predicate=lambda _n, f: len(inspect.signature(f).parameters) == 1,
    )
    if fn is None:
        result["failures"].append("Could not locate phone validator function.")
    else:
        cases = [
            ("valid_10_digit_9", "9876543210", True),
            ("valid_10_digit_6", "6123456789", True),
            ("valid_plus91", "+919876543210", True),
            ("invalid_starts_5", "5123456789", False),
            ("invalid_short", "987654321", False),
            ("invalid_long", "98765432101", False),
            ("invalid_alpha", "+9198765abc10", False),
            ("invalid_empty", "", False),
        ]
        result["tests_total"] = len(cases)
        for label, phone, expected in cases:
            try:
                actual = bool(fn(phone))
                if actual is expected:
                    result["tests_passed"] += 1
                else:
                    result["failures"].append(f"{label} ({phone!r}): expected {expected}, got {actual}")
            except Exception as exc:
                result["failures"].append(f"{label} ({phone!r}): raised {type(exc).__name__}: {exc}")

print(json.dumps(result))
"""


@dataclass(slots=True)
class ArmCodeCheck:
    """Deterministic verification outcome for one answer arm."""

    arm: str
    status: str  # "passed" | "failed" | "skipped"
    syntax_ok: bool
    tests_passed: int
    tests_total: int
    failures: list[str] = field(default_factory=list)


@dataclass(slots=True)
class QueryCodeReport:
    """Comparison of original vs improved coding answer verification for one query."""

    id: str
    final_status: str
    judge_winner: str
    original: ArmCodeCheck
    improved: ArmCodeCheck


def extract_python_blocks(markdown_text: str) -> list[str]:
    """Extract Python fenced code blocks (falling back to unlabelled fences or raw Python)."""
    explicit = [
        m.group(1).strip()
        for m in _EXPLICIT_PYTHON_FENCE_RE.finditer(markdown_text)
        if m.group(1).strip()
    ]
    if explicit:
        return explicit
    any_blocks = [
        m.group(1).strip()
        for m in _ANY_FENCE_RE.finditer(markdown_text)
        if m.group(1).strip()
    ]
    if any_blocks:
        return any_blocks
    stripped = markdown_text.strip()
    if stripped:
        try:
            ast.parse(stripped)
            return [stripped]
        except SyntaxError:
            pass
    return []


def extract_sql_blocks(markdown_text: str) -> list[str]:
    """Extract ```sql fenced blocks from markdown."""
    return [m.group(1).strip() for m in _SQL_FENCE_RE.finditer(markdown_text) if m.group(1).strip()]


class _JsonAgg:
    """SQLite aggregate emulating PostgreSQL json_agg / array_agg for verification."""

    def __init__(self) -> None:
        self.items: list[object] = []

    def step(self, value: object) -> None:
        self.items.append(value)

    def finalize(self) -> str:
        return json.dumps(self.items)


def _verify_q11_sql(answer_text: str, *, arm: str) -> ArmCodeCheck:
    blocks = extract_sql_blocks(answer_text)
    if not blocks:
        return ArmCodeCheck(
            arm=arm,
            status="failed",
            syntax_ok=False,
            tests_passed=0,
            tests_total=1,
            failures=["No ```sql code block found in answer."],
        )

    sql_query = blocks[0].strip().rstrip(";")
    conn = sqlite3.connect(":memory:")
    try:
        conn.create_aggregate("json_agg", 1, _JsonAgg)
        conn.create_aggregate("array_agg", 1, _JsonAgg)
        conn.create_function("btrim", 1, lambda s: s.strip() if isinstance(s, str) else s)
        conn.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, created_at TEXT)"
        )
        conn.executemany(
            "INSERT INTO users (id, email, created_at) VALUES (?, ?, ?)",
            [
                (1, "Alice@Example.com", "2026-01-01"),
                (2, "alice@example.com ", "2026-01-02"),
                (3, "  ALICE@EXAMPLE.COM", "2026-01-03"),
                (4, "bob@example.com", "2026-01-04"),
                (5, None, "2026-01-05"),
                (6, "   ", "2026-01-06"),
            ],
        )
        rows = conn.execute(sql_query).fetchall()
    except sqlite3.Error as exc:
        return ArmCodeCheck(
            arm=arm,
            status="failed",
            syntax_ok=False,
            tests_passed=0,
            tests_total=1,
            failures=[f"SQLite execution error: {exc}"],
        )
    finally:
        conn.close()

    if len(rows) != 1:
        return ArmCodeCheck(
            arm=arm,
            status="failed",
            syntax_ok=True,
            tests_passed=0,
            tests_total=1,
            failures=[f"Expected 1 duplicate group row (alice@example.com), got {len(rows)}: {rows}"],
        )

    row_vals = list(rows[0])
    has_email = any(isinstance(v, str) and v.strip().lower() == "alice@example.com" for v in row_vals)
    has_count = any(v == 3 for v in row_vals if isinstance(v, int))
    ids_ok = False
    for v in row_vals:
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list) and sorted(parsed) == [1, 2, 3]:
                    ids_ok = True
            except json.JSONDecodeError:
                digits = [int(x) for x in re.findall(r"\d+", v)]
                if sorted(digits) == [1, 2, 3]:
                    ids_ok = True

    failures: list[str] = []
    if not has_email:
        failures.append(f"Normalized email 'alice@example.com' missing in row {row_vals}")
    if not has_count:
        failures.append(f"Duplicate count 3 missing in row {row_vals}")
    if not ids_ok:
        failures.append(f"Matching user IDs [1, 2, 3] missing in row {row_vals}")

    return ArmCodeCheck(
        arm=arm,
        status="passed" if not failures else "failed",
        syntax_ok=True,
        tests_passed=1 if not failures else 0,
        tests_total=1,
        failures=failures,
    )


def verify_answer_code(
    qid: str,
    answer_text: str,
    *,
    arm: str,
    timeout_s: float = 5.0,
) -> ArmCodeCheck:
    """Execute deterministic checks on code extracted from a saved answer."""
    if not answer_text or not answer_text.strip():
        return ArmCodeCheck(
            arm=arm,
            status="skipped",
            syntax_ok=True,
            tests_passed=0,
            tests_total=0,
            failures=["No saved answer text (likely passthrough/clarify skipped)."],
        )

    if qid == "q11":
        return _verify_q11_sql(answer_text, arm=arm)

    blocks = extract_python_blocks(answer_text)
    payload = json.dumps({"qid": qid, "blocks": blocks})
    try:
        proc = subprocess.run(
            [sys.executable, "-c", _SUBPROCESS_HARNESS],
            input=payload,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return ArmCodeCheck(
            arm=arm,
            status="failed",
            syntax_ok=True,
            tests_passed=0,
            tests_total=0,
            failures=[f"Execution timed out after {timeout_s}s."],
        )

    if proc.returncode != 0 or not proc.stdout.strip():
        err = (proc.stderr or proc.stdout or f"exit code {proc.returncode}").strip()
        return ArmCodeCheck(
            arm=arm,
            status="failed",
            syntax_ok=False,
            tests_passed=0,
            tests_total=0,
            failures=[f"Verifier subprocess error: {err}"],
        )

    data: dict[str, Any] = json.loads(proc.stdout.strip().splitlines()[-1])
    syntax_ok = bool(data.get("syntax_ok", False))
    passed = int(data.get("tests_passed", 0))
    total = int(data.get("tests_total", 0))
    failures = [str(f) for f in data.get("failures", [])]
    ok = syntax_ok and total > 0 and passed == total and not failures
    return ArmCodeCheck(
        arm=arm,
        status="passed" if ok else "failed",
        syntax_ok=syntax_ok,
        tests_passed=passed,
        tests_total=total,
        failures=failures,
    )


def verify_state_file(
    state_path: Path,
    *,
    ids: list[str] | None = None,
    timeout_s: float = 5.0,
) -> list[QueryCodeReport]:
    """Run deterministic coding checks across supported query records in a state JSON file."""
    raw = json.loads(state_path.read_text(encoding="utf-8"))
    records_by_id = {r["id"]: r for r in raw.get("records", []) if "id" in r}
    target_ids = ids or [qid for qid in SUPPORTED_CODING_IDS if qid in records_by_id]

    reports: list[QueryCodeReport] = []
    for qid in target_ids:
        if qid not in SUPPORTED_CODING_IDS:
            raise ValueError(
                f"Unsupported coding verification ID {qid!r}; supported: {SUPPORTED_CODING_IDS}"
            )
        rec = records_by_id.get(qid)
        if rec is None:
            continue
        orig_check = verify_answer_code(
            qid,
            str(rec.get("orig_answer", "") or ""),
            arm="original",
            timeout_s=timeout_s,
        )
        imp_check = verify_answer_code(
            qid,
            str(rec.get("improved_answer", "") or ""),
            arm="improved",
            timeout_s=timeout_s,
        )
        reports.append(
            QueryCodeReport(
                id=qid,
                final_status=str(rec.get("final_status", "")),
                judge_winner=str(rec.get("winner", "")),
                original=orig_check,
                improved=imp_check,
            )
        )
    return reports


def format_reports_markdown(reports: list[QueryCodeReport], state_path: Path) -> str:
    """Format coding verification results as a Markdown summary table."""
    lines = [
        f"## Deterministic Coding Verification (`{state_path.as_posix()}`)",
        "",
    ]
    if not reports:
        lines.append("No supported coding queries (`q09`, `q11`, `q12`, `h03`) found in state.")
        return "\n".join(lines)

    lines.extend(
        [
            "| ID | Gate | Judge Winner | Original Code | Improved Code | Notes |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for rep in reports:
        orig_txt = (
            f"{rep.original.status} ({rep.original.tests_passed}/{rep.original.tests_total}, syntax={rep.original.syntax_ok})"
            if rep.original.status != "skipped"
            else "skipped"
        )
        imp_txt = (
            f"{rep.improved.status} ({rep.improved.tests_passed}/{rep.improved.tests_total}, syntax={rep.improved.syntax_ok})"
            if rep.improved.status != "skipped"
            else "skipped"
        )
        notes_parts: list[str] = []
        if rep.original.failures and rep.original.status != "skipped":
            notes_parts.append(f"orig: {'; '.join(rep.original.failures[:2])}")
        if rep.improved.failures and rep.improved.status != "skipped":
            notes_parts.append(f"imp: {'; '.join(rep.improved.failures[:2])}")
        notes = " | ".join(notes_parts).replace("|", "\\|") or "All checks passed."
        lines.append(
            f"| {rep.id} | {rep.final_status} | {rep.judge_winner} | {orig_txt} | {imp_txt} | {notes} |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify saved coding answers deterministically.")
    parser.add_argument(
        "--state",
        type=Path,
        default=Path("eval/progress.json"),
        help="Path to saved eval progress JSON file.",
    )
    parser.add_argument(
        "--ids",
        type=str,
        default=None,
        help="Optional comma-separated coding query IDs (supported: q09,q11,q12,h03).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON instead of Markdown.",
    )
    args = parser.parse_args()

    ids = [p.strip() for p in args.ids.split(",") if p.strip()] if args.ids else None
    reports = verify_state_file(args.state, ids=ids)
    if args.json:
        print(json.dumps([asdict(r) for r in reports], indent=2))
    else:
        print(format_reports_markdown(reports, args.state))


if __name__ == "__main__":
    main()
