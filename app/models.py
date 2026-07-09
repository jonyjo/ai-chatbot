"""
Pydantic request / response models for the API.

These models enforce validation and provide auto-generated
OpenAPI documentation.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


# ── Requests ────────────────────────────────────────────────────────────────


class ChatRequest(BaseModel):
    """Incoming chat message."""

    session_id: str = Field(
        default_factory=lambda: str(uuid4()),
        description="Unique session identifier. Auto-generated if omitted.",
    )
    message: str = Field(
        ...,
        min_length=1,
        max_length=10_000,
        description="The user's message.",
    )
    page_url: Optional[str] = Field(
        None,
        description="Current page URL from the extension (for website-aware RAG).",
    )


class IndexPageRequest(BaseModel):
    """Page content from the extension to index."""

    session_id: str = Field(
        ...,
        description="Session identifier for scoping the index.",
    )
    url: str = Field(
        ...,
        description="The page URL.",
    )
    title: str = Field(
        "",
        description="Page title.",
    )
    content: str = Field(
        "",
        description="Extracted page text content.",
    )
    description: str = Field(
        "",
        description="Meta description.",
    )
    headings: str = Field(
        "",
        description="Page headings (h1-h3).",
    )


class IngestRequest(BaseModel):
    """Website ingestion request."""

    url: str = Field(
        ...,
        description="The full HTTP/HTTPS URL of the website to crawl and ingest.",
    )


class IngestResponse(BaseModel):
    """Result of the crawl and ingestion operation."""

    status: str = "success"
    url: str
    chunks_ingested: int
    message: str


# ── Internal ────────────────────────────────────────────────────────────────


class ChatMessage(BaseModel):
    """A single message in conversation history."""

    role: str  # "user" | "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ── Responses ───────────────────────────────────────────────────────────────


class SessionInfo(BaseModel):
    """Metadata about an active chat session."""

    session_id: str
    message_count: int
    created_at: Optional[datetime] = None


class HealthResponse(BaseModel):
    """Health-check response."""

    status: str = "ok"
    version: str
    llm_provider: str
    llm_model: str


class SessionListResponse(BaseModel):
    """List of active sessions."""

    sessions: List[SessionInfo]
    total: int
