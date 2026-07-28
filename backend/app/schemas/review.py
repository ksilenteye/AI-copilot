"""Request/response models for the repository review and security scan endpoints."""

from typing import Optional

from pydantic import BaseModel, Field


class SecurityFinding(BaseModel):
    rule: str = Field(description="Identifier of the matched rule.")
    severity: str = Field(description="high | medium | low.")
    line: int = Field(description="1-based line number of the match.")
    snippet: str = Field(description="The offending source line (trimmed).")
    message: str = Field(description="Why this is a risk.")


# --- /review/security -------------------------------------------------------


class SecurityScanRequest(BaseModel):
    code: str = Field(..., min_length=1, description="Source code to scan.")
    language: Optional[str] = Field(default=None, description="Language hint (e.g. python).")


class SecurityScanResponse(BaseModel):
    security_findings: list[SecurityFinding] = Field(default_factory=list)
    quality_issues: list[str] = Field(default_factory=list)
    best_practice_violations: list[str] = Field(default_factory=list)
    security_concerns: list[str] = Field(default_factory=list)
    summary: str = ""
    notice: Optional[str] = Field(
        default=None, description="Set when the Groq token limit was hit and a fallback was used."
    )


# --- /review/repo -----------------------------------------------------------


class RepoReviewRequest(BaseModel):
    repo: str = Field(
        ...,
        min_length=3,
        description="Repository in 'owner/name' form (e.g. 'psf/requests').",
    )
    ref: Optional[str] = Field(default=None, description="Branch/tag/SHA (default branch if omitted).")
    path_prefix: Optional[str] = Field(
        default=None, description="Only review files under this path prefix."
    )
    max_files: int = Field(default=5, ge=1, le=25, description="Max files to review.")
    session_id: Optional[str] = Field(default=None, description="Session to attach to.")


class FileReviewResult(BaseModel):
    path: str
    language: str
    security_findings: list[SecurityFinding] = Field(default_factory=list)
    quality_issues: list[str] = Field(default_factory=list)
    best_practice_violations: list[str] = Field(default_factory=list)
    security_concerns: list[str] = Field(default_factory=list)
    summary: str = ""


class RepoReviewResponse(BaseModel):
    repo: str
    files_reviewed: int
    total_candidates: int = Field(description="Total code files found in the repo.")
    total_security_findings: int
    files: list[FileReviewResult] = Field(default_factory=list)
    summary: str = ""
    session_id: Optional[str] = None
    interaction_id: Optional[str] = None
    notice: Optional[str] = Field(
        default=None, description="Set when the Groq token limit was hit and a fallback was used."
    )
