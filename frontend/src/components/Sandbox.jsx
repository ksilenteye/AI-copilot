import { useState } from "react";
import { api } from "../api.js";
import { useApiCall, Spinner, ErrorBox, CodeBlock } from "./ui.jsx";

export default function Sandbox() {
  const [code, setCode] = useState("print('hello from the sandbox')");
  const [stdin, setStdin] = useState("");
  const { loading, error, data, run } = useApiCall();

  const submit = () =>
    run(() => api.execute({ code, language: "python", stdin: stdin || null, timeout: 10 }));

  return (
    <div className="panel">
      <h2>Run in sandbox</h2>
      <p className="hint">Executes Python in an isolated subprocess with a hard timeout. Captures stdout, stderr and the exit code.</p>

      <label>Code</label>
      <textarea value={code} onChange={(e) => setCode(e.target.value)} />

      <label>Standard input (optional)</label>
      <input type="text" value={stdin} onChange={(e) => setStdin(e.target.value)} placeholder="fed to the program's stdin" />

      <button className="go" onClick={submit} disabled={loading || !code.trim()}>Run</button>
      <Spinner show={loading} label="Executing…" />
      <ErrorBox error={error} />

      {data && (
        <div className="result">
          <h3>{data.timed_out ? "Timed out" : `Exit ${data.exit_code}`} ({data.duration_ms}ms)</h3>
          {data.stdout && (<><h3>stdout</h3><CodeBlock>{data.stdout}</CodeBlock></>)}
          {data.stderr && (<><h3>stderr</h3><CodeBlock>{data.stderr}</CodeBlock></>)}
          {!data.stdout && !data.stderr && <p className="muted">No output.</p>}
        </div>
      )}
    </div>
  );
}
