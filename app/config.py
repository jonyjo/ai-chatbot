"""
Centralized configuration using Pydantic Settings.

All values can be overridden via environment variables or a `.env` file
in the project root. See `.env.example` for the full list.
"""

from __future__ import annotations

from enum import Enum
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMProvider(str, Enum):
    """Supported LLM backends."""

    OLLAMA = "ollama"
    OPENAI = "openai"


class Settings(BaseSettings):
    """Application settings — loaded from env vars / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── General ──────────────────────────────────────────────────────────
    APP_NAME: str = "AI Chatbot"
    APP_VERSION: str = "1.0.0"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = False

    # ── LLM ──────────────────────────────────────────────────────────────
    LLM_PROVIDER: LLMProvider = LLMProvider.OLLAMA
    LLM_MODEL: str = "gpt-oss:20b"
    LLM_BASE_URL: str = "http://localhost:11434"
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 2048

    # OpenAI-specific (only used when LLM_PROVIDER=openai)
    OPENAI_API_KEY: str = ""

    # ── RAG / Embeddings ─────────────────────────────────────────────────
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CHROMA_DB_PATH: str = "./chroma_db"
    CHROMA_COLLECTION: str = "docs"
    RAG_TOP_K: int = 3

    # ── Chat History ─────────────────────────────────────────────────────
    MAX_HISTORY_LENGTH: int = 50
    HISTORY_PERSIST_PATH: str = "./chat_history.json"
    HISTORY_PERSIST_ENABLED: bool = True

    # ── System Prompt ────────────────────────────────────────────────────
    SYSTEM_PROMPT: str = (
        "You are a helpful, truthful, and knowledgeable AI assistant. "
        "Always read the 'RELEVANT INFORMATION FROM WEBSITE' section carefully. "
        "Use that information to answer the user's question in detail. "
        "Summarize key points from the context when appropriate. "
        "Do not say you don't know if the context contains relevant information."
    )

    # ── CORS ─────────────────────────────────────────────────────────────
    CORS_ORIGINS: List[str] = ["*"]

    # ── Server ───────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8002


def get_settings() -> Settings:
    """Return a cached settings instance."""
    return Settings()
