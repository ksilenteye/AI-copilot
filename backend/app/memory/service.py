"""Memory service — coordinates structured (SQLite) and semantic (ChromaDB) stores.

This is the single entry point the rest of the app uses for persistence and
recall, so callers never touch the two backends directly.
"""

from app.memory import store, vectors
from app.schemas.codegen import CodeArtifact


def init() -> None:
    """Initialize the underlying stores. Call once on startup."""
    store.init_db()


def record_interaction(
    kind: str,
    prompt: str,
    language: str | None = None,
    code: str | None = None,
    explanation: str | None = None,
    session_id: str | None = None,
    embed_document: str | None = None,
) -> tuple[str, str]:
    """Persist any interaction to both stores (SQLite + ChromaDB).

    ``embed_document`` overrides what is embedded for semantic recall; by default
    the prompt plus explanation is used. Returns (session_id, interaction_id).
    """
    sid = store.ensure_session(session_id)
    interaction_id = store.add_interaction(
        session_id=sid,
        kind=kind,
        prompt=prompt,
        language=language,
        code=code,
        explanation=explanation,
    )

    document = embed_document or f"{prompt}\n\n{explanation or ''}".strip()
    vectors.add_interaction(
        interaction_id=interaction_id,
        document=document,
        metadata={"session_id": sid, "kind": kind, "language": language or ""},
    )
    return sid, interaction_id


def record_generation(
    prompt: str,
    response: CodeArtifact,
    session_id: str | None = None,
) -> tuple[str, str]:
    """Persist a code generation to both stores.

    Returns (session_id, interaction_id).
    """
    return record_interaction(
        kind="generate",
        prompt=prompt,
        language=response.language,
        code=response.code,
        explanation=response.explanation,
        session_id=session_id,
    )


def search_memory(query: str, k: int = 5) -> list[dict]:
    """Semantic search over past interactions, enriched with stored code.

    Each item: {id, prompt, language, code, explanation, distance, session_id}.
    """
    hits = vectors.search(query, k)
    if not hits:
        return []

    rows = store.get_interactions_by_ids([h["id"] for h in hits])

    results = []
    for hit in hits:
        row = rows.get(hit["id"])
        if not row:
            continue
        results.append(
            {
                "id": row["id"],
                "session_id": row["session_id"],
                "prompt": row["prompt"],
                "language": row["language"],
                "code": row["code"],
                "explanation": row["explanation"],
                "distance": hit["distance"],
            }
        )
    return results


def get_history(session_id: str, limit: int = 50) -> list[dict]:
    """Return a session's interaction history (newest first)."""
    return store.get_history(session_id, limit)


def build_context_snippets(query: str, k: int = 3) -> list[str]:
    """Format the top-k recalled interactions as prompt-ready context strings."""
    snippets = []
    for item in search_memory(query, k):
        lang = item["language"] or "text"
        code = (item["code"] or "").strip()
        snippets.append(
            f"[Past request] {item['prompt']}\n"
            f"[Solution ({lang})]\n{code}"
        )
    return snippets
