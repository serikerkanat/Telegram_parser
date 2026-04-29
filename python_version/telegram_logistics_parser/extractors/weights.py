from __future__ import annotations

import re

from ..normalization.unit_normalizer import normalize_weight
from ..schemas.candidate import Candidate, Span
from ..utils import unique_by

WEIGHT_PATTERN = re.compile(
    r"(?:вес\s*[:\-]?\s*)?(\d{1,2}(?:[.,]\d{1,2})?|[1-9]\d)\s*(?:т|тонн(?:а|ы)?|тонны|тонна)(?=$|[^\w])",
    re.IGNORECASE,
)


def extract_weight_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    _ = context
    candidates: list[Candidate] = []
    for match in WEIGHT_PATTERN.finditer(text):
        normalized_value = normalize_weight(match.group(1))
        if not normalized_value:
            continue
        raw_text = match.group(0)
        candidates.append(
            Candidate(
                entity_type="weight_tons",
                raw_text=raw_text,
                normalized_value=normalized_value,
                span=Span(match.start(), match.end()),
                method="regex_weight",
                score=0.9 if re.search(r"вес", raw_text, re.IGNORECASE) else 0.79,
                metadata={"numeric_value": float(normalized_value)},
            )
        )
    result = unique_by(candidates, lambda candidate: candidate.normalized_value)
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result
