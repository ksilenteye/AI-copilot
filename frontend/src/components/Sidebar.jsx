import { useState } from "react";
import { api } from "../api.js";

export default function Sidebar({ health, sessionId, history, onNewSession }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [searching, setSearching] = useState(false);

  const search = async () => {
    if (!query.trim()) return;
    setSearching(true);
    try {
      setResults(await api.memorySearch(query, 5));
    } catch {
      setResults([]);
    } finally {
      setSearching(false);
    }
  };

  return (
    <aside className="sidebar">
      <div className="brand">
        AI Software Development <span>Copilot</span>
        <div className="muted" style={{ marginTop: 4 }}>
          <span className={`status-dot ${health ? "status-ok" : "status-bad"}`} />
          {health === null ? "checking…" : health ? "backend online" : "backend offline"}
        </div>
      </div>

      <div>
        <div className="session-box">
          {sessionId ? <>Session<br />{sessionId}</> : "No session yet — run something to start one."}
        </div>
        <button className="tab" style={{ marginTop: 8, width: "100%" }} onClick={onNewSession}>
          + New session
        </button>
      </div>

      <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", gap: 8 }}>
        <div className="muted">History ({history.length})</div>
        <div className="history-list">
          {history.length === 0 && <div className="muted">Nothing yet.</div>}
          {history.map((h) => (
            <div className="history-item" key={h.id}>
              <span className="kind">{h.kind}</span>
              <div className="prompt">{h.prompt}</div>
            </div>
          ))}
        </div>
      </div>

      <div>
        <div className="muted" style={{ marginBottom: 6 }}>Semantic memory search</div>
        <input type="text" value={query} onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && search()} placeholder="search past work…" />
        {searching && <div className="muted" style={{ marginTop: 6 }}>searching…</div>}
        {results && results.map((r) => (
          <div className="history-item" key={r.id} style={{ marginTop: 6 }}>
            <span className="kind">{(r.distance ?? 0).toFixed(2)}</span>
            <div className="prompt">{r.prompt}</div>
          </div>
        ))}
        {results && results.length === 0 && !searching && <div className="muted" style={{ marginTop: 6 }}>No matches.</div>}
      </div>
    </aside>
  );
}
