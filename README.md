# AI Software Development Copilot

> An autonomous, agentic coding assistant for **code generation, debugging & review** — running entirely on free, open-source tools with no paid services or deployment required.

## Overview

The AI Software Development Copilot supports developers across the full development lifecycle. It generates code from natural-language requirements, diagnoses and fixes bugs, reviews repository code for quality and best practices, and explains implementation logic in plain language.

It combines LLM-based reasoning with **tool-calling** and **retrieval-augmented memory (RAG)**, allowing it to maintain context across coding sessions and recall prior interactions, reviews, and fixes. By automating repetitive tasks — boilerplate generation, error triage, test writing, and code walkthroughs — it reduces development time, improves code quality, and speeds up onboarding to unfamiliar codebases.

## Problem & Scenario

Software teams — especially students and early-career developers — spend a disproportionate amount of time writing boilerplate, tracing the root cause of runtime errors, understanding unfamiliar repositories, and manually reviewing code for quality and security issues. Constantly switching between writing, debugging, testing, reading docs, and explaining logic breaks focus and slows delivery.

This project solves that by acting as a **single autonomous coding companion**:

- Uses a Groq-hosted LLaMA model orchestrated through LangChain/LangGraph agents to generate code from specifications.
- Executes and analyzes code in a sandboxed environment to catch and explain errors.
- Scans GitHub repositories via the GitHub API to flag quality and security issues.
- Reasons over past sessions stored in a ChromaDB vector store and SQLite database to give context-aware, explainable answers.

## Key Features

| Module | Description |
| --- | --- |
| **Autonomous Code Generation** | Generates functional, well-structured code across multiple languages from natural-language requirements, complete with inline comments and basic test stubs. |
| **Intelligent Debugging & Error Analysis** | Executes code in a sandbox, captures error traces, diagnoses the root cause, and proposes verified fixes. |
| **Repository Code Review** | Connects to a GitHub repository via API, scans files for code-quality issues and best-practice violations, and generates a structured review report. |
| **Implementation Logic Explanation** | Breaks down complex functions and code blocks into clear, step-by-step natural-language explanations for faster understanding and onboarding. |
| **Contextual Memory & Session Recall** | Stores code, reviews, and conversations as embeddings in a vector database, letting the copilot recall relevant context across sessions (RAG). |
| **Tool-Calling & Workflow Orchestration** | Chains code generation, execution, review, and explanation into a single autonomous, multi-step workflow. |
| **Automated Test Case Generation** | Creates unit tests for generated or reviewed functions and runs them in the sandbox to confirm expected behavior. |
| **Security & Vulnerability Scanning** | Flags common risks — hardcoded secrets, unsafe inputs, injection-prone patterns — with suggested fixes. |

## Tech Stack

The core stack is entirely free and open-source, chosen to be quick to set up without any paid subscriptions. Each component lists an alternative in case the primary tool is rate-limited, unavailable, or blocked in a given environment.

| Category | Primary Tool | Alternative |
| --- | --- | --- |
| AI Engine | Groq API — LLaMA 3.3 70B (free tier) | Google Gemini (auto fallback on quota) · Ollama — local LLaMA 3.1 / Mistral (fully offline) |
| Agent Framework | LangChain + LangGraph | CrewAI (simpler role-based orchestration) |
| Memory / Vector Store | ChromaDB (RAG-based recall) | FAISS (lightweight local vector index) |
| Database | SQLite (local, file-based) | TinyDB (pure-Python JSON store) |
| Repository Access | GitHub REST API (PyGithub) | GitPython (local Git ops, no API limits) |
| Code Sandbox | Python subprocess sandbox | Docker container / RestrictedPython |
| Interface | React, FastAPI | Flask |

## Architecture (high level)

```
Natural-language request
        │
        ▼
  LangGraph agent  ──►  Tool-calling layer
        │                   ├─ Code generation
        │                   ├─ Sandbox execution & debugging
        │                   ├─ GitHub repo review + security scan
        │                   ├─ Test generation
        │                   └─ Logic explanation
        │
        ▼
  RAG memory (ChromaDB embeddings + SQLite)  ◄── recall prior sessions
        │
        ▼
  Explainable, context-aware response
```

## Project Status

Built in vertical milestones, each independently runnable. **Milestones 1–6 are implemented** — a FastAPI backend that turns natural-language prompts into commented code (with optional test stubs) via the Groq-hosted LLaMA model, backed by contextual memory: every interaction is persisted to SQLite and embedded into a local ChromaDB vector store, enabling session history and RAG-augmented recall of prior work across sessions. It also executes code in a subprocess sandbox — running snippets with a hard timeout, diagnosing failures and proposing fixes that are re-run to verify, and generating unit tests that it runs to confirm they pass. A LangGraph ReAct agent ties these together, autonomously chaining generation, execution, debugging, testing, explanation, and recall to complete a task end to end. It reviews GitHub repositories — fetching a repo's files via the REST API and flagging quality, best-practice, and security issues with a deterministic regex scanner plus an LLM reviewer — and explains unfamiliar code as a step-by-step natural-language walkthrough. A **React + Vite frontend** (Milestone 7) ties the whole backend together in a tabbed UI (Generate, Explain, Debug, Tests, Sandbox, Review, Agent) with a session/history sidebar and semantic memory search. **All seven milestones are complete.**

| # | Milestone | Status |
|---|-----------|--------|
| 1 | Scaffold + Code Generation | ✅ Done |
| 2 | Contextual Memory (SQLite + ChromaDB) | ✅ Done |
| 3 | Sandbox + Debugging + Test Generation | ✅ Done |
| 4 | Agent orchestration (LangGraph) | ✅ Done |
| 5 | Repository Review + Security Scan | ✅ Done |
| 6 | Implementation Logic Explanation | ✅ Done |
| 7 | React frontend | ✅ Done |

## Getting Started

### Prerequisites

- Python 3.10+
- A free [Groq API key](https://console.groq.com/) (or Ollama locally for offline use)
- A GitHub token (for the repository-review milestone)

### Environment

Create a `.env` in the project root with:

```ini
Groq_API=gsk_your_key_here
Github_Token=ghp_your_token_here
Gemini_API=your_gemini_key_here     # optional — fallback when Groq is rate-limited
Gemini_Model=gemini-2.5-flash       # optional — override the fallback model
```

**LLM fallback:** Groq's free tier has a daily token cap. When Groq returns a
rate-limit / quota error, the backend automatically falls back to Google's Gemini
(if `Gemini_API` is set) and includes a notice — *"You have used your Groq token
limit — responses are now using the Gemini fallback model."* — in the response,
which the UI shows as a banner. With no Gemini key configured, endpoints return
HTTP 429 with *"You have used your token limit."* instead. Get a free Gemini key at
[Google AI Studio](https://aistudio.google.com/apikey); the default fallback model
is `gemini-2.5-flash`.

### Run the backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate           # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload    # serves on http://127.0.0.1:8000
```

### Run the frontend (Milestone 7)

With the backend running, in a second terminal:

```bash
cd frontend
npm install
npm run dev                       # serves on http://localhost:5173
```

The Vite dev server proxies `/api/*` to the backend at `http://127.0.0.1:8000`
(see `frontend/vite.config.js`), so no CORS setup is needed. Open
`http://localhost:5173` and use the tabbed UI — Generate, Explain, Debug, Tests,
Sandbox, Review, and Agent — with a session/history sidebar and memory search.

### API endpoints (Milestones 1–6)

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Liveness check → `{"status":"ok"}` |
| `POST` | `/generate` | Body `{prompt, language?, include_tests?, session_id?, use_memory?}` → `{code, language, explanation, session_id, interaction_id}`. Persists the generation to SQLite + ChromaDB; set `use_memory:true` to recall similar past work as RAG context. |
| `GET` | `/sessions/{session_id}/history` | Interaction history for a session (newest first). |
| `POST` | `/memory/search` | Body `{query, k?}` → semantically similar past interactions, each with its stored code. |
| `POST` | `/execute` | Body `{code, language?, stdin?, timeout?}` → `{exit_code, stdout, stderr, timed_out, duration_ms}`. Runs code in a subprocess sandbox (Python only) with a hard timeout. |
| `POST` | `/debug` | Body `{code, language?, error?, session_id?}` → runs the code, and if it fails, returns `{diagnosis, root_cause, fixed_code, explanation, verified, ...}` after re-running the fix in the sandbox. |
| `POST` | `/generate-tests` | Body `{code, language?, session_id?}` → generates a self-contained `unittest` file, runs it in the sandbox, and returns `{test_code, framework, execution, passed, ...}`. |
| `POST` | `/agent` | Body `{task, session_id?, max_steps?}` → runs the LangGraph agent, which autonomously chains the tools above; returns `{answer, steps, session_id, interaction_id}` where `steps` is the ordered trace of tool calls. |
| `POST` | `/review/security` | Body `{code, language?}` → scans a snippet with the deterministic rule engine + LLM reviewer; returns `{security_findings, quality_issues, best_practice_violations, security_concerns, summary}`. |
| `POST` | `/review/repo` | Body `{repo, ref?, path_prefix?, max_files?}` → fetches a GitHub repo's code files (REST API) and reviews each; returns a structured report with per-file findings and repo-level aggregates. Requires `Github_Token` in `.env`. |
| `POST` | `/explain` | Body `{code, language?, detail_level?}` → step-by-step walkthrough: `{overview, steps, key_points, inputs_outputs, complexity}`. `detail_level` is `brief` \| `standard` \| `detailed`. |

Example:

```bash
curl -X POST http://127.0.0.1:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt":"a Python function that returns the nth Fibonacci number","include_tests":true}'
```

Interactive API docs are available at `http://127.0.0.1:8000/docs`.

## Project Info

- **Assignee:** Kavya Bharadwa
- **Assigned by:** Rohith
- **Assigned on:** 15 July 2026

## License

Open-source. Built entirely on free tooling — no paid services or deployment required.
