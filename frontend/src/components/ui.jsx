import { useState } from "react";

// Shared hook: manages loading / error / result for a single API action.
export function useApiCall() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [data, setData] = useState(null);

  const run = async (fn) => {
    setLoading(true);
    setError(null);
    try {
      const result = await fn();
      setData(result);
      return result;
    } catch (e) {
      setError(e.message || String(e));
      return null;
    } finally {
      setLoading(false);
    }
  };

  return { loading, error, data, run, setData };
}

export function Spinner({ show, label = "Working…" }) {
  return show ? <div className="spinner">{label}</div> : null;
}

export function ErrorBox({ error }) {
  return error ? <div className="error">{error}</div> : null;
}

// Shown when the Groq token limit was hit and a fallback model was used.
export function Notice({ notice }) {
  return notice ? <div className="notice">⚠ {notice}</div> : null;
}

export function CodeBlock({ children }) {
  return <pre className="code">{children}</pre>;
}

export function List({ title, items }) {
  if (!items || items.length === 0) return null;
  return (
    <div>
      <h3>{title}</h3>
      <ul>
        {items.map((it, i) => (
          <li key={i}>{it}</li>
        ))}
      </ul>
    </div>
  );
}

// Standard footer showing which session a result was stored under.
export function StoredIn({ sessionId }) {
  if (!sessionId) return null;
  return <p className="muted">Stored in session {sessionId.slice(0, 8)}…</p>;
}
