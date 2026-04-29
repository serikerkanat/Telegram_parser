from __future__ import annotations

import re

from ..normalization.unit_normalizer import normalize_volume
from ..schemas.candidate import Candidate, Span
from ..utils import unique_by

VOLUME_PATTERN = re.compile(
    r"(\d{1,3}(?:[.,]\d{1,2})?)(?:\s*/\s*(\d{1,3}(?:[.,]\d{1,2})?))?\s*(?:м3|м³|куб(?:а|ов)?|куб)(?=$|[^\w])",
    re.IGNORECASE,
)


def extract_volume_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    _ = context
    candidates: list[Candidate] = []
    for match in VOLUME_PATTERN.finditer(text):
        normalized_value = normalize_volume(match.group(1), match.group(2))
        if not normalized_value:
            continue
        candidates.append(
            Candidate(
                entity_type="volume_m3",
                raw_text=match.group(0),
                normalized_value=normalized_value,
                span=Span(match.start(), match.end()),
                method="regex_volume",
                score=0.83 if match.group(2) else 0.86,
                metadata={"lower_bound": match.group(1), "upper_bound": match.group(2)},
            )
        )
    result = unique_by(candidates, lambda candidate: candidate.normalized_value)
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result
