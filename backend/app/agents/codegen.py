"""Autonomous code generation.

Builds a prompt, calls the Groq-hosted LLaMA model, and returns structured
output: the generated code, its language, and a short explanation. Optionally
augments the prompt with recalled context from past sessions (RAG).
"""

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm.provider import structured_invoke
from app.schemas.codegen import CodeArtifact

SYSTEM_PROMPT = """You are an expert software engineer acting as an autonomous coding assistant.
Given a natural-language requirement, produce clean, well-structured, production-quality code.

Rules:
- Include clear inline comments explaining non-obvious logic.
- Follow idiomatic conventions and best practices for the chosen language.
- If a target language is specified, use it; otherwise pick the most suitable one.
- {tests_rule}
- The `code` field must contain ONLY source code (no surrounding markdown fences).
- The `explanation` field must briefly describe what the code does and how to use it.
- If prior work from past sessions is provided, reuse its conventions and patterns
  where relevant, but tailor the solution to the current requirement.
"""

TESTS_ON = (
    "Append basic unit-test stubs for the main functionality within the same `code` output, "
    "clearly separated with a comment header."
)
TESTS_OFF = "Do not include test code."


def generate_code(
    prompt: str,
    language: str | None = None,
    include_tests: bool = False,
    memory_context: list[str] | None = None,
) -> CodeArtifact:
    """Generate code from a natural-language requirement.

    If ``memory_context`` is provided, the recalled snippets are included in the
    prompt so the model can build on prior work (RAG-augmented generation).
    """
    system = SYSTEM_PROMPT.format(tests_rule=TESTS_ON if include_tests else TESTS_OFF)

    user_parts = [f"Requirement:\n{prompt}"]
    if language:
        user_parts.append(f"\nTarget language: {language}")
    if memory_context:
        joined = "\n\n---\n\n".join(memory_context)
        user_parts.append(
            f"\nRelevant prior work from past sessions:\n{joined}"
        )

    messages = [
        SystemMessage(content=system),
        HumanMessage(content="\n".join(user_parts)),
    ]

    return structured_invoke(CodeArtifact, messages)
