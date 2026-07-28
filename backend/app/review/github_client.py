"""Minimal GitHub REST API client.

Lists a repository's source files and fetches their contents so the reviewer can
scan them. Uses the REST API directly (via ``requests``) with the token from
``.env`` — no extra dependency, authenticated at 5000 requests/hour.
"""

import base64

import requests

from app.config import require_github_token

_API = "https://api.github.com"
_TIMEOUT = 20

# Extensions worth reviewing as source code.
CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rb", ".rs",
    ".c", ".cc", ".cpp", ".h", ".hpp", ".cs", ".php", ".sh", ".sql",
}

# Skip generated/vendored/noise paths.
_SKIP_DIRS = ("node_modules/", "vendor/", "dist/", "build/", ".venv/", "__pycache__/")

# Don't pull very large files into the model.
_MAX_FILE_BYTES = 40_000


class GitHubError(RuntimeError):
    """Raised when the GitHub API returns an error or the repo is unusable."""


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {require_github_token()}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _ext(path: str) -> str:
    dot = path.rfind(".")
    return path[dot:].lower() if dot != -1 else ""


def _default_branch(repo: str) -> str:
    r = requests.get(f"{_API}/repos/{repo}", headers=_headers(), timeout=_TIMEOUT)
    if r.status_code == 404:
        raise GitHubError(f"Repository {repo!r} not found (or no access).")
    if r.status_code != 200:
        raise GitHubError(f"GitHub API error {r.status_code} for {repo!r}: {r.text[:200]}")
    return r.json().get("default_branch", "main")


def list_code_files(repo: str, ref: str | None = None, path_prefix: str | None = None) -> list[str]:
    """Return the repo's code-file paths (recursive), filtered and de-noised."""
    ref = ref or _default_branch(repo)
    r = requests.get(
        f"{_API}/repos/{repo}/git/trees/{ref}",
        headers=_headers(),
        params={"recursive": "1"},
        timeout=_TIMEOUT,
    )
    if r.status_code != 200:
        raise GitHubError(f"Could not read tree for {repo}@{ref}: {r.status_code} {r.text[:200]}")

    tree = r.json().get("tree", [])
    paths = []
    for node in tree:
        if node.get("type") != "blob":
            continue
        p = node["path"]
        if _ext(p) not in CODE_EXTENSIONS:
            continue
        if any(skip in p for skip in _SKIP_DIRS):
            continue
        if path_prefix and not p.startswith(path_prefix):
            continue
        paths.append(p)
    return paths


def fetch_file(repo: str, path: str, ref: str | None = None) -> str | None:
    """Fetch a single file's text content, or None if too large/binary/missing."""
    params = {"ref": ref} if ref else {}
    r = requests.get(
        f"{_API}/repos/{repo}/contents/{path}",
        headers=_headers(),
        params=params,
        timeout=_TIMEOUT,
    )
    if r.status_code != 200:
        return None
    data = r.json()
    if data.get("encoding") != "base64" or data.get("size", 0) > _MAX_FILE_BYTES:
        return None
    try:
        return base64.b64decode(data["content"]).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return None  # binary or undecodable


def fetch_repo_files(
    repo: str,
    ref: str | None = None,
    path_prefix: str | None = None,
    max_files: int = 5,
) -> tuple[list[dict], int]:
    """Fetch up to ``max_files`` code files.

    Returns (files, total_candidates) where each file is {path, content} and
    total_candidates is how many code files the repo has in total (so callers can
    report what was sampled vs. skipped).
    """
    ref = ref or _default_branch(repo)
    candidates = list_code_files(repo, ref=ref, path_prefix=path_prefix)

    files = []
    for path in candidates:
        if len(files) >= max_files:
            break
        content = fetch_file(repo, path, ref=ref)
        if content is not None:
            files.append({"path": path, "content": content})
    return files, len(candidates)
