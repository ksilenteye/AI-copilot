"""Agent orchestration (LangGraph).

A ReAct-style agent that autonomously chains the copilot's existing capabilities
— code generation, sandbox execution, debugging, test generation, and memory
recall — to satisfy a natural-language task in multiple steps.

Design note — workspace by reference:
    The Groq-hosted LLaMA model reliably produces *invalid* function-call JSON when
    a tool argument contains source code with quotes/backslashes (Groq then rejects
    the whole request with `tool_use_failed`). To avoid ever passing code through
    tool arguments, the tools operate on a shared, per-run "workspace": `generate_code`
    sets the current program, and `run_code`/`debug_code`/`generate_tests`/`explain_code`
    all act on that current program with no code arguments. The workspace is
    thread-local so concurrent requests (FastAPI's sync threadpool) don't collide.
"""

import json
import threading
from functools import lru_cache, wraps

from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

# Aliased so the tool wrappers below can reuse the capability names cleanly.
from app.agents.codegen import generate_code as _generate_code
from app.agents.debug import diagnose_and_fix as _diagnose_and_fix
from app.agents.explain import explain_code as _explain_code
from app.agents.tests import generate_tests as _generate_tests
from app.llm.gemini_client import gemini_available, get_gemini_llm
from app.llm.groq_client import get_llm
from app.llm.provider import (
    BOTH_EXHAUSTED_ERROR,
    TOKEN_LIMIT_ERROR,
    TOKEN_LIMIT_NOTICE,
    TokenLimitError,
    is_rate_limit,
)
from app.memory import service as memory
from app.sandbox import runner

SYSTEM_PROMPT = """You are an autonomous software engineering agent. You complete a
coding task by working on a single "current program" using your tools.

IMPORTANT: never paste source code into tool arguments. The tools already share the
current program, so you call them with little or no arguments:

- `generate_code(requirement)` — write code for a requirement; it becomes the current
  program.
- `run_code()` — execute the current program in a sandbox and see its output/errors.
- `debug_code()` — if the last run failed, diagnose and fix the current program, which
  is then updated to the corrected version. Run it again to confirm.
- `generate_tests()` — write unit tests for the current program and run them.
- `explain_code()` — get a step-by-step explanation of the current program.
- `recall_memory(query)` — look up relevant prior work before generating from scratch.

Typical flow: generate_code → run_code → (debug_code → run_code if it failed) →
generate_tests. Always run the code before declaring success. When done, give a concise
summary: what you built, that it runs, and whether its tests pass. Do NOT paste the code
in your summary — it is captured automatically.
"""


# --- Per-run workspace ------------------------------------------------------
# A process-global dict, not thread-local: LangGraph runs tool calls in a
# separate thread from run_agent(), so the tools and run_agent() must share one
# ordinary global to see each other's writes. Concurrent agent runs are serialized
# by _WS_LOCK (held for the whole run) so their workspaces never interleave.

_WS: dict = {}
_WS_LOCK = threading.Lock()


def _workspace() -> dict:
    return _WS


def _reset_workspace() -> None:
    _WS.clear()


def _fmt_execution(result: dict) -> str:
    """Compact, model-friendly rendering of a sandbox run."""
    status = "TIMED OUT" if result["timed_out"] else f"exit code {result['exit_code']}"
    return (
        f"[{status}] in {result['duration_ms']}ms\n"
        f"stdout:\n{result['stdout'] or '(empty)'}\n"
        f"stderr:\n{result['stderr'] or '(empty)'}"
    )


def _preview(code: str, n: int = 8) -> str:
    lines = code.splitlines()
    head = "\n".join(lines[:n])
    return head + ("\n…" if len(lines) > n else "")


# --- Tools ------------------------------------------------------------------
# Every tool body is wrapped so an internal failure returns an error string rather
# than raising — a single failing tool must not abort the whole agent run.


def _safe(fn):
    # functools.wraps preserves the wrapped signature (via __wrapped__) so @tool
    # still infers the correct argument schema — a plain wrapper would expose only
    # (*args, **kwargs) and drop the real parameters.
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001
            return f"ERROR: {type(exc).__name__}: {exc}. Try a different approach or proceed with what you have."

    return wrapper


@tool("generate_code")
@_safe
def generate_code_tool(requirement: str, language: str = "python") -> str:
    """Write code for a requirement. It becomes the current program. Pass only the
    natural-language requirement — never source code."""
    artifact = _generate_code(requirement, language=language)
    ws = _workspace()
    ws["code"] = artifact.code
    ws["language"] = artifact.language or language
    return (
        f"Generated {len(artifact.code.splitlines())} lines of {ws['language']}. "
        f"It is now the current program.\nPreview:\n{_preview(artifact.code)}"
    )


@tool("run_code")
@_safe
def run_code_tool() -> str:
    """Execute the current program in the sandbox and return its output/errors."""
    ws = _workspace()
    if not ws.get("code"):
        return "No current program yet. Call generate_code first."
    result = runner.run(ws["code"], language="python", timeout=10)
    ws["last_stderr"] = result["stderr"]
    ws["last_ok"] = result["exit_code"] == 0 and not result["timed_out"]
    return _fmt_execution(result)


@tool("debug_code")
@_safe
def debug_code_tool() -> str:
    """Diagnose and fix the current program using the last run's error. Updates the
    current program to the corrected version."""
    ws = _workspace()
    if not ws.get("code"):
        return "No current program yet. Call generate_code first."
    error = ws.get("last_stderr") or "No captured error; run_code has not failed."
    fix = _diagnose_and_fix(ws["code"], error, language="python")
    ws["code"] = fix.fixed_code  # the fix becomes the current program
    return json.dumps(
        {
            "diagnosis": fix.diagnosis,
            "root_cause": fix.root_cause,
            "note": "The current program has been updated to the fixed version. Run it to verify.",
        }
    )


@tool("generate_tests")
@_safe
def generate_tests_tool() -> str:
    """Write unit tests for the current program, run them, and report the result."""
    ws = _workspace()
    if not ws.get("code"):
        return "No current program yet. Call generate_code first."
    generated = _generate_tests(ws["code"], language="python")
    execution = runner.run(generated.test_code, language="python", timeout=15)
    passed = execution["exit_code"] == 0 and not execution["timed_out"]
    ws["test_code"] = generated.test_code
    return json.dumps(
        {"passed": passed, "execution": _fmt_execution(execution), "tests_preview": _preview(generated.test_code)}
    )


@tool("explain_code")
@_safe
def explain_code_tool() -> str:
    """Explain what the current program does, step by step."""
    ws = _workspace()
    if not ws.get("code"):
        return "No current program yet. Call generate_code first."
    exp = _explain_code(ws["code"], language="python")
    return json.dumps(
        {
            "overview": exp.overview,
            "steps": exp.steps,
            "key_points": exp.key_points,
            "inputs_outputs": exp.inputs_outputs,
            "complexity": exp.complexity,
        }
    )


@tool("recall_memory")
@_safe
def recall_memory_tool(query: str) -> str:
    """Search prior interactions (past code, fixes, tests) for relevant context."""
    hits = memory.search_memory(query, k=3)
    if not hits:
        return "No relevant prior work found."
    return json.dumps(
        [{"prompt": h["prompt"], "language": h["language"], "code": h["code"]} for h in hits]
    )


TOOLS = [
    generate_code_tool,
    run_code_tool,
    debug_code_tool,
    generate_tests_tool,
    explain_code_tool,
    recall_memory_tool,
]


@lru_cache(maxsize=1)
def _agent():
    """Build (once) the compiled ReAct agent on Groq (primary)."""
    return create_react_agent(get_llm(), TOOLS, prompt=SYSTEM_PROMPT)


@lru_cache(maxsize=1)
def _gemini_agent():
    """Build (once) the compiled ReAct agent on Gemini (fallback), or None."""
    llm = get_gemini_llm()
    if llm is None:
        return None
    return create_react_agent(llm, TOOLS, prompt=SYSTEM_PROMPT)


def _extract_steps(messages: list) -> list[dict]:
    """Turn the message trace into the ordered list of tool calls the agent made."""
    steps = []
    for msg in messages:
        for call in getattr(msg, "tool_calls", None) or []:
            steps.append({"tool": call["name"], "args": call.get("args", {})})
    return steps


def _is_tool_use_failure(exc: Exception) -> bool:
    text = str(exc)
    return "tool_use_failed" in text or "Failed to call a function" in text


def _content_to_text(content) -> str:
    """Normalize an AIMessage's content to a plain string.

    Groq returns ``content`` as a string, but Gemini (and some others) return a list
    of content-block dicts like ``[{"type": "text", "text": "..."}]``. Flatten those
    to text so the response always carries a valid string.
    """
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                parts.append(block.get("text") or block.get("content") or "")
        return "\n".join(p for p in parts if p)
    return "" if content is None else str(content)


def _invoke_agent(agent, task: str, max_steps: int):
    return agent.invoke(
        {"messages": [("user", task)]},
        config={"recursion_limit": max_steps * 2},
    )


def run_agent(task: str, max_steps: int = 12) -> dict:
    """Run the orchestration agent on a task.

    Returns {answer, steps, code, test_code, notice}. Retries transient Groq
    tool-call formatting failures; on a Groq rate-limit / quota error, falls back
    to the Gemini agent (recording a notice) or raises TokenLimitError if no Gemini
    key is configured.
    """
    with _WS_LOCK:
        _reset_workspace()

        messages = None
        notice = None
        last_exc = None
        for _attempt in range(3):
            try:
                result = _invoke_agent(_agent(), task, max_steps)
                messages = result["messages"]
                break
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if _is_tool_use_failure(exc):
                    continue  # model mis-formatted a tool call; try again
                if is_rate_limit(exc):
                    fallback = _gemini_agent()
                    if fallback is None:
                        raise TokenLimitError(TOKEN_LIMIT_ERROR) from exc
                    notice = TOKEN_LIMIT_NOTICE
                    try:
                        result = _invoke_agent(fallback, task, max_steps)
                    except Exception as fallback_exc:  # noqa: BLE001
                        if is_rate_limit(fallback_exc):
                            raise TokenLimitError(BOTH_EXHAUSTED_ERROR) from fallback_exc
                        raise
                    messages = result["messages"]
                    break
                raise

        ws = dict(_workspace())  # snapshot before releasing the lock

    if messages is None:
        # All retries hit the same tool-call formatting failure.
        if ws.get("code"):
            return {
                "answer": (
                    "The agent generated a program but the model repeatedly failed to "
                    "format a tool call, so the run could not fully complete. The code "
                    "produced so far is included below."
                ),
                "steps": [],
                "code": ws.get("code"),
                "test_code": ws.get("test_code"),
                "notice": notice,
            }
        raise last_exc

    answer = _content_to_text(messages[-1].content) if messages else ""
    return {
        "answer": answer,
        "steps": _extract_steps(messages),
        "code": ws.get("code"),
        "test_code": ws.get("test_code"),
        "notice": notice,
    }
