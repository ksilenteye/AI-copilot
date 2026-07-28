# Testing Guide — AI Software Development Copilot

This document explains **how to start the project** and gives **step-by-step test
cases** you can run yourself to confirm every feature works. Test cases come in two
flavours: **UI** (through the React app) and **API** (through `curl`) — pick whichever
you prefer; they exercise the same backend.

---

## 1. Prerequisites

| Tool | Version | Notes |
| --- | --- | --- |
| Python | 3.10+ | Backend (FastAPI). |
| Node.js | 18+ | Frontend (React + Vite). |
| Groq API key | free | Primary LLM. Get one at <https://console.groq.com/>. |
| GitHub token | free | Only needed for the **Repository Review** test. |
| Gemini API key | free, optional | Fallback LLM when Groq is rate-limited. <https://aistudio.google.com/apikey>. |

### Environment file

Create a `.env` in the **project root** (`Copilot/.env`):

```ini
Groq_API=gsk_your_key_here
Github_Token=ghp_your_token_here
Gemini_API=your_gemini_key_here     # optional — enables the fallback
Gemini_Model=gemini-2.5-flash       # optional — default is gemini-2.5-flash
```

> Only `Groq_API` is strictly required to start. `Github_Token` is needed for the
> repo-review test; `Gemini_API` enables the token-limit fallback test.

---

## 2. How to start the project

### 2a. Backend (terminal 1)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload     # serves http://127.0.0.1:8000
```

Interactive API docs (Swagger UI): <http://127.0.0.1:8000/docs>.

### 2b. Frontend (terminal 2)

```bash
cd frontend
npm install
npm run dev                       # serves http://localhost:5173
```

Open **<http://localhost:5173>**. The sidebar should show a green dot and
**"backend online"**. The dev server proxies `/api/*` to the backend, so no CORS
setup is needed.

### Smoke check (30 seconds)

1. Backend up: open <http://127.0.0.1:8000/health> → `{"status":"ok"}`.
2. Frontend up: open <http://localhost:5173> → sidebar reads **backend online**.

If both pass, you're ready to run the test cases below.

---

## 3. UI test cases

Each test lists **steps** and the **expected result**. The **Session** box and
**History** list in the sidebar update as you go.

### TC-1 — Health / connectivity
- **Steps:** Load <http://localhost:5173>.
- **Expected:** Sidebar shows a green dot + "backend online". "No session yet" is shown until you run something.

### TC-2 — Generate code
- **Steps:** **Generate** tab → prompt: `a Python function that returns the nth Fibonacci number` → tick **Include tests** → click **Generate**.
- **Expected:** A code block appears (a `fib`/`fibonacci` function, with a test stub), plus an **Explanation**. The sidebar creates a session and adds a **GENERATE** history entry.

### TC-3 — Generate with memory (RAG)
- **Steps:** Stay in the same session. **Generate** tab → prompt: `now write a function that returns the first n Fibonacci numbers as a list` → keep **Use memory (RAG)** ticked → **Generate**.
- **Expected:** New code is produced and reuses conventions from TC-2; a 2nd **GENERATE** entry is added to the **same** session.

### TC-4 — Session history
- **Steps:** Look at the sidebar **History** list after TC-2/TC-3.
- **Expected:** History shows both generations (newest first), each tagged with its kind.

### TC-5 — Semantic memory search
- **Steps:** Sidebar → **Semantic memory search** box → type `fibonacci sequence` → Enter.
- **Expected:** One or more results appear, ranked by distance (lower = closer). Your Fibonacci work is recalled.

### TC-6 — Explain code
- **Steps:** **Explain** tab → paste:
  ```python
  def binary_search(arr, target):
      lo, hi = 0, len(arr) - 1
      while lo <= hi:
          mid = (lo + hi) // 2
          if arr[mid] == target:
              return mid
          elif arr[mid] < target:
              lo = mid + 1
          else:
              hi = mid - 1
      return -1
  ```
  Detail level **Standard** → **Explain**.
- **Expected:** An **Overview**, a numbered **Step by step** walkthrough, **Key points**, **Inputs/outputs**, and **Complexity** ≈ `O(log n)`.

### TC-7 — Run in sandbox (clean)
- **Steps:** **Sandbox** tab → code: `print(sum(range(10)))` → **Run**.
- **Expected:** **Exit 0**, stdout shows `45`.

### TC-8 — Run in sandbox (error captured)
- **Steps:** **Sandbox** tab → code: `print(undefined_name)` → **Run**.
- **Expected:** Non-zero exit; **stderr** contains a `NameError`.

### TC-9 — Sandbox timeout
- **Steps:** **Sandbox** tab → code: `while True:\n    pass` → **Run**.
- **Expected:** After ~10s it reports **Timed out** (not a hang/crash).

### TC-10 — Sandbox stdin
- **Steps:** **Sandbox** tab → code: `import sys; print("hi", sys.stdin.read().strip())` → **Standard input**: `there` → **Run**.
- **Expected:** stdout shows `hi there`.

### TC-11 — Debug & fix
- **Steps:** **Debug** tab → paste broken code:
  ```python
  def add(a, b):
      return a + c   # bug: 'c' is undefined

  print(add(2, 3))
  ```
  → **Debug**.
- **Expected:** A **Fix verified** badge, a **Diagnosis** + **Root cause**, **Fixed code**, and an **After** run printing `5`.

### TC-12 — Debug clean code
- **Steps:** **Debug** tab → paste working code: `print("all good")` → **Debug**.
- **Expected:** **No error** badge — "The code ran cleanly — nothing to fix."

### TC-13 — Generate & run tests
- **Steps:** **Tests** tab → paste:
  ```python
  def factorial(n):
      if n < 0:
          raise ValueError("negative")
      r = 1
      for i in range(2, n + 1):
          r *= i
      return r
  ```
  → **Generate & run tests**.
- **Expected:** A **Tests passed** badge, a self-contained `unittest` file, exit 0.

### TC-14 — Security scan (snippet)
- **Steps:** **Review** tab → **Snippet** → paste:
  ```python
  import os
  API_KEY = "sk_live_deadbeef123456"
  def run(cmd):
      os.system(cmd)
      return eval(cmd)
  ```
  → **Scan**.
- **Expected:** Deterministic **Security findings** flag `hardcoded-secret`, `os-system`, and `dangerous-eval` (with line numbers/severity), plus LLM **Security concerns** and a **Summary**.

### TC-15 — Repository review (needs `Github_Token`)
- **Steps:** **Review** tab → **Repository** → repo: `benjaminp/six` → Max files: `2` → **Review repo**.
- **Expected:** A summary like "Reviewed 2 of N files…", then per-file reports (path, language, findings, quality/best-practice notes).

### TC-16 — Repository review error handling
- **Steps:** **Review** → **Repository** → repo: `this-org/does-not-exist-xyz-999` → **Review repo**.
- **Expected:** A clear error: *"Repository '…' not found (or no access)."* (no crash).

### TC-17 — Autonomous agent
- **Steps:** **Agent** tab → task: `Write and test a function that checks if a string is a palindrome, ignoring case and punctuation.` → **Run agent**.
- **Expected:** A **Tool trace** (e.g. `generate_code → run_code → generate_tests → …`), then the produced **Code**, **Tests**, and a summary **Answer**. An **AGENT** entry is added to history **with code stored**.

### TC-18 — Token-limit fallback / message *(optional, needs the limit to actually hit)*
- **What it checks:** When Groq's free-tier token limit is exhausted:
  - **With** `Gemini_API` set → the request still succeeds and a yellow banner appears: *"You have used your Groq token limit — responses are now using the Gemini fallback model."*
  - **Without** `Gemini_API` → an error is shown: *"You have used your token limit."*
- **How to trigger naturally:** run many `Agent` tasks in a row (they're token-heavy) until Groq returns its daily limit, then run one more.

---

## 4. API test cases (curl)

Base URL: `http://127.0.0.1:8000`. These mirror the UI tests for anyone who prefers
the API. On Windows use Git Bash, or replace `curl` with PowerShell's
`Invoke-RestMethod`.

### Health
```bash
curl http://127.0.0.1:8000/health
# -> {"status":"ok"}
```

### Generate
```bash
curl -X POST http://127.0.0.1:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt":"a Python function that returns the nth Fibonacci number","include_tests":true}'
# -> {code, language, explanation, session_id, interaction_id, notice}
```

### Session history
```bash
curl http://127.0.0.1:8000/sessions/<SESSION_ID>/history
```

### Memory search
```bash
curl -X POST http://127.0.0.1:8000/memory/search \
  -H "Content-Type: application/json" \
  -d '{"query":"fibonacci sequence","k":5}'
```

### Execute (sandbox)
```bash
curl -X POST http://127.0.0.1:8000/execute \
  -H "Content-Type: application/json" \
  -d '{"code":"print(sum(range(10)))"}'
# -> {"exit_code":0,"stdout":"45\n","stderr":"","timed_out":false,"duration_ms":..}
```

### Debug
```bash
curl -X POST http://127.0.0.1:8000/debug \
  -H "Content-Type: application/json" \
  -d '{"code":"def add(a,b):\n    return a + c\nprint(add(2,3))","language":"python"}'
# -> {had_error:true, diagnosis, root_cause, fixed_code, verified:true, ran_after:{stdout:"5\n"}}
```

### Generate tests
```bash
curl -X POST http://127.0.0.1:8000/generate-tests \
  -H "Content-Type: application/json" \
  -d '{"code":"def sq(x):\n    return x*x","language":"python"}'
# -> {test_code, framework:"unittest", execution, passed:true}
```

### Autonomous agent
```bash
curl -X POST http://127.0.0.1:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"task":"Write and test a function that reverses a string."}'
# -> {answer, code, test_code, steps:[...], notice}
```

### Review — security snippet
```bash
curl -X POST http://127.0.0.1:8000/review/security \
  -H "Content-Type: application/json" \
  -d '{"code":"import os\nAPI_KEY=\"sk_live_x123456\"\nos.system(cmd)"}'
# -> {security_findings:[...], quality_issues, best_practice_violations, security_concerns, summary}
```

### Review — repository (needs Github_Token)
```bash
curl -X POST http://127.0.0.1:8000/review/repo \
  -H "Content-Type: application/json" \
  -d '{"repo":"benjaminp/six","max_files":2}'
# -> {repo, files_reviewed, total_candidates, total_security_findings, files:[...], summary}
```

### Explain
```bash
curl -X POST http://127.0.0.1:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"code":"def sq(x):\n    return x*x","detail_level":"standard"}'
# -> {overview, steps:[...], key_points, inputs_outputs, complexity}
```

---

## 5. Endpoint quick reference

| Method | Path | Purpose |
| --- | --- | --- |
| `GET`  | `/health` | Liveness check. |
| `POST` | `/generate` | Generate code (RAG-optional), persist to memory. |
| `GET`  | `/sessions/{id}/history` | Interaction history for a session. |
| `POST` | `/memory/search` | Semantic search over past work. |
| `POST` | `/execute` | Run code in the subprocess sandbox. |
| `POST` | `/debug` | Run, diagnose, fix, and re-verify failing code. |
| `POST` | `/generate-tests` | Generate `unittest`s and run them. |
| `POST` | `/agent` | Autonomous LangGraph agent (chains all tools). |
| `POST` | `/review/security` | Scan a snippet (rule engine + LLM). |
| `POST` | `/review/repo` | Review a GitHub repo's files. |
| `POST` | `/explain` | Step-by-step explanation of code. |

---

## 6. Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| Sidebar shows **backend offline** | Backend not running, or not on port 8000. Start `uvicorn` in `backend/`. |
| `Groq_API is missing` (HTTP 500) | Add `Groq_API` to the root `.env` and restart the backend. |
| **"You have used your token limit"** (HTTP 429) | Groq daily/'minute quota hit and no `Gemini_API` set. Add a Gemini key for auto-fallback, or wait for the quota to reset. |
| Yellow banner about Gemini fallback | Working as designed — Groq was rate-limited, Gemini took over. |
| Repo review returns 400 | Repo name wrong/private, or `Github_Token` missing/invalid. |
| Frontend can't reach API | Ensure backend is on `127.0.0.1:8000`; the Vite proxy expects that address. |
| Agent seems slow | Agent runs make several LLM calls; give it 10–30s. It's token-heavy on the free tier. |
