"""Offline tests for the deterministic coding answer verifier."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from eval.verify_code import extract_python_blocks, verify_answer_code, verify_state_file


def test_extract_python_blocks_handles_fences_and_raw_python() -> None:
    md = "Intro\n```python\ndef f(x):\n    return x + 1\n```\nOutput:\n```\nResult: 8.41s\n```\nDone."
    assert extract_python_blocks(md) == ["def f(x):\n    return x + 1"]
    assert extract_python_blocks("def g():\n    return 1") == ["def g():\n    return 1"]
    assert extract_python_blocks("Plain prose without valid syntax: ???") == []


def test_verify_q09_catches_buggy_counter_decrement() -> None:
    good_md = """```python
def find_pairs(nums, target):
    pairs = []
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                pairs.append((nums[i], nums[j]))
    return pairs
```"""
    bad_md = """```python
from collections import Counter

def find_pairs(nums, target):
    seen = Counter()
    pairs = []
    for num in nums:
        comp = target - num
        if seen[comp] > 0:
            pairs.append((comp, num))
            seen[comp] -= 1
        else:
            seen[num] += 1
    return pairs
```"""
    good_res = verify_answer_code("q09", good_md, arm="original")
    assert good_res.status == "passed"
    assert good_res.tests_passed == good_res.tests_total == 5

    bad_res = verify_answer_code("q09", bad_md, arm="improved")
    assert bad_res.status == "failed"
    assert bad_res.syntax_ok is True
    assert bad_res.tests_passed < bad_res.tests_total


def test_verify_q12_catches_broken_usage_block_syntax_and_validates_retry() -> None:
    broken_usage_md = """```python
import functools

def retry(max_attempts=3, exceptions=(Exception,)):
    def dec(fn):
        @functools.wraps(fn)
        def wrap(*a, **kw):
            return fn(*a, **kw)
        return wrap
    return dec
```

Example:
```python
@retry()
broken_syntax()
    pass
```"""
    broken_res = verify_answer_code("q12", broken_usage_md, arm="original")
    assert broken_res.status == "failed"
    assert broken_res.syntax_ok is False
    assert "Block 2 SyntaxError" in broken_res.failures[0]

    good_retry_md = """```python
import functools
import time

def retry(max_attempts=3, initial_delay=0.1, exceptions=(Exception,)):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions:
                    if attempt == max_attempts:
                        raise
                    time.sleep(initial_delay)
        return wrapper
    return decorator
```"""
    good_res = verify_answer_code("q12", good_retry_md, arm="improved")
    assert good_res.status == "passed"
    assert good_res.tests_passed == good_res.tests_total == 4


def test_verify_h03_indian_phone_validator() -> None:
    good_phone_md = """```python
import re

def validate_indian_phone(phone: str) -> bool:
    return bool(re.fullmatch(r"(?:\\+91)?[6-9]\\d{9}", phone))
```"""
    res = verify_answer_code("h03", good_phone_md, arm="improved")
    assert res.status == "passed"
    assert res.tests_passed == res.tests_total == 8


def test_verify_q11_sql_duplicate_emails() -> None:
    good_sql = """```sql
SELECT
    LOWER(TRIM(email)) AS normalized_email,
    COUNT(*) AS duplicate_count,
    json_agg(id) AS matching_ids
FROM users
WHERE email IS NOT NULL AND TRIM(email) <> ''
GROUP BY LOWER(TRIM(email))
HAVING COUNT(*) > 1;
```"""
    res = verify_answer_code("q11", good_sql, arm="improved")
    assert res.status == "passed"
    assert res.tests_passed == 1

    bad_sql = """```sql
SELECT email, COUNT(*) AS cnt FROM users GROUP BY email HAVING COUNT(*) > 1;
```"""
    bad_res = verify_answer_code("q11", bad_sql, arm="original")
    assert bad_res.status == "failed"
    assert bad_res.syntax_ok is True


def test_verify_state_file_handles_skipped_passthrough(tmp_path: Path) -> None:
    state_file = tmp_path / "progress.json"
    state_file.write_text(
        json.dumps(
            {
                "records": [
                    {
                        "id": "h03",
                        "final_status": "passthrough",
                        "winner": "tie",
                        "orig_answer": "",
                        "improved_answer": "",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    reports = verify_state_file(state_file)
    assert len(reports) == 1
    assert reports[0].original.status == "skipped"
    assert reports[0].improved.status == "skipped"

    with pytest.raises(ValueError, match="Unsupported"):
        verify_state_file(state_file, ids=["q99"])
