import { useState } from "react";
import { api } from "../api.js";
import { useApiCall, Spinner, ErrorBox, Notice, List, StoredIn } from "./ui.jsx";

function Findings({ findings }) {
  if (!findings || findings.length === 0) return <p className="muted">No deterministic security findings.</p>;
  return (
    <ul>
      {findings.map((f, i) => (
        <li key={i}>
          <span className={`sev-${f.severity}`}>[{f.severity}]</span> <b>{f.rule}</b> (line {f.line}) — {f.message}
          <div><code className="muted">{f.snippet}</code></div>
        </li>
      ))}
    </ul>
  );
}

function SnippetScan() {
  const [code, setCode] = useState("");
  const { loading, error, data, run } = useApiCall();
  const submit = () => run(() => api.reviewSecurity({ code, language: "python" }));

  return (
    <div className="panel">
      <h2>Security scan (snippet)</h2>
      <p className="hint">Runs the deterministic rule engine plus an LLM reviewer over a code snippet.</p>
      <label>Code</label>
      <textarea value={code} onChange={(e) => setCode(e.target.value)} placeholder="Paste code to scan…" />
      <button className="go" onClick={submit} disabled={loading || !code.trim()}>Scan</button>
      <Spinner show={loading} label="Scanning…" />
      <ErrorBox error={error} />
      {data && (
        <div className="result">
          <Notice notice={data.notice} />
          <h3>Security findings (rule engine)</h3>
          <Findings findings={data.security_findings} />
          <List title="Security concerns (LLM)" items={data.security_concerns} />
          <List title="Quality issues" items={data.quality_issues} />
          <List title="Best-practice violations" items={data.best_practice_violations} />
          {data.summary && (<><h3>Summary</h3><p>{data.summary}</p></>)}
        </div>
      )}
    </div>
  );
}

function RepoReview({ sessionId, onStored }) {
  const [repo, setRepo] = useState("");
  const [maxFiles, setMaxFiles] = useState(5);
  const { loading, error, data, run } = useApiCall();

  const submit = async () => {
    const res = await run(() =>
      api.reviewRepo({ repo: repo.trim(), max_files: Number(maxFiles), session_id: sessionId })
    );
    if (res) onStored(res.session_id);
  };

  return (
    <div className="panel">
      <h2>Repository review</h2>
      <p className="hint">Fetches a GitHub repo's files and reviews them for quality, best-practice, and security issues.</p>
      <div className="row">
        <div>
          <label>Repository (owner/name)</label>
          <input type="text" value={repo} onChange={(e) => setRepo(e.target.value)} placeholder="psf/requests" />
        </div>
        <div>
          <label>Max files</label>
          <input type="text" value={maxFiles} onChange={(e) => setMaxFiles(e.target.value)} />
        </div>
      </div>
      <button className="go" onClick={submit} disabled={loading || !repo.includes("/")}>Review repo</button>
      <Spinner show={loading} label="Fetching &amp; reviewing…" />
      <ErrorBox error={error} />
      {data && (
        <div className="result">
          <Notice notice={data.notice} />
          <p className="muted">{data.summary}</p>
          {data.files.map((f, i) => (
            <div className="file-report" key={i}>
              <div className="path">{f.path} <span className="muted">({f.language})</span></div>
              <p>{f.summary}</p>
              <Findings findings={f.security_findings} />
              <List title="Quality issues" items={f.quality_issues} />
              <List title="Best-practice violations" items={f.best_practice_violations} />
              <List title="Security concerns" items={f.security_concerns} />
            </div>
          ))}
          <StoredIn sessionId={data.session_id} />
        </div>
      )}
    </div>
  );
}

export default function Review({ sessionId, onStored }) {
  const [mode, setMode] = useState("snippet");
  return (
    <div>
      <div className="tabs">
        <button className={`tab ${mode === "snippet" ? "active" : ""}`} onClick={() => setMode("snippet")}>Snippet</button>
        <button className={`tab ${mode === "repo" ? "active" : ""}`} onClick={() => setMode("repo")}>Repository</button>
      </div>
      {mode === "snippet" ? <SnippetScan /> : <RepoReview sessionId={sessionId} onStored={onStored} />}
    </div>
  );
}
