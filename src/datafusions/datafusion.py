"""Provider-independent OpenAI-compatible inference adapter for Katana."""
from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from bot.nlp_clients.base_nlp_client import (
    NLPAPIError,
    NLPAuthenticationError,
    NLPBadRequestError,
    NLPInternalServerError,
    NLPRateLimitError,
    NLPServiceError,
)


class DataFusion:
    """Small synchronous chat-completions client.

    Configure KATANA_LLM_BASE_URL, KATANA_LLM_MODEL and KATANA_LLM_API_KEY.
    OpenAI-compatible providers can be used by changing the base URL and model.
    No key is embedded in code or silently loaded from provider-specific fallbacks.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key if api_key is not None else (
            os.getenv("KATANA_LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
        )
        self.base_url = (
            base_url or os.getenv("KATANA_LLM_BASE_URL") or "https://api.openai.com/v1"
        ).rstrip("/")
        self.model = model or os.getenv("KATANA_LLM_MODEL") or "gpt-4o-mini"
        self.timeout = timeout
        if not self.api_key:
            raise NLPAuthenticationError(
                "KATANA_LLM_API_KEY (or OPENAI_API_KEY) is not configured."
            )
        if not self.model:
            raise NLPBadRequestError("KATANA_LLM_MODEL must not be empty.")
        if not self.base_url.startswith("https://"):
            raise NLPBadRequestError("The LLM base URL must use HTTPS.")

    def get_response(self, history: list[dict]) -> str:
        """Send validated chat history to an OpenAI-compatible chat endpoint."""
        if not isinstance(history, list) or not history:
            raise NLPBadRequestError("Conversation history must be a non-empty list.")

        messages = []
        for item in history:
            if not isinstance(item, dict):
                raise NLPBadRequestError("Each history item must be an object.")
            role, content = item.get("role"), item.get("content")
            if role not in {"system", "user", "assistant"} or not isinstance(content, str):
                raise NLPBadRequestError(
                    "History items require a supported role and string content."
                )
            messages.append({"role": role, "content": content})

        payload = json.dumps({"model": self.model, "messages": messages}).encode("utf-8")
        request = Request(
            f"{self.base_url}/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = f"LLM provider returned HTTP {exc.code}."
            if exc.code in (401, 403):
                raise NLPAuthenticationError(detail, exc) from exc
            if exc.code == 429:
                raise NLPRateLimitError(detail, exc) from exc
            if exc.code == 400:
                raise NLPBadRequestError(detail, exc) from exc
            if exc.code >= 500:
                raise NLPInternalServerError(detail, exc) from exc
            raise NLPAPIError(detail, exc) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise NLPServiceError("Could not reach the configured LLM provider.", exc) from exc
        except (UnicodeDecodeError, json.JSONDecodeError, AttributeError) as exc:
            raise NLPAPIError("LLM provider returned an invalid response.", exc) from exc

        try:
            text = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise NLPAPIError(
                "LLM provider response did not contain a chat message.", exc
            ) from exc
        if not isinstance(text, str) or not text.strip():
            raise NLPAPIError("LLM provider returned an empty chat message.")
        return text.strip()
