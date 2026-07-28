"""Implementation-logic explanation agent.

Breaks a function or code block down into a clear, step-by-step natural-language
explanation for faster understanding and onboarding to unfamiliar code.
"""

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.llm.provider import structured_invoke

SYSTEM_PROMPT = """You are a patient senior engineer explaining code to a teammate.
Given a piece of code, explain what it does and how it works in plain language.

Return:
- `overview`: 1-3 sentences on what the code accomplishes and why.
- `steps`: an ordered, step-by-step walkthrough of the control/data flow. Each step
  is a short, self-contained sentence. Reference concrete names from the code.
- `key_points`: important concepts, patterns, edge cases, or gotchas worth noting.
- `inputs_outputs`: what the code takes as input and what it returns/produces.
- `complexity`: time/space complexity if the code has meaningful algorithmic cost,
  otherwise a brief note (e.g. "trivial / constant").

Be accurate and specific to THIS code — do not describe generic concepts.
{detail_rule}
"""

_DETAIL_RULES = {
    "brief": "Keep it concise: a short overview and only the most essential steps.",
    "standard": "Aim for a clear, moderately detailed walkthrough.",
    "detailed": "Be thorough: explain each meaningful line/branch and the reasoning behind it.",
}


class CodeExplanation(BaseModel):
    """Structured explanation of a code block."""

    overview: str = Field(description="What the code accomplishes and why.")
    steps: list[str] = Field(
        default_factory=list, description="Ordered step-by-step walkthrough."
    )
    key_points: list[str] = Field(
        default_factory=list, description="Important concepts, edge cases, or gotchas."
    )
    inputs_outputs: str = Field(default="", description="Inputs consumed and outputs produced.")
    complexity: str = Field(default="", description="Time/space complexity or a brief note.")


def explain_code(
    code: str, language: str | None = None, detail_level: str = "standard"
) -> CodeExplanation:
    """Produce a structured, step-by-step explanation of ``code``."""
    detail_rule = _DETAIL_RULES.get(detail_level, _DETAIL_RULES["standard"])
    system = SYSTEM_PROMPT.format(detail_rule=detail_rule)

    header = f"Language: {language}\n\n" if language else ""
    messages = [
        SystemMessage(content=system),
        HumanMessage(content=f"{header}Explain this code:\n\n```\n{code}\n```"),
    ]
    return structured_invoke(CodeExplanation, messages)
