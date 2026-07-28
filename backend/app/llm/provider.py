"""LLM provider with automatic Gemini fallback.

Primary model is Groq-hosted LLaMA. When Groq returns a rate-limit / quota error
(the free tier has a daily token cap), calls transparently fall back to Gemini —
if a ``Gemini_API`` key is configured. When they do fall back, a one-line notice is
recorded so the API/UI can tell the user their Groq token limit was reached. With no
fallback configured, a clear ``TokenLimitError`` is raised instead.
"""

import threading

from app.llm.gemini_client import gemini_available, get_gemini_llm
from app.llm.groq_client import get_llm as get_groq_llm

TOKEN_LIMIT_NOTICE = (
    "You have used your Groq token limit — responses are now using the Gemini fallback model."
)
TOKEN_LIMIT_ERROR = (
    "You have used your token limit. Add a Gemini_API key to the project .env to enable the "
    "Gemini fallback, or try again after the Groq quota resets."
)
BOTH_EXHAUSTED_ERROR = (
    "You have used your token limit on both Groq and the Gemini fallback. Please try again in a "
    "minute (per-minute limit) or later (daily limit)."
)

# Notice is thread-local: for the non-agent endpoints the whole LLM call runs in the
# request's threadpool thread, so a value set during the call is readable right after.
_notice = threading.local()


class TokenLimitError(RuntimeError):
    """Raised when Groq is out of quota and no fallback model is available."""


def reset_notice() -> None:
    _notice.value = None


def get_notice() -> str | None:
    return getattr(_notice, "value", None)


def set_notice(message: str) -> None:
    _notice.value = message


def is_rate_limit(exc: Exception) -> bool:
    """Heuristically detect a rate-limit / quota exhaustion error."""
    text = f"{type(exc).__name__}: {exc}".lower()
    return any(
        marker in text
        for marker in ("429", "rate_limit", "ratelimit", "tokens per day", "quota", "resource_exhausted")
    )


def with_fallback(run):
    """Execute ``run(llm)`` on Groq; on a rate-limit error retry it on Gemini.

    ``run`` is a callable taking a chat model and returning a result. On fallback a
    notice is recorded; with no Gemini key configured a TokenLimitError is raised.
    """
    reset_notice()  # fresh per call; prevents a stale notice leaking across requests
    try:
        return run(get_groq_llm())
    except TokenLimitError:
        raise
    except Exception as exc:  # noqa: BLE001
        if not is_rate_limit(exc):
            raise
        gemini = get_gemini_llm() if gemini_available() else None
        if gemini is None:
            raise TokenLimitError(TOKEN_LIMIT_ERROR) from exc
        set_notice(TOKEN_LIMIT_NOTICE)
        try:
            return run(gemini)
        except Exception as fallback_exc:  # noqa: BLE001
            if is_rate_limit(fallback_exc):
                raise TokenLimitError(BOTH_EXHAUSTED_ERROR) from fallback_exc
            raise


def structured_invoke(schema, messages):
    """Structured-output call with Groq→Gemini fallback."""
    return with_fallback(lambda llm: llm.with_structured_output(schema).invoke(messages))
