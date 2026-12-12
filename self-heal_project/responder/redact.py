"""Secret redaction + log trimming. Applied BEFORE any text is sent to an LLM or written to a report."""
import re

_PATTERNS = [
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{16,}"), "Bearer [REDACTED]"),
    (
        re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\b(\s*[=:]\s*)\S+"),
        r"\1\2[REDACTED]",
    ),
]


def redact(text: str) -> str:
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    return text


def tail(text: str, max_lines: int = 60, max_chars: int = 6000) -> str:
    """Keep only the end of a log (where the failure usually is)."""
    lines = text.splitlines()[-max_lines:]
    out = "\n".join(lines)
    return out[-max_chars:]
