"""Request/response models for the implementation-logic explanation endpoint."""

from typing import Optional

from pydantic import BaseModel, Field


class ExplainRequest(BaseModel):
    code: str = Field(..., min_length=1, description="The code to explain.")
    language: Optional[str] = Field(default=None, description="Language hint (e.g. python).")
    detail_level: str = Field(
        default="standard",
        description="How deep the explanation goes: 'brief' | 'standard' | 'detailed'.",
    )
    session_id: Optional[str] = Field(default=None, description="Session to attach to.")


class ExplainResponse(BaseModel):
    overview: str = Field(description="What the code accomplishes and why.")
    steps: list[str] = Field(default_factory=list, description="Step-by-step walkthrough.")
    key_points: list[str] = Field(
        default_factory=list, description="Important concepts, edge cases, or gotchas."
    )
    inputs_outputs: str = Field(default="", description="Inputs consumed and outputs produced.")
    complexity: str = Field(default="", description="Time/space complexity or a brief note.")
    session_id: Optional[str] = None
    interaction_id: Optional[str] = None
    notice: Optional[str] = Field(
        default=None, description="Set when the Groq token limit was hit and a fallback was used."
    )
