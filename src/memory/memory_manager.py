"""Short-term chat memory with Redis primary and in-memory fallback."""
from __future__ import annotations

import json
import logging
import os
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    import redis
except ImportError:  # pragma: no cover
    redis = None  # type: ignore


class MemoryManager:
    """Chat history store. Uses Redis when available, otherwise process-local dict."""

    DEFAULT_TTL_SECONDS = 7 * 24 * 60 * 60  # 7 days

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        password: Optional[str] = None,
        chat_history_ttl_seconds: Optional[int] = None,
    ) -> None:
        self.redis_client = None
        self._local: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.ttl_seconds = (
            chat_history_ttl_seconds
            if chat_history_ttl_seconds is not None
            else self.DEFAULT_TTL_SECONDS
        )
        if self.ttl_seconds is not None and self.ttl_seconds <= 0:
            logger.warning("Chat history TTL disabled (non-positive value).")
            self.ttl_seconds = None

        if redis is None:
            logger.warning("redis package not installed — using in-memory memory only.")
            return

        try:
            client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=False,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            client.ping()
            self.redis_client = client
            logger.info("Connected to Redis at %s:%s/%s", host, port, db)
        except Exception as e:
            logger.warning(
                "Redis unavailable (%s). Falling back to in-memory history.", e
            )
            self.redis_client = None

    def _get_chat_key(self, chat_id: str) -> str:
        return f"chat_history:{chat_id}"

    def get_history(
        self, chat_id: str, limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        if self.redis_client:
            return self._get_history_redis(chat_id, limit)
        history = list(self._local.get(chat_id, []))
        if limit and limit > 0:
            return history[-limit:]
        return history

    def _get_history_redis(
        self, chat_id: str, limit: Optional[int]
    ) -> List[Dict[str, Any]]:
        key = self._get_chat_key(chat_id)
        try:
            if limit is None or limit <= 0:
                raw = self.redis_client.lrange(key, 0, -1)
            else:
                raw = self.redis_client.lrange(key, -limit, -1)
            history: List[Dict[str, Any]] = []
            for item in raw:
                try:
                    history.append(json.loads(item.decode("utf-8")))
                except Exception:
                    logger.warning("Skipping undecodable history entry for %s", chat_id)
            if raw and self.ttl_seconds:
                self.redis_client.expire(key, self.ttl_seconds)
            return history
        except Exception as e:
            logger.error("Redis get_history failed for %s: %s", chat_id, e)
            return list(self._local.get(chat_id, []))

    def add_message_to_history(self, chat_id: str, message: Dict[str, Any]) -> None:
        if "timestamp" not in message:
            message = {
                **message,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        if "role" not in message or "content" not in message:
            logger.error("Message missing role/content for chat %s: %s", chat_id, message)
            return

        # Always keep a local copy so history survives Redis blips in-process.
        self._local[chat_id].append(message)

        if not self.redis_client:
            return

        key = self._get_chat_key(chat_id)
        try:
            self.redis_client.rpush(key, json.dumps(message, ensure_ascii=False))
            if self.ttl_seconds:
                self.redis_client.expire(key, self.ttl_seconds)
        except Exception as e:
            logger.error("Redis add_message failed for %s: %s", chat_id, e)

    def clear_history(self, chat_id: str) -> None:
        self._local.pop(chat_id, None)
        if not self.redis_client:
            return
        try:
            self.redis_client.delete(self._get_chat_key(chat_id))
            logger.info("Cleared history for chat %s", chat_id)
        except Exception as e:
            logger.error("Redis clear_history failed for %s: %s", chat_id, e)

    delete_history = clear_history
