from typing import List, Any, Optional
from dataclasses import dataclass, field
import uuid
import json


@dataclass
class KnowledgeUnit:
    """
    Fundamental unit of knowledge in the Sapiens Coin system.

    One person — one coin. Value accrues when KUs are created, linked, and reused.
    quantum_fingerprint / entropy_signature are intentionally simple stubs:
    replace them with stronger measures (see CONTRIBUTING P0-3).
    """

    quantum_fingerprint: str = ""
    entropy_signature: Optional[float] = None
    linked_ku_ids: List[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    tags: List[str] = field(default_factory=list)
    data: Any = None

    def __post_init__(self) -> None:
        if not self.quantum_fingerprint:
            self.quantum_fingerprint = f"qfp_{uuid.uuid4().hex[:16]}"

        if self.entropy_signature is None:
            self.entropy_signature = self._estimate_entropy(self.data)
        else:
            try:
                self.entropy_signature = float(self.entropy_signature)
            except (ValueError, TypeError):
                self.entropy_signature = self._estimate_entropy(self.data)

    @staticmethod
    def _estimate_entropy(data: Any) -> float:
        """Placeholder density measure — replace with a real estimator."""
        if data is None:
            return 0.0
        if isinstance(data, str):
            return float(len(data))
        if isinstance(data, (dict, list)):
            try:
                return float(len(json.dumps(data, ensure_ascii=False)))
            except TypeError:
                return float(len(str(data)))
        return float(len(str(data)))
