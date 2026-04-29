from __future__ import annotations

from .entity_ranker import resolve_single_value


def resolve_phone(candidates: list | None = None) -> dict[str, object]:
    candidates = candidates or []
    resolution = resolve_single_value(candidates)
    resolution["multiple_distinct_phones"] = len(
        {candidate.normalized_value for candidate in candidates}
    ) > 1
    return resolution
