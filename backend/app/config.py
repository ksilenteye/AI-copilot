"""Application configuration.

Loads credentials from the project-root `.env` file. Note the non-standard,
capitalized variable names used in this project's `.env`: `Groq_API` and
`Github_Token`.
"""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> parents[1] is backend/, parents[2] is the project root (Copilot/)
BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

# Local data stores (SQLite + ChromaDB). Kept out of git via .gitignore.
DATA_DIR = BACKEND_DIR / "data"
SQLITE_PATH = DATA_DIR / "copilot.db"
CHROMA_DIR = DATA_DIR / "chroma"


class Settings(BaseSettings):
    """Runtime settings sourced from the root `.env`."""

    groq_api_key: str = Field(default="", alias="Groq_API")
    github_token: str = Field(default="", alias="Github_Token")
    gemini_api_key: str = Field(default="", alias="Gemini_API")

    # Groq-hosted model used for code generation.
    groq_model: str = "llama-3.3-70b-versatile"

    # Gemini model used as a fallback when Groq is rate-limited / out of quota.
    gemini_model: str = Field(default="gemini-2.5-flash", alias="Gemini_Model")

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )


settings = Settings()


def require_groq_key() -> str:
    """Return the Groq API key or fail fast with a clear message."""
    if not settings.groq_api_key:
        raise RuntimeError(
            f"Groq_API is missing. Add it to {ENV_FILE} (e.g. `Groq_API=gsk_...`)."
        )
    return settings.groq_api_key


def require_github_token() -> str:
    """Return the GitHub token or fail fast with a clear message."""
    if not settings.github_token:
        raise RuntimeError(
            f"Github_Token is missing. Add it to {ENV_FILE} (e.g. `Github_Token=ghp_...`)."
        )
    return settings.github_token
