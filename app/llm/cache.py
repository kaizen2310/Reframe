"""SQLite persistence for response caching and per-provider daily budget tracking."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass(slots=True)
class CachedEntry:
    """Cached raw JSON response and provider metadata."""

    response_text: str
    provider: str
    model: str
    created_at: str


def make_cache_key(
    stage: str,
    input_text: str,
    prompt_version: str,
    system_prompt: str = "",
) -> str:
    """Build a deterministic SHA-256 key from stage, system prompt, input text, and version."""
    system_hash = hashlib.sha256(system_prompt.encode("utf-8")).hexdigest()
    payload = json.dumps(
        {
            "stage": stage,
            "system_hash": system_hash,
            "input": input_text,
            "prompt_version": prompt_version,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class SQLiteStore:
    """Thread-safe SQLite store for LLM response cache and daily usage counters."""

    def __init__(self, db_path: Path | str) -> None:
        self._path_str = str(db_path)
        if self._path_str != ":memory:":
            Path(self._path_str).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self._path_str, check_same_thread=False)
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            if self._path_str != ":memory:":
                self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS llm_cache (
                    cache_key TEXT PRIMARY KEY,
                    stage TEXT NOT NULL,
                    prompt_version TEXT NOT NULL,
                    response_text TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS daily_usage (
                    provider TEXT NOT NULL,
                    day_key TEXT NOT NULL,
                    calls_used INTEGER NOT NULL DEFAULT 0,
                    tokens_used INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (provider, day_key)
                )
                """
            )
            self._conn.commit()

    def get_cached(
        self,
        stage: str,
        input_text: str,
        prompt_version: str,
        system_prompt: str = "",
    ) -> CachedEntry | None:
        """Retrieve a cached entry if present."""
        key = make_cache_key(stage, input_text, prompt_version, system_prompt)
        with self._lock:
            row = self._conn.execute(
                """
                SELECT response_text, provider, model, created_at
                FROM llm_cache
                WHERE cache_key = ?
                """,
                (key,),
            ).fetchone()
        if row is None:
            return None
        return CachedEntry(
            response_text=row[0],
            provider=row[1],
            model=row[2],
            created_at=row[3],
        )

    def set_cached(
        self,
        stage: str,
        input_text: str,
        prompt_version: str,
        response_text: str,
        provider: str,
        model: str,
        system_prompt: str = "",
    ) -> None:
        """Insert or update a cached response."""
        key = make_cache_key(stage, input_text, prompt_version, system_prompt)
        now_iso = datetime.now(UTC).isoformat()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO llm_cache (
                    cache_key, stage, prompt_version, response_text, provider, model, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    response_text = excluded.response_text,
                    provider = excluded.provider,
                    model = excluded.model,
                    created_at = excluded.created_at
                """,
                (key, stage, prompt_version, response_text, provider, model, now_iso),
            )
            self._conn.commit()

    def get_daily_usage(self, provider: str, day_key: str) -> tuple[int, int]:
        """Return (calls_used, tokens_used) for a provider on the given day_key."""
        with self._lock:
            row = self._conn.execute(
                """
                SELECT calls_used, tokens_used
                FROM daily_usage
                WHERE provider = ? AND day_key = ?
                """,
                (provider, day_key),
            ).fetchone()
        if row is None:
            return (0, 0)
        return (int(row[0]), int(row[1]))

    def increment_daily_usage(
        self,
        provider: str,
        day_key: str,
        calls: int = 1,
        tokens: int = 0,
    ) -> tuple[int, int]:
        """Atomically increment calls_used and tokens_used, returning updated totals."""
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO daily_usage (provider, day_key, calls_used, tokens_used)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(provider, day_key) DO UPDATE SET
                    calls_used = daily_usage.calls_used + excluded.calls_used,
                    tokens_used = daily_usage.tokens_used + excluded.tokens_used
                """,
                (provider, day_key, calls, tokens),
            )
            self._conn.commit()
            row = self._conn.execute(
                """
                SELECT calls_used, tokens_used
                FROM daily_usage
                WHERE provider = ? AND day_key = ?
                """,
                (provider, day_key),
            ).fetchone()
        return (int(row[0]), int(row[1])) if row else (calls, tokens)

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        with self._lock:
            self._conn.close()
