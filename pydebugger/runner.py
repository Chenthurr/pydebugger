"""Subprocess execution and output capture for pydebugger."""

import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class RunResult:
    """Result of executing a Python script."""

    script_path: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: float
    exception_type: Optional[str] = None
    exception_message: Optional[str] = None
    traceback_text: Optional[str] = None
    timed_out: bool = False


def run_script(
    script_path: str,
    python_executable: Optional[str] = None,
    timeout: Optional[float] = None,
) -> RunResult:
    """Run a Python script and capture its output.

    A timeout returns exit code 124. An interpreter launch failure returns 127.
    Both are represented as results so callers can log them consistently.
    """
    if timeout is not None and timeout <= 0:
        raise ValueError("timeout must be greater than zero")

    python = python_executable or sys.executable
    cmd = [python, str(script_path)]
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        duration_ms = (time.perf_counter() - start) * 1000
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode(errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode(errors="replace")
        timeout_message = (
            f"Execution timed out after {timeout:g} seconds."
            if timeout is not None
            else "Execution timed out."
        )
        stderr = f"{stderr.rstrip()}\n{timeout_message}".strip()
        return RunResult(
            script_path=str(script_path),
            exit_code=124,
            stdout=stdout,
            stderr=stderr,
            duration_ms=duration_ms,
            exception_type="TimeoutError",
            exception_message=timeout_message,
            traceback_text=stderr,
            timed_out=True,
        )
    except OSError as exc:
        duration_ms = (time.perf_counter() - start) * 1000
        message = f"Unable to start Python interpreter {python!r}: {exc}"
        return RunResult(
            script_path=str(script_path),
            exit_code=127,
            stdout="",
            stderr=message,
            duration_ms=duration_ms,
            exception_type="ProcessLaunchError",
            exception_message=message,
        )

    duration_ms = (time.perf_counter() - start) * 1000
    return RunResult(
        script_path=str(script_path),
        exit_code=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        duration_ms=duration_ms,
    )


def discover_scripts(directory: str, recursive: bool = False) -> list[str]:
    """Discover Python files in a directory in deterministic path order."""
    path = Path(directory)
    if not path.is_dir():
        raise ValueError(f"Not a directory: {directory}")
    pattern = "**/*.py" if recursive else "*.py"
    return [str(script) for script in sorted(path.glob(pattern)) if script.is_file()]
