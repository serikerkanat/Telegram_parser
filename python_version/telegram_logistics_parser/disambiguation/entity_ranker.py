from __future__ import annotations

from ..schemas.candidate import Candidate
from ..utils import clamp


def sort_candidates(candidates: list[Candidate] | None = None) -> list[Candidate]:
    candidates = candidates or []
    return sorted(
        candidates,
        key=lambda candidate: (
            -(candidate.score or 0),
            candidate.span.start if candidate.span.start is not None else 10**9,
        ),
    )


def resolve_single_value(candidates: list[Candidate] | None = None) -> dict[str, object]:
    sorted_candidates = sort_candidates(candidates)
    best = sorted_candidates[0] if sorted_candidates else None
    runner_up = sorted_candidates[1] if len(sorted_candidates) > 1 else None
    gap = (best.score - runner_up.score) if best and runner_up else 1
    ambiguous = bool(best and runner_up and gap < 0.08)
    return {
        "candidate": best,
        "alternatives": sorted_candidates[:3],
        "ambiguous": ambiguous,
        "confidence": clamp((best.score if best else 0) - (0.08 if ambiguous else 0)),
    }
