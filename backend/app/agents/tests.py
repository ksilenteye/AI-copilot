"""Automated test-generation agent.

Given a piece of code, the Groq-hosted LLaMA model writes a self-contained,
runnable test file (built on the stdlib `unittest`, so no extra dependencies).
The caller executes it in the sandbox to confirm the tests pass.
"""

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.llm.provider import structured_invoke

SYSTEM_PROMPT = """You are an expert test engineer. Given a piece of code, write unit
tests that exercise its main functionality and edge cases.

Rules:
- Use Python's built-in `unittest` framework only (no pytest, no third-party libs).
- Return a SINGLE self-contained, runnable file in `test_code`:
    * include the code under test at the top (copy it in verbatim),
    * then the `unittest.TestCase` classes,
    * end with `if __name__ == "__main__":\\n    unittest.main()`.
- The file must run cleanly with `python file.py` and exit 0 when tests pass.
- `test_code` must contain ONLY source code — no markdown fences.
- Cover normal cases plus at least one boundary/edge case.
- Set `framework` to "unittest".
"""


class GeneratedTests(BaseModel):
    """Structured test output returned by the model."""

    test_code: str = Field(description="A single self-contained, runnable test file.")
    framework: str = Field(default="unittest", description="Test framework used.")
    notes: str = Field(default="", description="Short note on what the tests cover.")


def _ensure_runnable(test_code: str) -> str:
    """Guarantee the file is self-contained and runnable with `python file.py`.

    The model occasionally omits the `import unittest` line or the main guard;
    patch both so a well-formed test body is never scuttled by boilerplate.
    """
    code = test_code.strip("\n")
    if "import unittest" not in code:
        code = "import unittest\n" + code
    if "unittest.main()" not in code:
        code = code.rstrip() + '\n\n\nif __name__ == "__main__":\n    unittest.main()\n'
    return code + "\n"


def generate_tests(code: str, language: str | None = None) -> GeneratedTests:
    """Generate a runnable unittest file for ``code``."""
    user_parts = [f"Code under test:\n{code}"]
    if language:
        user_parts.insert(0, f"Language: {language}\n")

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content="\n".join(user_parts)),
    ]
    result = structured_invoke(GeneratedTests, messages)
    result.test_code = _ensure_runnable(result.test_code)
    return result
