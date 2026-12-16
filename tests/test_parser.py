"""Tests for pydebugger.parser."""

from pydebugger.parser import parse_traceback  # noqa: I001


SIMPLE_TRACEBACK = """Traceback (most recent call last):
  File "/home/user/project/script.py", line 10, in <module>
    main()
  File "/home/user/project/script.py", line 5, in main
    result = 1 / 0
ZeroDivisionError: division by zero
"""

MULTI_LINE_MESSAGE = """Traceback (most recent call last):
  File "/app/run.py", line 20, in <module>
    load_config()
  File "/app/config.py", line 8, in load_config
    raise ValueError("Invalid configuration file: missing required key 'database_url'")
ValueError: Invalid configuration file: missing required key 'database_url'
"""

CUSTOM_EXCEPTION = """Traceback (most recent call last):
  File "/app/main.py", line 3, in <module>
    raise MyCustomError("something went wrong")
__main__.MyCustomError: something went wrong
"""


def test_parse_simple_traceback():
    result = parse_traceback(SIMPLE_TRACEBACK)
    assert result is not None
    assert result.exception_type == "ZeroDivisionError"
    assert result.exception_message == "division by zero"
    assert result.file_path == "/home/user/project/script.py"
    assert result.line_number == 5
    assert "Traceback" in result.traceback_text


def test_parse_multi_line_message():
    result = parse_traceback(MULTI_LINE_MESSAGE)
    assert result is not None
    assert result.exception_type == "ValueError"
    assert "missing required key" in result.exception_message
    assert result.file_path == "/app/config.py"
    assert result.line_number == 8


def test_parse_custom_exception():
    result = parse_traceback(CUSTOM_EXCEPTION)
    assert result is not None
    assert result.exception_type == "__main__.MyCustomError"
    assert result.exception_message == "something went wrong"
    assert result.file_path == "/app/main.py"
    assert result.line_number == 3


def test_parse_returns_none_for_stderr_without_traceback():
    assert parse_traceback("Just some stderr output without a traceback\n") is None


def test_parse_returns_none_for_empty_input():
    assert parse_traceback("") is None


def test_parse_returns_none_for_incomplete_traceback():
    assert parse_traceback(
        "Traceback (most recent call last):\n  File 'broken.py', line 1\n"
    ) is None


def test_parse_bare_exception_without_message():
    result = parse_traceback(
        'Traceback (most recent call last):\n  File "main.py", line 2, in main\nKeyboardInterrupt\n'
    )
    assert result is not None
    assert result.exception_type == "KeyboardInterrupt"
    assert result.exception_message == ""


def test_parse_standard_syntax_error():
    result = parse_traceback(
        '  File "broken.py", line 4\n    if ready\n             ^\nSyntaxError: expected ":"\n'
    )
    assert result is not None
    assert result.exception_type == "SyntaxError"
    assert result.file_path == "broken.py"
    assert result.line_number == 4
    assert 'expected ":"' in result.exception_message
