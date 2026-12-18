"""Minimal DataFusion: routes history to an NLP backend.

Current state: local stub that always answers.
Next: wire Anthropic / OpenAI clients when keys are present.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class DataFusion:
    """Thin facade over NLP providers."""

    def __init__(self) -> None:
        self.mode = "stub"
        logger.info("DataFusion initialized in stub mode")

    def get_response(self, history: List[Dict[str, Any]]) -> str:
        """Return a reply for the given chat history."""
        if not history:
            return (
                "Katana online (stub). Напишите сообщение или JSON-команду "
                "{\"type\": \"...\", \"module\": \"...\", \"args\": {}, \"id\": 1}."
            )

        last = history[-1]
        content = (last.get("content") or "").strip()
        role = last.get("role", "user")

        if role != "user" or not content:
            return "Katana (stub): жду сообщение от пользователя."

        # Keep answers short and predictable while we rebuild the real stack.
        preview = content if len(content) <= 200 else content[:200] + "…"
        return (
            f"⚔️ Katana (working/stub)\n"
            f"Принял: «{preview}»\n"
            f"История: {len(history)} сообщений.\n"
            f"Режим: локальный stub. NLP-провайдеры подключим следующим шагом."
        )
