import { useState } from "react";
import { api } from "../api.js";
import { useApiCall, Spinner, ErrorBox, Notice, CodeBlock, StoredIn } from "./ui.jsx";

function ExecView({ title, exec }) {
  if (!exec) return null;
  return (
    <div>
      <h3>{title} — {exec.timed_out ? "timed out" : `exit ${exec.exit_code}`} ({exec.duration_ms}ms)</h3>
      {exec.stdout && <CodeBlock>{exec.stdout}</CodeBlock>}
      {exec.stderr && <CodeBlock>{exec.stderr}</CodeBlock>}
    </div>
  );
}

export default function Debug({ sessionId, onStored }) {
  const [code, setCode] = useState("");
  const { loading, error, data, run } = useApiCall();

  const submit = async () => {
    const res = await run(() => api.debug({ code, language: "python", session_id: sessionId }));
    if (res && res.session_id) onStored(res.session_id);
  };

  return (
    <div className="panel">
      <h2>Debug &amp; fix</h2>
      <p className="hint">Runs the code in the sandbox; if it fails, diagnoses the root cause, proposes a fix, and re-runs it to verify.</p>

      <label>Code</label>
      <textarea value={code} onChange={(e) => setCode(e.target.value)} placeholder="Paste code that errors…" />

      <button className="go" onClick={submit} disabled={loading || !code.trim()}>Debug</button>
      <Spinner show={loading} label="Running &amp; diagnosing…" />
      <ErrorBox error={error} />

      {data && (
        <div className="result">
          <Notice notice={data.notice} />
          {!data.had_error ? (
            <p><span className="badge ok">No error</span> The code ran cleanly — nothing to fix.</p>
          ) : (
            <>
              <p><span className={`badge ${data.verified ? "ok" : "bad"}`}>{data.verified ? "Fix verified" : "Fix not verified"}</span></p>
              <ExecView title="Before" exec={data.ran_before} />
              <h3>Diagnosis</h3>
              <p>{data.diagnosis}</p>
              <h3>Root cause</h3>
              <p>{data.root_cause}</p>
              <h3>Fixed code</h3>
              <CodeBlock>{data.fixed_code}</CodeBlock>
              <ExecView title="After" exec={data.ran_after} />
            </>
          )}
          <StoredIn sessionId={data.session_id} />
        </div>
      )}
    </div>
  );
}
