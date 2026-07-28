import { useState } from "react";
import { api } from "../api.js";
import { useApiCall, Spinner, ErrorBox, Notice, CodeBlock, StoredIn } from "./ui.jsx";

export default function Tests({ sessionId, onStored }) {
  const [code, setCode] = useState("");
  const { loading, error, data, run } = useApiCall();

  const submit = async () => {
    const res = await run(() => api.generateTests({ code, language: "python", session_id: sessionId }));
    if (res) onStored(res.session_id);
  };

  return (
    <div className="panel">
      <h2>Generate tests</h2>
      <p className="hint">Writes a self-contained <code>unittest</code> file for your code and runs it in the sandbox to confirm it passes.</p>

      <label>Code under test</label>
      <textarea value={code} onChange={(e) => setCode(e.target.value)} placeholder="Paste the function(s) to test…" />

      <button className="go" onClick={submit} disabled={loading || !code.trim()}>Generate &amp; run tests</button>
      <Spinner show={loading} label="Writing &amp; running tests…" />
      <ErrorBox error={error} />

      {data && (
        <div className="result">
          <Notice notice={data.notice} />
          <p><span className={`badge ${data.passed ? "ok" : "bad"}`}>{data.passed ? "Tests passed" : "Tests failed"}</span> <span className="muted">({data.framework}, exit {data.execution.exit_code}, {data.execution.duration_ms}ms)</span></p>
          <h3>Test file</h3>
          <CodeBlock>{data.test_code}</CodeBlock>
          {data.execution.stderr && (<><h3>Test output</h3><CodeBlock>{data.execution.stderr}</CodeBlock></>)}
          <StoredIn sessionId={data.session_id} />
        </div>
      )}
    </div>
  );
}
