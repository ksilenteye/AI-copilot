"""Request/response models for the LangGraph orchestration endpoint."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class AgentRequest(BaseModel):
    task: str = Field(
        ...,
        min_length=1,
        description="Natural-language task for the agent to complete autonomously.",
    )
    session_id: Optional[str] = Field(
        default=None, description="Session to attach this agent run to."
    )
    max_steps: int = Field(
        default=12, ge=1, le=25, description="Upper bound on agent tool-calling steps."
    )


class AgentStep(BaseModel):
    tool: str = Field(description="Name of the tool the agent invoked.")
    args: dict[str, Any] = Field(default_factory=dict, description="Arguments passed to the tool.")


class AgentResponse(BaseModel):
    answer: str = Field(description="The agent's final summary.")
    code: Optional[str] = Field(
        default=None, description="The final code the agent generated/fixed, if any."
    )
    test_code: Optional[str] = Field(
        default=None, description="Unit tests the agent generated, if any."
    )
    steps: list[AgentStep] = Field(
        default_factory=list, description="Ordered trace of tool calls the agent made."
    )
    session_id: Optional[str] = None
    interaction_id: Optional[str] = None
    notice: Optional[str] = Field(
        default=None, description="Set when the Groq token limit was hit and a fallback was used."
    )
