import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";
import Sidebar from "./components/Sidebar.jsx";
import Generate from "./components/Generate.jsx";
import Explain from "./components/Explain.jsx";
import Debug from "./components/Debug.jsx";
import Tests from "./components/Tests.jsx";
import Sandbox from "./components/Sandbox.jsx";
import Review from "./components/Review.jsx";
import Agent from "./components/Agent.jsx";

const TABS = [
  ["generate", "Generate", Generate],
  ["explain", "Explain", Explain],
  ["debug", "Debug", Debug],
  ["tests", "Tests", Tests],
  ["sandbox", "Sandbox", Sandbox],
  ["review", "Review", Review],
  ["agent", "Agent", Agent],
];

export default function App() {
  const [tab, setTab] = useState("generate");
  const [sessionId, setSessionId] = useState(null);
  const [history, setHistory] = useState([]);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api.health().then((r) => setHealth(r.status === "ok")).catch(() => setHealth(false));
  }, []);

  const refreshHistory = useCallback(async (sid) => {
    if (!sid) return;
    try {
      setHistory(await api.history(sid));
    } catch {
      /* ignore transient history errors */
    }
  }, []);

  // Called by any feature after a stored result: adopt the session and refresh.
  const onStored = useCallback(
    (sid) => {
      if (!sid) return;
      setSessionId(sid);
      refreshHistory(sid);
    },
    [refreshHistory]
  );

  const newSession = () => {
    setSessionId(null);
    setHistory([]);
  };

  const ActiveComponent = TABS.find((t) => t[0] === tab)[2];

  return (
    <div className="app">
      <Sidebar health={health} sessionId={sessionId} history={history} onNewSession={newSession} />
      <main className="main">
        <div className="tabs">
          {TABS.map(([id, label]) => (
            <button key={id} className={`tab ${tab === id ? "active" : ""}`} onClick={() => setTab(id)}>
              {label}
            </button>
          ))}
        </div>
        <ActiveComponent sessionId={sessionId} onStored={onStored} />
      </main>
    </div>
  );
}
