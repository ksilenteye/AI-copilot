"""LLM-based code reviewer.

For a single file, the Groq-hosted LLaMA model produces a structured review:
quality issues, best-practice violations, security concerns, and a short summary.
Paired with the deterministic scanner in ``security.py`` for the full picture.
"""

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.llm.provider import structured_invoke

SYSTEM_PROMPT = """You are a senior code reviewer. Review the given source file and
report concrete, actionable findings. Be specific and concise; do not invent issues.

Return:
- `quality_issues`: readability, naming, complexity, dead code, error handling, etc.
- `best_practice_violations`: idiom/convention violations for the file's language.
- `security_concerns`: injection, secrets, unsafe input handling, unsafe APIs, etc.
- `summary`: one or two sentences on the file's overall health.

If a category has no findings, return an empty list for it.
"""


class FileReview(BaseModel):
    """Structured review of a single file."""

    quality_issues: list[str] = Field(default_factory=list)
    best_practice_violations: list[str] = Field(default_factory=list)
    security_concerns: list[str] = Field(default_factory=list)
    summary: str = Field(default="")


def _language_for(path: str) -> str:
    ext = path[path.rfind(".") :].lower() if "." in path else ""
    return {
        ".py": "python", ".js": "javascript", ".ts": "typescript", ".tsx": "typescript",
        ".jsx": "javascript", ".java": "java", ".go": "go", ".rb": "ruby", ".rs": "rust",
        ".c": "c", ".cc": "cpp", ".cpp": "cpp", ".cs": "csharp", ".php": "php",
        ".sh": "bash", ".sql": "sql",
    }.get(ext, "text")


def review_file(path: str, content: str) -> FileReview:
    """Produce a structured review for one file."""
    language = _language_for(path)
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"File: {path}\nLanguage: {language}\n\n```\n{content}\n```"),
    ]
    return structured_invoke(FileReview, messages)
