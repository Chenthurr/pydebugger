"""Error classification and signature generation for pydebugger."""

import hashlib
import re
from dataclasses import dataclass


@dataclass
class ClassificationResult:
    """Result of classifying an error."""

    category: str
    error_signature: str
    exception_type: str
    exception_message: str


_TYPE_TO_CATEGORY = {
    "ImportError": "ImportError",
    "ModuleNotFoundError": "ImportError",
    "TypeError": "TypeError/ValueError",
    "ValueError": "TypeError/ValueError",
    "FileNotFoundError": "IOError/FileNotFoundError",
    "IOError": "IOError/FileNotFoundError",
    "OSError": "IOError/FileNotFoundError",
    "PermissionError": "IOError/FileNotFoundError",
    "KeyError": "KeyError/IndexError",
    "IndexError": "KeyError/IndexError",
    "ZeroDivisionError": "LogicError",
    "RecursionError": "LogicError",
    "AssertionError": "LogicError",
    "AttributeError": "LogicError",
    "NameError": "LogicError",
    "UnboundLocalError": "LogicError",
    "RuntimeError": "LogicError",
    "NotImplementedError": "LogicError",
    "StopIteration": "LogicError",
    "MemoryError": "ResourceError",
    "TimeoutError": "ResourceError",
    "ProcessLaunchError": "ResourceError",
}

_KEYWORD_HEURISTICS = [
    (re.compile(r"\bno module named\b", re.IGNORECASE), "ImportError"),
    (re.compile(r"\bcannot import\b", re.IGNORECASE), "ImportError"),
    (re.compile(r"\bfile not found\b", re.IGNORECASE), "IOError/FileNotFoundError"),
    (re.compile(r"\bno such file\b", re.IGNORECASE), "IOError/FileNotFoundError"),
    (re.compile(r"\bpermission denied\b", re.IGNORECASE), "IOError/FileNotFoundError"),
    (re.compile(r"\bdivision by zero\b", re.IGNORECASE), "LogicError"),
    (re.compile(r"\bmaximum recursion\b", re.IGNORECASE), "LogicError"),
    (re.compile(r"\bassertion failed\b", re.IGNORECASE), "LogicError"),
    (re.compile(r"\bnot supported between instances\b", re.IGNORECASE), "TypeError/ValueError"),
    (re.compile(r"\bmissing\b.*\brequired\b", re.IGNORECASE), "TypeError/ValueError"),
]


def _normalize_message(message: str) -> str:
    """Normalize variable message content for stable error signatures."""
    normalized = message.lower().strip()
    normalized = re.sub(r"'[^']+'", "'<?>?'", normalized)
    normalized = re.sub(r'"[^"]+"', '"<?>?"', normalized)
    normalized = re.sub(r"0x[0-9a-f]+", "0x?", normalized)
    normalized = re.sub(r"\b\d+\b", "?", normalized)
    normalized = re.sub(r"[/\\][^\s]+", "<?>", normalized)
    return re.sub(r"\s+", " ", normalized)


def generate_signature(exception_type: str, exception_message: str) -> str:
    """Generate a short, stable deduplication identifier (not a security hash)."""
    normalized = _normalize_message(exception_message)
    payload = f"{exception_type}:{normalized}"
    return hashlib.md5(payload.encode("utf-8")).hexdigest()[:16]


def classify_error(
    exception_type: str,
    exception_message: str,
) -> ClassificationResult:
    """Classify an exception and generate its deduplication signature."""
    simple_type = exception_type.rsplit(".", 1)[-1].strip()
    category = _TYPE_TO_CATEGORY.get(simple_type, "Unknown")
    if category == "Unknown":
        for pattern, candidate_category in _KEYWORD_HEURISTICS:
            if pattern.search(exception_message):
                category = candidate_category
                break
    return ClassificationResult(
        category=category,
        error_signature=generate_signature(exception_type, exception_message),
        exception_type=exception_type,
        exception_message=exception_message,
    )
