"""Request/response models for the sandbox, debugging, and test-generation endpoints."""

from typing import Optional

from pydantic import BaseModel, Field


class ExecutionResult(BaseModel):
    """Outcome of running code in the sandbox."""

    exit_code: int = Field(description="Process exit code (-1 if it never ran / timed out).")
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False
    duration_ms: int = 0


# --- /execute ---------------------------------------------------------------


class ExecuteRequest(BaseModel):
    code: str = Field(..., min_length=1, description="Source code to run.")
    language: str = Field(default="python", description="Only Python is executable.")
    stdin: Optional[str] = Field(default=None, description="Optional stdin fed to the process.")
    timeout: int = Field(default=10, ge=1, le=30, description="Wall-clock timeout in seconds.")


# --- /debug -----------------------------------------------------------------


class DebugRequest(BaseModel):
    code: str = Field(..., min_length=1, description="Code to run and, if it fails, fix.")
    language: Optional[str] = Field(default="python")
    error: Optional[str] = Field(
        default=None,
        description="Optional pre-supplied error/trace. If omitted, the sandbox run "
        "produces one.",
    )
    session_id: Optional[str] = Field(default=None, description="Session to attach to.")
    timeout: int = Field(default=10, ge=1, le=30)


class DebugResponse(BaseModel):
    ran_before: ExecutionResult = Field(description="Result of running the original code.")
    had_error: bool = Field(description="Whether the original code failed.")
    diagnosis: Optional[str] = Field(default=None, description="What went wrong.")
    root_cause: Optional[str] = Field(default=None, description="Underlying cause of the failure.")
    fixed_code: Optional[str] = Field(default=None, description="Proposed corrected code.")
    explanation: Optional[str] = Field(default=None, description="How the fix resolves the issue.")
    verified: bool = Field(
        default=False, description="True if the fixed code ran cleanly in the sandbox."
    )
    ran_after: Optional[ExecutionResult] = Field(
        default=None, description="Result of running the fixed code."
    )
    session_id: Optional[str] = None
    interaction_id: Optional[str] = None
    notice: Optional[str] = Field(
        default=None, description="Set when the Groq token limit was hit and a fallback was used."
    )


# --- /generate-tests --------------------------------------------------------


class GenerateTestsRequest(BaseModel):
    code: str = Field(..., min_length=1, description="Code to generate unit tests for.")
    language: Optional[str] = Field(default="python")
    session_id: Optional[str] = Field(default=None)
    timeout: int = Field(default=15, ge=1, le=30)


class GenerateTestsResponse(BaseModel):
    test_code: str = Field(description="The generated, self-contained test file.")
    framework: str = Field(description="Test framework used (e.g. unittest).")
    execution: ExecutionResult = Field(description="Result of running the tests in the sandbox.")
    passed: bool = Field(description="True if the test run exited cleanly.")
    session_id: Optional[str] = None
    interaction_id: Optional[str] = None
    notice: Optional[str] = Field(
        default=None, description="Set when the Groq token limit was hit and a fallback was used."
    )
