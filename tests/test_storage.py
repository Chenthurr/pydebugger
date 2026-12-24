"""Tests for pydebugger.storage."""

import json
import tempfile
from pathlib import Path

import pytest

from pydebugger.storage import Storage


@pytest.fixture
def temp_storage():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Storage(Path(tmpdir) / "test.db")


def _insert(storage, **overrides):
    values = {
        "script_name": "test.py",
        "exit_code": 1,
        "exception_type": "ValueError",
        "category": "TypeError/ValueError",
        "message": "bad value",
        "traceback": "traceback here",
        "error_signature": "abc123",
        "duration_ms": 42.0,
    }
    values.update(overrides)
    return storage.insert_run(**values)


def test_insert_and_get_summary(temp_storage):
    _insert(temp_storage)
    summary = temp_storage.get_summary()
    assert summary["total_runs"] == 1
    assert summary["total_errors"] == 1
    assert len(summary["categories"]) == 1
    assert summary["categories"][0]["category"] == "TypeError/ValueError"


def test_summary_uses_latest_message_for_duplicate_signature(temp_storage):
    _insert(temp_storage, message="first occurrence")
    _insert(temp_storage, message="latest occurrence")
    summary = temp_storage.get_summary()
    assert summary["top_signatures"][0]["count"] == 2
    assert summary["top_signatures"][0]["message"] == "latest occurrence"


def test_get_history(temp_storage):
    for _ in range(3):
        _insert(
            temp_storage,
            script_name="script_a.py",
            exit_code=0,
            exception_type=None,
            category=None,
            message=None,
            traceback=None,
            error_signature=None,
        )
    _insert(
        temp_storage,
        script_name="script_b.py",
        exception_type="KeyError",
        category="KeyError/IndexError",
        message="missing key",
        error_signature="sig1",
    )
    history = temp_storage.get_history("script_a.py")
    assert len(history) == 3
    assert all(record.script_name == "script_a.py" for record in history)


def test_get_recent(temp_storage):
    for index in range(5):
        _insert(temp_storage, script_name=f"script_{index}.py", error_signature=f"sig-{index}")
    assert len(temp_storage.get_recent(limit=3)) == 3


@pytest.mark.parametrize("limit", [0, -1])
def test_history_rejects_non_positive_limit(temp_storage, limit):
    with pytest.raises(ValueError, match="limit must be greater than zero"):
        temp_storage.get_history("test.py", limit=limit)


@pytest.mark.parametrize("limit", [0, -1])
def test_recent_rejects_non_positive_limit(temp_storage, limit):
    with pytest.raises(ValueError, match="limit must be greater than zero"):
        temp_storage.get_recent(limit=limit)


def test_export_jsonl_creates_parent_directories(temp_storage, tmp_path):
    _insert(temp_storage)
    output = tmp_path / "nested" / "exports" / "runs.jsonl"
    assert temp_storage.export_jsonl(output) == 1
    exported = [
        json.loads(line)
        for line in output.read_text(encoding="utf-8").splitlines()
    ]
    assert exported[0]["script_name"] == "test.py"
    assert exported[0]["exception_type"] == "ValueError"


def test_database_file_is_owner_only_on_posix(tmp_path):
    import os
    import stat

    if os.name != "posix":
        pytest.skip("POSIX file permission semantics are not available")
    storage = Storage(tmp_path / "private" / "runs.db")
    mode = stat.S_IMODE(storage.db_path.stat().st_mode)
    assert mode == 0o600
