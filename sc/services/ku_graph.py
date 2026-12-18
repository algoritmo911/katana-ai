"""In-memory directed weighted graph of KnowledgeUnits.

Persist me (CONTRIBUTING P1-2).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

# from_ku_id -> [(to_ku_id, weight), ...]
ku_links: Dict[str, List[Tuple[str, float]]] = {}


def add_link(from_ku_id: str, to_ku_id: str, weight: float) -> bool:
    if not (0.0 <= weight <= 1.0):
        print(f"Error: weight must be in [0, 1], got {weight}")
        return False

    if from_ku_id not in ku_links:
        ku_links[from_ku_id] = []

    for i, (target_id, _) in enumerate(ku_links[from_ku_id]):
        if target_id == to_ku_id:
            ku_links[from_ku_id][i] = (to_ku_id, weight)
            return True

    ku_links[from_ku_id].append((to_ku_id, weight))
    return True


def get_links_from(ku_id: str) -> Optional[List[Tuple[str, float]]]:
    return ku_links.get(ku_id)


def get_all_links() -> Dict[str, List[Tuple[str, float]]]:
    return ku_links
