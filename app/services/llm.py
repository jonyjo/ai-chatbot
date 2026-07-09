"""
LLM provider abstraction layer.

Supports pluggable backends (Ollama, OpenAI) behind a common interface.
Adding a new provider = subclass BaseLLMProvider + register in the factory.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import AsyncGenerator

import httpx

from app.config import LLMProvider, Settings
from app.utils.logging import get_logger

logger = get_logger("services.llm")


# ── Abstract Base ────────────────────────────────────────────────────────────


class BaseLLMProvider(ABC):
    """Interface that every LLM backend must implement."""

    @abstractmethod
    async def stream_generate(self, prompt: str) -> AsyncGenerator[str, None]:
        """Yield tokens one-by-one from the LLM."""
        ...  # pragma: no cover

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider name."""
        ...  # pragma: no cover

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Active model identifier."""
        ...  # pragma: no cover


# ── Ollama ───────────────────────────────────────────────────────────────────

class OllamaProvider(BaseLLMProvider):
    """Streams completions from a local Ollama instance."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.LLM_BASE_URL.rstrip("/")
        self._model = settings.LLM_MODEL
        self._temperature = settings.LLM_TEMPERATURE

    async def stream_generate(self, prompt: str) -> AsyncGenerator[str, None]:
        url = f"{self._base_url}/api/chat"  # Changed from /api/generate to /api/chat
        payload = {
            "model": self._model,
            "messages": [{"role": "user", "content": prompt}],  # Chat format
            "stream": True,
            "options": {"temperature": self._temperature},
        }

        logger.info(f"Ollama request → {url} (model={self._model})")
        logger.debug(f"Prompt length: {len(prompt)} chars")

        async with httpx.AsyncClient(timeout=120.0) as client:
            try:
                async with client.stream("POST", url, json=payload) as response:
                    if response.status_code != 200:
                        error_text = await response.aread()
                        logger.error(f"Ollama error {response.status_code}: {error_text}")
                        raise Exception(f"Ollama returned {response.status_code}: {error_text}")
                    
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        try:
                            chunk = json.loads(line)
                            # Chat API returns 'message' with 'content'
                            token = chunk.get("message", {}).get("content", "")
                            if token:
                                yield token
                        except json.JSONDecodeError as e:
                            logger.warning(f"Skipping malformed Ollama chunk: {line}, error: {e}")
            except httpx.TimeoutException:
                logger.error("Ollama request timed out after 120 seconds")
                raise Exception("Ollama timeout - check if Ollama is running")
            except httpx.ConnectError as e:
                logger.error(f"Cannot connect to Ollama at {self._base_url}: {e}")
                raise Exception(f"Ollama not reachable at {self._base_url}")

    @property
    def provider_name(self) -> str:
        return "ollama"

    @property
    def model_name(self) -> str:
        return self._model


# ── OpenAI-Compatible ────────────────────────────────────────────────────────


class OpenAIProvider(BaseLLMProvider):
    """
    Streams completions from OpenAI (or any OpenAI-compatible API).

    Works with: OpenAI, Azure OpenAI, Together AI, Groq, vLLM, etc.
    """

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.LLM_BASE_URL.rstrip("/")
        self._model = settings.LLM_MODEL
        self._temperature = settings.LLM_TEMPERATURE
        self._max_tokens = settings.LLM_MAX_TOKENS
        self._api_key = settings.OPENAI_API_KEY

    async def stream_generate(self, prompt: str) -> AsyncGenerator[str, None]:
        url = f"{self._base_url}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self._model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
        }

        logger.debug("OpenAI request → %s (model=%s)", url, self._model)

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST", url, json=payload, headers=headers
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line or not line.startswith("data: "):
                        continue
                    data = line[len("data: "):]
                    if data.strip() == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk["choices"][0].get("delta", {})
                        token = delta.get("content", "")
                        if token:
                            yield token
                    except (json.JSONDecodeError, KeyError, IndexError):
                        logger.warning("Skipping malformed OpenAI chunk: %s", line)

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model


# ── Factory ──────────────────────────────────────────────────────────────────

_PROVIDERS = {
    LLMProvider.OLLAMA: OllamaProvider,
    LLMProvider.OPENAI: OpenAIProvider,
}


def create_llm_provider(settings: Settings) -> BaseLLMProvider:
    """
    Instantiate the correct LLM provider based on config.

    Raises:
        ValueError: If the configured provider is not recognized.
    """
    provider_cls = _PROVIDERS.get(settings.LLM_PROVIDER)
    if provider_cls is None:
        raise ValueError(
            f"Unknown LLM provider: {settings.LLM_PROVIDER}. "
            f"Supported: {list(_PROVIDERS.keys())}"
        )
    logger.info(
        "Initialized LLM provider: %s (model=%s)",
        settings.LLM_PROVIDER.value,
        settings.LLM_MODEL,
    )
    return provider_cls(settings)
