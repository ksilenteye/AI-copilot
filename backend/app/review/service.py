"""Repository review service.

Coordinates fetching a repo's files, running the deterministic security scanner
and the LLM reviewer over each, and aggregating the results into one report.
"""

from app.review import github_client, reviewer, security
from app.review.reviewer import _language_for


def review_snippet(code: str, language: str | None = None) -> dict:
    """Review a single code snippet (no GitHub needed).

    Returns {security_findings, quality_issues, best_practice_violations,
    security_concerns, summary}.
    """
    findings = security.scan_code(code)
    llm = reviewer.review_file(f"snippet.{language or 'py'}", code)
    return {
        "security_findings": findings,
        "quality_issues": llm.quality_issues,
        "best_practice_violations": llm.best_practice_violations,
        "security_concerns": llm.security_concerns,
        "summary": llm.summary,
    }


def review_repository(
    repo: str,
    ref: str | None = None,
    path_prefix: str | None = None,
    max_files: int = 5,
) -> dict:
    """Fetch and review up to ``max_files`` of a repo's code files.

    Returns a structured report: per-file reviews plus repo-level aggregates.
    """
    files, total_candidates = github_client.fetch_repo_files(
        repo, ref=ref, path_prefix=path_prefix, max_files=max_files
    )

    file_reports = []
    total_security = 0
    for f in files:
        sec_findings = security.scan_code(f["content"])
        review = reviewer.review_file(f["path"], f["content"])
        total_security += len(sec_findings)
        file_reports.append(
            {
                "path": f["path"],
                "language": _language_for(f["path"]),
                "security_findings": sec_findings,
                "quality_issues": review.quality_issues,
                "best_practice_violations": review.best_practice_violations,
                "security_concerns": review.security_concerns,
                "summary": review.summary,
            }
        )

    return {
        "repo": repo,
        "files_reviewed": len(file_reports),
        "total_candidates": total_candidates,
        "total_security_findings": total_security,
        "files": file_reports,
        "summary": (
            f"Reviewed {len(file_reports)} of {total_candidates} code file(s) in {repo}; "
            f"{total_security} deterministic security finding(s) flagged."
        ),
    }
