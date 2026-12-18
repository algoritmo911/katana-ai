"""Generate KnowledgeUnits from prompts.

Mock LLM by default. Wire a real client when keys exist (CONTRIBUTING P0-2).
"""
from __future__ import annotations

import random
from typing import Any, Dict, List

from sc.models import KnowledgeUnit


class MockOpenAIAPI:
    def generate_text(self, prompt: str, context: Dict[str, Any]) -> str:
        return f"Generated content for prompt: '{prompt}' with context: {context}"

    def generate_tags(self, content: str, num_tags: int = 5) -> List[str]:
        possible = [
            "knowledge",
            "sapiens",
            "contribution",
            "graph",
            "protocol",
            "memory",
            "agent",
        ]
        n = min(num_tags, len(possible))
        return random.sample(possible, n)


_openai_client = MockOpenAIAPI()


def generate_ku_from_prompt(prompt: str, context: Dict[str, Any] | None = None) -> KnowledgeUnit:
    """Create a KU from a natural-language prompt + optional context."""
    context = context or {}
    generated = _openai_client.generate_text(prompt, context)
    tags = _openai_client.generate_tags(generated, num_tags=random.randint(2, 5))
    return KnowledgeUnit(
        quantum_fingerprint="",
        entropy_signature=None,
        data={"prompt": prompt, "context": context, "generated_text": generated},
        tags=tags,
    )
