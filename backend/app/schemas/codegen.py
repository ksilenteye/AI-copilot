"""Request/response models for the code generation and memory endpoints."""

from typing import Optional

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=1,
        description="Natural-language description of the code to generate.",
    )
    language: Optional[str] = Field(
        default=None,
        description="Target language (e.g. 'python', 'typescript'). "
        "If omitted, the model chooses the most suitable language.",
    )
    include_tests: bool = Field(
        default=False,
        description="Whether to also generate basic unit-test stubs.",
    )
    session_id: Optional[str] = Field(
        default=None,
        description="Existing session to attach this generation to. "
        "If omitted, a new session is created and returned.",
    )
    use_memory: bool = Field(
        default=False,
        description="If true, recall similar past work and use it as context (RAG).",
    )


class CodeArtifact(BaseModel):
    """The model's structured output for a generation (no storage metadata)."""

    code: str = Field(description="The generated source code.")
    language: str = Field(description="The language of the generated code.")
    explanation: str = Field(
        description="A short natural-language explanation of the code."
    )


class GenerateResponse(CodeArtifact):
    """API response: the generated artifact plus storage metadata."""

    session_id: Optional[str] = Field(
        default=None, description="Session this generation was stored under."
    )
    interaction_id: Optional[str] = Field(
        default=None, description="Unique id of the stored interaction."
    )
    notice: Optional[str] = Field(
        default=None, description="Set when the Groq token limit was hit and a fallback was used."
    )


class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural-language search query.")
    k: int = Field(default=5, ge=1, le=20, description="Max results to return.")


class MemoryItem(BaseModel):
    id: str
    session_id: str
    prompt: str
    language: Optional[str] = None
    code: Optional[str] = None
    explanation: Optional[str] = None
    distance: Optional[float] = Field(
        default=None, description="Semantic distance (lower = more similar)."
    )


class HistoryItem(BaseModel):
    id: str
    session_id: str
    kind: str
    prompt: str
    language: Optional[str] = None
    code: Optional[str] = None
    explanation: Optional[str] = None
    created_at: str
