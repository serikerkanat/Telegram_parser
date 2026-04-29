from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Span:
    start: int | None = None
    end: int | None = None


@dataclass
class Candidate:
    entity_type: str
    raw_text: str
    normalized_value: Any = None
    span: Span = field(default_factory=Span)
    method: str = "unknown"
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
