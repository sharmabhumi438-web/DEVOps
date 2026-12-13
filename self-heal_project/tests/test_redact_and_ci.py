import ci_failure_analyzer as ci
from redact import redact, tail

LOG = """2024-05-01T10:00:00.0000000Z step one ok
2024-05-01T10:00:01.0000000Z \x1b[31mFAILED tests/test_x.py::test_a - AssertionError\x1b[0m
2024-05-01T10:00:02.0000000Z ##[error]Process completed with exit code 1.
"""


def test_redacts_common_secrets():
    s = "token=abc123 and ghp_" + "a" * 30 + " and Authorization: Bearer " + "x" * 30
    out = redact(s)
    assert "abc123" not in out and "ghp_" not in out and "x" * 30 not in out


def test_tail_limits_lines():
    assert tail("\n".join(str(i) for i in range(500)), max_lines=5) == "495\n496\n497\n498\n499"


def test_error_context_extraction_strips_noise():
    ctx = ci.extract_error_context(ci.clean(LOG))
    assert "##[error]" in ctx and "\x1b" not in ctx and "2024-05-01T" not in ctx


def test_offline_fallback_without_llm(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "none")
    out = ci.analyze_log(LOG)
    assert "AI analysis unavailable" in out and "FAILED" in out
