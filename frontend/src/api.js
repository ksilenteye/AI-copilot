// Thin client over the FastAPI backend. All calls go through the Vite proxy at
// /api/* (see vite.config.js), which forwards to http://127.0.0.1:8000.

const BASE = "/api";

async function request(path, { method = "GET", body } = {}) {
  const res = await fetch(BASE + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });

  const text = await res.text();
  const data = text ? JSON.parse(text) : null;

  if (!res.ok) {
    // FastAPI errors come back as { detail: "..." }.
    const detail = data && data.detail ? data.detail : `Request failed (${res.status})`;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

export const api = {
  health: () => request("/health"),

  generate: (payload) => request("/generate", { method: "POST", body: payload }),

  history: (sessionId, limit = 50) =>
    request(`/sessions/${encodeURIComponent(sessionId)}/history?limit=${limit}`),

  memorySearch: (query, k = 5) =>
    request("/memory/search", { method: "POST", body: { query, k } }),

  execute: (payload) => request("/execute", { method: "POST", body: payload }),

  debug: (payload) => request("/debug", { method: "POST", body: payload }),

  generateTests: (payload) => request("/generate-tests", { method: "POST", body: payload }),

  runAgent: (payload) => request("/agent", { method: "POST", body: payload }),

  reviewSecurity: (payload) => request("/review/security", { method: "POST", body: payload }),

  reviewRepo: (payload) => request("/review/repo", { method: "POST", body: payload }),

  explain: (payload) => request("/explain", { method: "POST", body: payload }),
};
