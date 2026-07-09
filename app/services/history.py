"""
Chat history store.

Provides in-memory session management with optional JSON file
persistence so history survives server restarts.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Dict, List, Optional

from app.models import ChatMessage, SessionInfo
from app.utils.logging import get_logger

logger = get_logger("services.history")


class ChatHistoryStore:
    """
    Manages per-session conversation history.

    Features:
      - Sliding window: keeps the last `max_length` messages per session.
      - File persistence: optionally saves/loads from a JSON file.
    """

    def __init__(
        self,
        max_length: int = 50,
        persist_path: Optional[str] = None,
        persist_enabled: bool = False,
    ) -> None:
        self._max_length = max_length
        self._persist_path = persist_path
        self._persist_enabled = persist_enabled and persist_path is not None
        self._store: Dict[str, List[ChatMessage]] = {}
        self._created_at: Dict[str, datetime] = {}

        if self._persist_enabled:
            self._load_from_disk()

    # ── Public API ───────────────────────────────────────────────────────

    def add_message(self, session_id: str, role: str, content: str) -> None:
        """Append a message to a session's history."""
        if session_id not in self._store:
            self._store[session_id] = []
            self._created_at[session_id] = datetime.utcnow()

        message = ChatMessage(role=role, content=content)
        self._store[session_id].append(message)

        # Sliding window — keep only the most recent messages
        if len(self._store[session_id]) > self._max_length:
            self._store[session_id] = self._store[session_id][-self._max_length:]

        if self._persist_enabled:
            self._save_to_disk()

    def get_history(self, session_id: str) -> List[ChatMessage]:
        """Return the conversation history for a session."""
        return self._store.get(session_id, [])

    def get_history_text(self, session_id: str) -> str:
        """Return conversation history formatted as text for LLM prompts."""
        messages = self.get_history(session_id)
        if not messages:
            return ""
        return "\n".join(
            f"{msg.role.capitalize()}: {msg.content}" for msg in messages
        )

    def clear_session(self, session_id: str) -> bool:
        """Clear a session's history. Returns True if the session existed."""
        existed = session_id in self._store
        self._store.pop(session_id, None)
        self._created_at.pop(session_id, None)

        if self._persist_enabled:
            self._save_to_disk()

        logger.info("Cleared session: %s (existed=%s)", session_id, existed)
        return existed

    def list_sessions(self) -> List[SessionInfo]:
        """Return metadata for all active sessions."""
        return [
            SessionInfo(
                session_id=sid,
                message_count=len(msgs),
                created_at=self._created_at.get(sid),
            )
            for sid, msgs in self._store.items()
        ]

    @property
    def session_count(self) -> int:
        return len(self._store)

    # ── Persistence ──────────────────────────────────────────────────────

    def _save_to_disk(self) -> None:
        """Serialize all sessions to a JSON file."""
        try:
            data = {}
            for sid, messages in self._store.items():
                data[sid] = {
                    "created_at": self._created_at.get(sid, datetime.utcnow()).isoformat(),
                    "messages": [
                        {
                            "role": msg.role,
                            "content": msg.content,
                            "timestamp": msg.timestamp.isoformat(),
                        }
                        for msg in messages
                    ],
                }
            with open(self._persist_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error("Failed to save history to disk: %s", e)

    def _load_from_disk(self) -> None:
        """Load sessions from a JSON file if it exists."""
        if not os.path.exists(self._persist_path):
            logger.info("No history file found at '%s' — starting fresh", self._persist_path)
            return

        try:
            with open(self._persist_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            for sid, session_data in data.items():
                self._created_at[sid] = datetime.fromisoformat(
                    session_data.get("created_at", datetime.utcnow().isoformat())
                )
                self._store[sid] = [
                    ChatMessage(
                        role=msg["role"],
                        content=msg["content"],
                        timestamp=datetime.fromisoformat(msg.get("timestamp", datetime.utcnow().isoformat())),
                    )
                    for msg in session_data.get("messages", [])
                ]

            logger.info(
                "Loaded %d sessions from '%s'",
                len(self._store),
                self._persist_path,
            )
        except Exception as e:
            logger.error("Failed to load history from disk: %s", e)
