"""FastAPI application entry point.

Milestones:
  1. Code Generation — /generate backed by the Groq-hosted LLaMA model.
  2. Contextual Memory — SQLite + ChromaDB persistence, session history, and
     RAG-augmented generation.
  3. Sandbox + Debugging + Test Generation — /execute runs code in a subprocess
     sandbox; /debug diagnoses and fixes failures and re-runs to verify; and
     /generate-tests writes unit tests and runs them.
  4. Agent Orchestration — /agent runs a LangGraph ReAct agent that autonomously
     chains generation, execution, debugging, testing, and recall to complete a
     task end to end.
  5. Repository Review + Security Scan — /review/security scans a snippet, and
     /review/repo fetches a GitHub repo's files and reviews them for quality,
     best-practice, and security issues (deterministic scanner + LLM review).
  6. Implementation Logic Explanation — /explain breaks a function or code block
     into a step-by-step natural-language walkthrough.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.agents.codegen import generate_code
from app.agents.debug import diagnose_and_fix
from app.agents.explain import explain_code
from app.agents.orchestrator import run_agent
from app.agents.tests import generate_tests
from app.llm.provider import TokenLimitError, get_notice
from app.memory import service as memory
from app.review import service as review_service
from app.review.github_client import GitHubError
from app.sandbox import runner
from app.schemas.agent import AgentRequest, AgentResponse
from app.schemas.codegen import (
    GenerateRequest,
    GenerateResponse,
    HistoryItem,
    MemoryItem,
    MemorySearchRequest,
)
from app.schemas.explain import ExplainRequest, ExplainResponse
from app.schemas.review import (
    RepoReviewRequest,
    RepoReviewResponse,
    SecurityScanRequest,
    SecurityScanResponse,
)
from app.schemas.sandbox import (
    DebugRequest,
    DebugResponse,
    ExecuteRequest,
    ExecutionResult,
    GenerateTestsRequest,
    GenerateTestsResponse,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize the local stores (create SQLite tables) before serving.
    memory.init()
    yield


app = FastAPI(
    title="AI Software Development Copilot",
    description="Autonomous coding assistant — Code Generation + Contextual Memory.",
    version="0.2.0",
    lifespan=lifespan,
)

# Allow the future React frontend (local dev) to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(TokenLimitError)
async def _token_limit_handler(request: Request, exc: TokenLimitError) -> JSONResponse:
    # Groq quota exhausted and no fallback configured — 429 with a clear message.
    return JSONResponse(status_code=429, content={"detail": str(exc)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/generate", response_model=GenerateResponse)
def generate(req: GenerateRequest) -> GenerateResponse:
    try:
        # RAG: optionally recall similar past work to steer the generation.
        context = (
            memory.build_context_snippets(req.prompt, k=3) if req.use_memory else None
        )

        artifact = generate_code(
            prompt=req.prompt,
            language=req.language,
            include_tests=req.include_tests,
            memory_context=context,
        )

        # Persist to both stores and return the storage metadata.
        session_id, interaction_id = memory.record_generation(
            prompt=req.prompt,
            response=artifact,
            session_id=req.session_id,
        )

        return GenerateResponse(
            **artifact.model_dump(),
            session_id=session_id,
            interaction_id=interaction_id,
            notice=get_notice(),
        )
    except TokenLimitError:
        raise  # handled globally -> 429 "You have used your token limit"
    except RuntimeError as exc:
        # Missing/invalid configuration (e.g. Groq_API not set).
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - surface upstream errors clearly
        raise HTTPException(
            status_code=502, detail=f"Code generation failed: {exc}"
        ) from exc


@app.get("/sessions/{session_id}/history", response_model=list[HistoryItem])
def session_history(session_id: str, limit: int = 50) -> list[HistoryItem]:
    rows = memory.get_history(session_id, limit)
    return [HistoryItem(**row) for row in rows]


@app.post("/memory/search", response_model=list[MemoryItem])
def memory_search(req: MemorySearchRequest) -> list[MemoryItem]:
    try:
        items = memory.search_memory(req.query, req.k)
        return [MemoryItem(**item) for item in items]
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502, detail=f"Memory search failed: {exc}"
        ) from exc


# --- Milestone 3: Sandbox + Debugging + Test Generation ---------------------


@app.post("/execute", response_model=ExecutionResult)
def execute(req: ExecuteRequest) -> ExecutionResult:
    """Run code in the subprocess sandbox and return the captured result."""
    result = runner.run(
        code=req.code,
        language=req.language,
        stdin=req.stdin,
        timeout=req.timeout,
    )
    return ExecutionResult(**result)


@app.post("/debug", response_model=DebugResponse)
def debug(req: DebugRequest) -> DebugResponse:
    try:
        # Establish the failing behaviour: use the supplied error, else run it.
        before = runner.run(code=req.code, language=req.language or "python", timeout=req.timeout)
        error_text = req.error or before["stderr"]
        had_error = bool(req.error) or before["exit_code"] != 0

        if not had_error:
            # Nothing to fix — report the clean run and return early.
            return DebugResponse(
                ran_before=ExecutionResult(**before),
                had_error=False,
                verified=True,
                ran_after=ExecutionResult(**before),
            )

        fix = diagnose_and_fix(req.code, error_text, language=req.language)

        # Verify the fix by re-running it in the sandbox.
        after = runner.run(
            code=fix.fixed_code, language=req.language or "python", timeout=req.timeout
        )
        verified = after["exit_code"] == 0 and not after["timed_out"]

        session_id, interaction_id = memory.record_interaction(
            kind="debug",
            prompt=f"Debug failing code: {error_text.strip().splitlines()[-1] if error_text.strip() else 'runtime error'}",
            language=req.language,
            code=fix.fixed_code,
            explanation=f"{fix.diagnosis} Root cause: {fix.root_cause}. {fix.explanation}",
            session_id=req.session_id,
        )

        return DebugResponse(
            ran_before=ExecutionResult(**before),
            had_error=True,
            diagnosis=fix.diagnosis,
            root_cause=fix.root_cause,
            fixed_code=fix.fixed_code,
            explanation=fix.explanation,
            verified=verified,
            ran_after=ExecutionResult(**after),
            session_id=session_id,
            interaction_id=interaction_id,
            notice=get_notice(),
        )
    except TokenLimitError:
        raise
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Debugging failed: {exc}") from exc


@app.post("/generate-tests", response_model=GenerateTestsResponse)
def generate_tests_endpoint(req: GenerateTestsRequest) -> GenerateTestsResponse:
    try:
        generated = generate_tests(req.code, language=req.language)

        # Run the generated test file in the sandbox to confirm it passes.
        execution = runner.run(
            code=generated.test_code,
            language=req.language or "python",
            timeout=req.timeout,
        )
        passed = execution["exit_code"] == 0 and not execution["timed_out"]

        session_id, interaction_id = memory.record_interaction(
            kind="test",
            prompt="Generate unit tests for provided code",
            language=req.language,
            code=generated.test_code,
            explanation=generated.notes or f"Tests generated with {generated.framework}.",
            session_id=req.session_id,
        )

        return GenerateTestsResponse(
            test_code=generated.test_code,
            framework=generated.framework,
            execution=ExecutionResult(**execution),
            passed=passed,
            session_id=session_id,
            interaction_id=interaction_id,
            notice=get_notice(),
        )
    except TokenLimitError:
        raise
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502, detail=f"Test generation failed: {exc}"
        ) from exc


# --- Milestone 4: Agent Orchestration (LangGraph) ---------------------------


@app.post("/agent", response_model=AgentResponse)
def agent(req: AgentRequest) -> AgentResponse:
    try:
        result = run_agent(req.task, max_steps=req.max_steps)

        tools_used = ", ".join(dict.fromkeys(s["tool"] for s in result["steps"])) or "none"
        session_id, interaction_id = memory.record_interaction(
            kind="agent",
            prompt=req.task,
            language="python" if result.get("code") else None,
            code=result.get("code"),
            explanation=f"{result['answer']}\n\n(Tools used: {tools_used}.)",
            session_id=req.session_id,
            embed_document=f"{req.task}\n\n{result['answer']}",
        )

        return AgentResponse(
            answer=result["answer"],
            code=result.get("code"),
            test_code=result.get("test_code"),
            steps=result["steps"],
            session_id=session_id,
            interaction_id=interaction_id,
            notice=result.get("notice"),
        )
    except TokenLimitError:
        raise
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Agent run failed: {exc}") from exc


# --- Milestone 5: Repository Review + Security Scan -------------------------


@app.post("/review/security", response_model=SecurityScanResponse)
def review_security(req: SecurityScanRequest) -> SecurityScanResponse:
    try:
        result = review_service.review_snippet(req.code, language=req.language)
        return SecurityScanResponse(**result, notice=get_notice())
    except TokenLimitError:
        raise
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Security scan failed: {exc}") from exc


@app.post("/review/repo", response_model=RepoReviewResponse)
def review_repo(req: RepoReviewRequest) -> RepoReviewResponse:
    try:
        report = review_service.review_repository(
            repo=req.repo,
            ref=req.ref,
            path_prefix=req.path_prefix,
            max_files=req.max_files,
        )

        session_id, interaction_id = memory.record_interaction(
            kind="review",
            prompt=f"Review repository {req.repo}",
            explanation=report["summary"],
            session_id=req.session_id,
            embed_document=f"Code review of {req.repo}: {report['summary']}",
        )
        report["session_id"] = session_id
        report["interaction_id"] = interaction_id

        return RepoReviewResponse(**report, notice=get_notice())
    except GitHubError as exc:
        # Bad repo name / not found / no access — a client-side problem.
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TokenLimitError:
        raise
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Repository review failed: {exc}") from exc


# --- Milestone 6: Implementation Logic Explanation --------------------------


@app.post("/explain", response_model=ExplainResponse)
def explain(req: ExplainRequest) -> ExplainResponse:
    try:
        explanation = explain_code(
            req.code, language=req.language, detail_level=req.detail_level
        )

        session_id, interaction_id = memory.record_interaction(
            kind="explain",
            prompt="Explain code logic",
            language=req.language,
            code=req.code,
            explanation=explanation.overview,
            session_id=req.session_id,
        )

        return ExplainResponse(
            **explanation.model_dump(),
            session_id=session_id,
            interaction_id=interaction_id,
            notice=get_notice(),
        )
    except TokenLimitError:
        raise
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Explanation failed: {exc}") from exc
