"""SQLite-backed structured logging for pydebugger."""

import json  # noqa: I001
import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


DEFAULT_DB_PATH = Path.home() / ".pydebugger" / "runs.db"


@dataclass
class LogRecord:
    """A single logged execution record."""

    id: int
    timestamp: str
    script_name: str
    exit_code: int
    exception_type: Optional[str]
    category: Optional[str]
    message: Optional[str]
    traceback: Optional[str]
    error_signature: Optional[str]
    duration_ms: float


class Storage:
    """SQLite storage backend for pydebugger execution logs."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path or DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        # Tracebacks and captured output can contain credentials or other
        # sensitive values. Restrict the database file to its owner on POSIX.
        if os.name == "posix":
            self.db_path.chmod(0o600)

    def _init_db(self) -> None:
        """Initialize the SQLite schema and its lookup indexes."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    script_name TEXT NOT NULL,
                    exit_code INTEGER NOT NULL,
                    exception_type TEXT,
                    category TEXT,
                    message TEXT,
                    traceback TEXT,
                    error_signature TEXT,
                    duration_ms REAL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_runs_signature ON runs(error_signature)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_runs_script ON runs(script_name)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_runs_timestamp ON runs(timestamp)"
            )

    @staticmethod
    def _validate_limit(limit: int) -> None:
        if limit < 1:
            raise ValueError("limit must be greater than zero")

    def insert_run(
        self,
        script_name: str,
        exit_code: int,
        exception_type: Optional[str],
        category: Optional[str],
        message: Optional[str],
        traceback: Optional[str],
        error_signature: Optional[str],
        duration_ms: float,
    ) -> int:
        """Insert a new run record and return its ID."""
        timestamp = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO runs
                (timestamp, script_name, exit_code, exception_type, category,
                 message, traceback, error_signature, duration_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    timestamp,
                    script_name,
                    exit_code,
                    exception_type,
                    category,
                    message,
                    traceback,
                    error_signature,
                    duration_ms,
                ),
            )
            return int(cursor.lastrowid or 0)

    def get_summary(self) -> dict:
        """Return aggregate run statistics and the latest message per signature."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            total = conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
            errors = conn.execute(
                "SELECT COUNT(*) FROM runs WHERE exit_code != 0"
            ).fetchone()[0]
            categories = conn.execute(
                """
                SELECT category, COUNT(*) AS count
                FROM runs
                WHERE category IS NOT NULL
                GROUP BY category
                ORDER BY count DESC, category ASC
                """
            ).fetchall()
            signatures = conn.execute(
                """
                SELECT latest.error_signature, latest.exception_type, latest.message,
                       grouped.count
                FROM (
                    SELECT error_signature, COUNT(*) AS count, MAX(id) AS latest_id
                    FROM runs
                    WHERE error_signature IS NOT NULL
                    GROUP BY error_signature
                ) AS grouped
                JOIN runs AS latest ON latest.id = grouped.latest_id
                ORDER BY grouped.count DESC, grouped.latest_id DESC
                LIMIT 10
                """
            ).fetchall()
        return {
            "total_runs": total,
            "total_errors": errors,
            "categories": [dict(row) for row in categories],
            "top_signatures": [dict(row) for row in signatures],
        }

    def get_history(self, script_name: str, limit: int = 50) -> list[LogRecord]:
        """Return execution history for a specific script."""
        self._validate_limit(limit)
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT * FROM runs
                WHERE script_name = ?
                ORDER BY timestamp DESC, id DESC
                LIMIT ?
                """,
                (script_name, limit),
            ).fetchall()
        return [LogRecord(**dict(row)) for row in rows]

    def get_recent(self, limit: int = 20) -> list[LogRecord]:
        """Return the most recent runs across all scripts."""
        self._validate_limit(limit)
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT * FROM runs
                ORDER BY timestamp DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [LogRecord(**dict(row)) for row in rows]

    def export_jsonl(self, output_path: Path) -> int:
        """Export all records to JSON Lines format and return the row count."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM runs ORDER BY timestamp, id").fetchall()
        with output_path.open("w", encoding="utf-8", newline="\n") as output_file:
            for row in rows:
                output_file.write(json.dumps(dict(row), default=str) + "\n")
        return len(rows)
