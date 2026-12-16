"""Traceback parsing utilities for pydebugger."""

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ParsedTraceback:
    """Structured representation of a Python traceback."""

    exception_type: str
    exception_message: str
    file_path: Optional[str]
    line_number: Optional[int]
    traceback_text: str


_EXCEPTION_LINE_RE = re.compile(
    r"^(?P<type>[A-Za-z_][A-Za-z0-9_.]*)(?::\s*(?P<message>.*))?$"
)
_FILE_LINE_RE = re.compile(
    r'^\s*File "(?P<file>[^"]+)", line (?P<line>\d+)(?:, in (?P<func>[^"]+))?'
)


def parse_traceback(stderr: str) -> Optional[ParsedTraceback]:
    """Parse a Python traceback from stderr output."""
    if not stderr or "Traceback" not in stderr:
        return None
    lines = stderr.splitlines()
    traceback_start = next(
        (index for index, line in enumerate(lines) if line.startswith("Traceback")),
        -1,
    )
    if traceback_start < 0:
        return None

    exception_type: Optional[str] = None
    exception_message = ""
    exception_line_index = -1
    for index in range(traceback_start + 1, len(lines)):
        line = lines[index]
        # Python traceback source lines are indented; the terminal exception
        # line is not. Keeping indentation avoids treating source code as an
        # exception name when a traceback is truncated.
        if line != line.lstrip():
            continue
        match = _EXCEPTION_LINE_RE.match(line)
        if match:
            exception_type = match.group("type")
            exception_message = (match.group("message") or "").strip()
            exception_line_index = index

    if exception_type is None or exception_line_index < 0:
        return None

    file_path: Optional[str] = None
    line_number: Optional[int] = None
    for line in lines[traceback_start:exception_line_index]:
        match = _FILE_LINE_RE.match(line)
        if match:
            file_path = match.group("file")
            line_number = int(match.group("line"))

    return ParsedTraceback(
        exception_type=exception_type,
        exception_message=exception_message,
        file_path=file_path,
        line_number=line_number,
        traceback_text=stderr.strip(),
    )
