from __future__ import annotations

import json
import re
from pathlib import Path

from ..schemas.candidate import Candidate, Span
from ..utils import LETTER_CLASS, normalize_comparable_text, unique_by

_loading_keywords_path = Path(__file__).resolve().parents[1] / "dictionaries" / "loading_keywords.json"
LOADING_KEYWORDS = json.loads(_loading_keywords_path.read_text(encoding="utf-8"))


def extract_loading_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    _ = context
    comparable = normalize_comparable_text(text)
    candidates: list[Candidate] = []
    for keyword in LOADING_KEYWORDS:
        for alias in keyword.get("aliases", []):
            pattern = re.compile(
                rf"(?<![{LETTER_CLASS}]){re.escape(normalize_comparable_text(alias))}(?![{LETTER_CLASS}])"
            )
            for match in pattern.finditer(comparable):
                candidates.append(
                    Candidate(
                        entity_type="loading_type",
                        raw_text=match.group(0),
                        normalized_value=keyword["canonical"],
                        span=Span(match.start(), match.end()),
                        method="dictionary_loading",
                        score=0.8,
                    )
                )
    result = unique_by(candidates, lambda candidate: candidate.normalized_value)
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result
