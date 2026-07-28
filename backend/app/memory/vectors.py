"""Semantic memory backed by ChromaDB.

Stores embeddings of past interactions so the copilot can recall relevant prior
work across sessions (RAG). Uses ChromaDB's built-in local embedding model
(onnx MiniLM) — fully offline, no API key required.
"""

from functools import lru_cache

import chromadb

from app.config import CHROMA_DIR

_COLLECTION_NAME = "interactions"


@lru_cache(maxsize=1)
def get_collection():
    """Return a persistent ChromaDB collection, creating it if needed."""
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(name=_COLLECTION_NAME)


def add_interaction(interaction_id: str, document: str, metadata: dict) -> None:
    """Embed and store a single interaction."""
    get_collection().add(
        ids=[interaction_id],
        documents=[document],
        metadatas=[metadata],
    )


def search(query: str, k: int = 5) -> list[dict]:
    """Return up to k semantically similar interactions.

    Each result: {id, document, metadata, distance}. Ordered most-similar first.
    """
    collection = get_collection()
    if collection.count() == 0:
        return []

    n = min(k, collection.count())
    res = collection.query(query_texts=[query], n_results=n)

    ids = res.get("ids", [[]])[0]
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    dists = res.get("distances", [[]])[0]

    results = []
    for i, _id in enumerate(ids):
        results.append(
            {
                "id": _id,
                "document": docs[i] if i < len(docs) else None,
                "metadata": metas[i] if i < len(metas) else {},
                "distance": dists[i] if i < len(dists) else None,
            }
        )
    return results
