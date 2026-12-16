"""Integration-level tests for CLI run processing."""

from pathlib import Path

from pydebugger import cli
from pydebugger.runner import RunResult
from pydebugger.storage import Storage


def test_process_run_records_interpreter_launch_failure(tmp_path, monkeypatch):
    script = tmp_path / "target.py"
    script.write_text("print('hello')\n", encoding="utf-8")

    def fake_run_script(script_path, timeout=None):
        return RunResult(
            script_path=script_path,
            exit_code=127,
            stdout="",
            stderr="unable to start interpreter",
            duration_ms=1.0,
            exception_type="ProcessLaunchError",
            exception_message="unable to start interpreter",
        )

    monkeypatch.setattr(cli, "run_script", fake_run_script)
    storage = Storage(tmp_path / "runs.db")
    cli._process_run(str(script), storage)

    summary = storage.get_summary()
    assert summary["total_runs"] == 1
    assert summary["total_errors"] == 1
    assert summary["categories"][0]["category"] == "ResourceError"
