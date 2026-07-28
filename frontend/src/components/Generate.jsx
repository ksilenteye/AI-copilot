import { useState } from "react";
import { api } from "../api.js";
import { useApiCall, Spinner, ErrorBox, Notice, CodeBlock, StoredIn } from "./ui.jsx";

export default function Generate({ sessionId, onStored }) {
  const [prompt, setPrompt] = useState("");
  const [language, setLanguage] = useState("");
  const [includeTests, setIncludeTests] = useState(false);
  const [useMemory, setUseMemory] = useState(true);
  const { loading, error, data, run } = useApiCall();

  const submit = async () => {
    const res = await run(() =>
      api.generate({
        prompt,
        language: language || null,
        include_tests: includeTests,
        use_memory: useMemory,
        session_id: sessionId,
      })
    );
    if (res) onStored(res.session_id);
  };

  return (
    <div className="panel">
      <h2>Generate code</h2>
      <p className="hint">Describe what you want; the copilot writes commented code (optionally with test stubs) and can draw on prior work in this session.</p>

      <label>Requirement</label>
      <textarea value={prompt} onChange={(e) => setPrompt(e.target.value)}
        placeholder="e.g. a Python function that merges two sorted lists" />

      <div className="row">
        <div>
          <label>Language (optional)</label>
          <input type="text" value={language} onChange={(e) => setLanguage(e.target.value)} placeholder="python" />
        </div>
      </div>

      <div className="checks">
        <label><input type="checkbox" checked={includeTests} onChange={(e) => setIncludeTests(e.target.checked)} /> Include tests</label>
        <label><input type="checkbox" checked={useMemory} onChange={(e) => setUseMemory(e.target.checked)} /> Use memory (RAG)</label>
      </div>

      <button className="go" onClick={submit} disabled={loading || !prompt.trim()}>Generate</button>
      <Spinner show={loading} label="Generating…" />
      <ErrorBox error={error} />

      {data && (
        <div className="result">
          <Notice notice={data.notice} />
          <h3>Code ({data.language})</h3>
          <CodeBlock>{data.code}</CodeBlock>
          <h3>Explanation</h3>
          <p>{data.explanation}</p>
          <StoredIn sessionId={data.session_id} />
        </div>
      )}
    </div>
  );
}
