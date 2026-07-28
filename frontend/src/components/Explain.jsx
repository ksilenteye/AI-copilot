import { useState } from "react";
import { api } from "../api.js";
import { useApiCall, Spinner, ErrorBox, Notice, List, StoredIn } from "./ui.jsx";

export default function Explain({ sessionId, onStored }) {
  const [code, setCode] = useState("");
  const [detail, setDetail] = useState("standard");
  const { loading, error, data, run } = useApiCall();

  const submit = async () => {
    const res = await run(() =>
      api.explain({ code, language: "python", detail_level: detail, session_id: sessionId })
    );
    if (res) onStored(res.session_id);
  };

  return (
    <div className="panel">
      <h2>Explain code</h2>
      <p className="hint">Paste a function or block and get a step-by-step, plain-language walkthrough.</p>

      <label>Code</label>
      <textarea value={code} onChange={(e) => setCode(e.target.value)} placeholder="Paste code to explain…" />

      <div className="row">
        <div>
          <label>Detail level</label>
          <select value={detail} onChange={(e) => setDetail(e.target.value)}>
            <option value="brief">Brief</option>
            <option value="standard">Standard</option>
            <option value="detailed">Detailed</option>
          </select>
        </div>
      </div>

      <button className="go" onClick={submit} disabled={loading || !code.trim()}>Explain</button>
      <Spinner show={loading} label="Analyzing…" />
      <ErrorBox error={error} />

      {data && (
        <div className="result">
          <Notice notice={data.notice} />
          <h3>Overview</h3>
          <p>{data.overview}</p>
          {data.steps?.length > 0 && (
            <div>
              <h3>Step by step</h3>
              <ol>{data.steps.map((s, i) => <li key={i}>{s}</li>)}</ol>
            </div>
          )}
          <List title="Key points" items={data.key_points} />
          {data.inputs_outputs && (<><h3>Inputs / outputs</h3><p>{data.inputs_outputs}</p></>)}
          {data.complexity && (<><h3>Complexity</h3><p>{data.complexity}</p></>)}
          <StoredIn sessionId={data.session_id} />
        </div>
      )}
    </div>
  );
}
