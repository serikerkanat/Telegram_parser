from __future__ import annotations

import re

from ..normalization.vehicle_mapper import match_vehicle_aliases
from ..schemas.candidate import Candidate, Span
from ..utils import text_window, unique_by


def extract_vehicle_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    context = context or {}
    semantic = context.get("semantic_features", {})
    emoji_signals = [*(semantic.get("vehicle") or []), *(semantic.get("cold") or [])]
    matches = match_vehicle_aliases(text, emoji_signals)

    candidates: list[Candidate] = []
    for match in matches:
        window = (
            text_window(text, match["start"], match["end"], 16).lower()
            if match["start"] is not None
            else text.lower()
        )
        requested = bool(re.search(r"(нужен|нужна|требует|нужны)", window))
        is_cold_mode = match["canonical"] == "refrigerator" and bool(
            re.search(r"(режим|\+\d{1,2})", window)
        )
        candidates.append(
            Candidate(
                entity_type="vehicle_type",
                raw_text=match["raw_text"],
                normalized_value=match["canonical"],
                span=Span(match["start"], match["end"]),
                method=match["method"],
                score=min(
                    match["score"] + (0.08 if requested else 0) + (0.06 if is_cold_mode else 0),
                    0.96,
                ),
                metadata={"requested": requested, "is_cold_mode": is_cold_mode},
            )
        )

    result = unique_by(candidates, lambda candidate: candidate.normalized_value)
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result
