from __future__ import annotations

import re

from ..schemas.candidate import Candidate, Span
from ..utils import unique_by

USERNAME_PATTERN = re.compile(r"@\w{4,}")


def extract_username_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    context = context or {}
    candidates: list[Candidate] = []
    for username in context.get("structured_usernames", []):
        candidates.append(
            Candidate(
                entity_type="telegram_username",
                raw_text=username,
                normalized_value=username,
                method="telegram_mention",
                score=0.96,
            )
        )
    for match in USERNAME_PATTERN.finditer(text):
        candidates.append(
            Candidate(
                entity_type="telegram_username",
                raw_text=match.group(0),
                normalized_value=match.group(0),
                span=Span(match.start(), match.end()),
                method="regex_username",
                score=0.87,
            )
        )
    result = unique_by(candidates, lambda candidate: candidate.normalized_value)
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result
