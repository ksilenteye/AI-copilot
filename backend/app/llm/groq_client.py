"""Groq LLM factory.

Wraps the Groq-hosted LLaMA model behind LangChain's `ChatGroq` so that later
milestones (LangGraph orchestration, tool-calling) can reuse the same client.
"""

from functools import lru_cache

from langchain_groq import ChatGroq

from app.config import require_groq_key, settings


@lru_cache(maxsize=1)
def get_llm(temperature: float = 0.2) -> ChatGroq:
    """Return a cached, configured ChatGroq client.

    Fails fast if the Groq API key is not configured.
    """
    return ChatGroq(
        model=settings.groq_model,
        api_key=require_groq_key(),
        temperature=temperature,
    )
