"""Debugging agent.

Given failing code and its error trace, the Groq-hosted LLaMA model diagnoses
the root cause and proposes a corrected version. The caller re-runs the fix in
the sandbox to verify it.
"""

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.llm.provider import structured_invoke

SYSTEM_PROMPT = """You are an expert debugger. You are given a piece of code and the
error it produced when executed. Diagnose the failure and return a corrected version.

Rules:
- Identify precisely what went wrong and the underlying root cause.
- Return the FULL corrected program in `fixed_code` (not a diff), preserving the
  original intent and structure where possible.
- `fixed_code` must contain ONLY source code — no markdown fences.
- Keep the fix minimal and targeted; do not rewrite unrelated parts.
- `explanation` should briefly state how the fix resolves the error.
"""


class DebugDiagnosis(BaseModel):
    """Structured diagnosis returned by the model."""

    diagnosis: str = Field(description="What went wrong, in plain language.")
    root_cause: str = Field(description="The underlying cause of the failure.")
    fixed_code: str = Field(description="The full corrected source code (no fences).")
    explanation: str = Field(description="How the fix resolves the error.")


def diagnose_and_fix(code: str, error: str, language: str | None = None) -> DebugDiagnosis:
    """Diagnose a failure and return a proposed fix."""
    user_parts = [f"Code:\n{code}", f"\nError / traceback:\n{error}"]
    if language:
        user_parts.insert(0, f"Language: {language}\n")

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content="\n".join(user_parts)),
    ]
    return structured_invoke(DebugDiagnosis, messages)
