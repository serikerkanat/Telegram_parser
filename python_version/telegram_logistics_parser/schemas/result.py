from __future__ import annotations

from dataclasses import dataclass, field

from .offer import Offer


@dataclass
class PipelineResult:
    source_file: str | None = None
    processed_at: str | None = None
    totals: dict[str, int] = field(
        default_factory=lambda: {
            "messages": 0,
            "offers": 0,
            "clean": 0,
            "needs_review": 0,
            "rejected": 0,
        }
    )
    offers: list[Offer] = field(default_factory=list)
