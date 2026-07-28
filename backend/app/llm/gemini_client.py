"""Gemini LLM factory (fallback provider).

Wraps Google's Gemini behind LangChain's ``ChatGoogleGenerativeAI`` so it can stand
in for Groq when the Groq free-tier quota is exhausted. Returns ``None`` when no
``Gemini_API`` key is configured, so callers can degrade gracefully.
"""

from functools import lru_cache

from app.config import settings


def gemini_available() -> bool:
    """True if a Gemini API key is configured."""
    return bool(settings.gemini_api_key)


@lru_cache(maxsize=1)
def get_gemini_llm(temperature: float = 0.2):
    """Return a cached ChatGoogleGenerativeAI client, or None if unconfigured."""
    if not settings.gemini_api_key:
        return None

    # Imported lazily so the app still runs when langchain-google-genai isn't installed.
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.gemini_api_key,
        temperature=temperature,
    )
