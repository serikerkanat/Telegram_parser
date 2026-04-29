from __future__ import annotations

from .entity_ranker import sort_candidates
from ..utils import clamp


def resolve_route(candidates: list | None = None) -> dict[str, object]:
    sorted_candidates = sort_candidates(candidates or [])
    best = sorted_candidates[0] if sorted_candidates else None
    runner_up = sorted_candidates[1] if len(sorted_candidates) > 1 else None
    gap = (best.score - runner_up.score) if best and runner_up else 1
    ambiguous = bool(best and runner_up and gap < 0.10)
    return {
        "candidate": best,
        "alternatives": sorted_candidates[:3],
        "ambiguous": ambiguous,
        "confidence": clamp((best.score if best else 0) - (0.10 if ambiguous else 0)),
    }
