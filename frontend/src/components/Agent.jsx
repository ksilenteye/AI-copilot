import { useState } from "react";
import { api } from "../api.js";
import { useApiCall, Spinner, ErrorBox, Notice, CodeBlock, StoredIn } from "./ui.jsx";

export default function Agent({ sessionId, onStored }) {
  const [task, setTask] = useState("");
  const { loading, error, data, run } = useApiCall();

  const submit = async () => {
    const res = await run(() => api.runAgent({ task, session_id: sessionId }));
    if (res) onStored(res.session_id);
  };

  return (
    <div className="panel">
      <h2>Autonomous agent</h2>
      <p className="hint">The LangGraph agent chains generation, execution, debugging, testing, explanation and recall to complete a task on its own.</p>

      <label>Task</label>
      <textarea value={task} onChange={(e) => setTask(e.target.value)}
        placeholder="e.g. Write and test a function that validates an email address." />

      <button className="go" onClick={submit} disabled={loading || !task.trim()}>Run agent</button>
      <Spinner show={loading} label="Agent working (this can take a bit)…" />
      <ErrorBox error={error} />

      {data && (
        <div className="result">
          <Notice notice={data.notice} />
          <h3>Tool trace ({data.steps.length} steps)</h3>
          <div className="steps-trace">
            {data.steps.map((s, i) => (
              <span className="step" key={i}>{i + 1}. {s.tool}</span>
            ))}
          </div>
          {data.code && (<><h3>Code</h3><CodeBlock>{data.code}</CodeBlock></>)}
          {data.test_code && (<><h3>Tests</h3><CodeBlock>{data.test_code}</CodeBlock></>)}
          <h3>Answer</h3>
          <p style={{ whiteSpace: "pre-wrap" }}>{data.answer}</p>
          <StoredIn sessionId={data.session_id} />
        </div>
      )}
    </div>
  );
}
