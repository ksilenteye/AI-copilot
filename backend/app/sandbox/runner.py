"""Subprocess-based code sandbox.

Runs generated code in a separate Python process with a hard timeout and
captured stdout/stderr. Fully offline, no external dependencies — the primary
sandbox strategy from the README.

Isolation is process-level: the child runs in a throwaway temp directory with
``PYTHONPATH`` stripped so snippets cannot import this application. It is not a
security boundary against hostile code (no seccomp/containerization on Windows);
its job is to safely execute and observe *generated* code and capture failures.
"""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Languages the subprocess sandbox can actually execute here.
SUPPORTED_LANGUAGES = {"python", "py", "python3"}


def _clean_env() -> dict:
    """Child environment with PYTHONPATH removed so snippets can't import `app`."""
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    return env


def run_python(code: str, stdin: str | None = None, timeout: int = 10) -> dict:
    """Execute Python source in a subprocess and capture the result.

    Returns a dict matching ``ExecutionResult``:
    ``{exit_code, stdout, stderr, timed_out, duration_ms}``.
    """
    with tempfile.TemporaryDirectory(prefix="copilot_sbx_") as td:
        script = Path(td) / "snippet.py"
        script.write_text(code, encoding="utf-8")

        start = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(script)],  # -I: isolated mode
                input=stdin,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=td,
                env=_clean_env(),
            )
            duration_ms = int((time.perf_counter() - start) * 1000)
            return {
                "exit_code": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "timed_out": False,
                "duration_ms": duration_ms,
            }
        except subprocess.TimeoutExpired as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return {
                "exit_code": -1,
                "stdout": exc.stdout or "",
                "stderr": (exc.stderr or "")
                + f"\n[sandbox] execution exceeded {timeout}s timeout and was terminated.",
                "timed_out": True,
                "duration_ms": duration_ms,
            }


def run(code: str, language: str = "python", stdin: str | None = None, timeout: int = 10) -> dict:
    """Execute ``code`` for the given language.

    Only Python is executable in this sandbox; other languages return a clear,
    non-crashing result explaining the limitation.
    """
    if (language or "python").lower() in SUPPORTED_LANGUAGES:
        return run_python(code, stdin=stdin, timeout=timeout)

    return {
        "exit_code": -1,
        "stdout": "",
        "stderr": (
            f"[sandbox] language {language!r} is not executable in the subprocess "
            "sandbox; only Python is supported."
        ),
        "timed_out": False,
        "duration_ms": 0,
    }
