from __future__ import annotations

import re

from ..schemas.candidate import Candidate, Span
from ..utils import is_likely_person_name, looks_like_company, unique_by

COMPANY_PATTERN = re.compile(
    r"\b(?:тоо|ооо|llc|ип)\s+[A-Za-zА-Яа-яЁё0-9\"«»\s.-]{2,40}\b",
    re.IGNORECASE,
)


def extract_company_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    context = context or {}
    candidates: list[Candidate] = []
    sender_name = context.get("sender_name") or ""
    if looks_like_company(sender_name):
        candidates.append(
            Candidate(
                entity_type="company_name",
                raw_text=sender_name,
                normalized_value=sender_name.strip(),
                method="sender_metadata",
                score=0.82,
            )
        )
    for match in COMPANY_PATTERN.finditer(text):
        candidates.append(
            Candidate(
                entity_type="company_name",
                raw_text=match.group(0),
                normalized_value=match.group(0).strip(),
                span=Span(match.start(), match.end()),
                method="regex_company",
                score=0.79,
            )
        )
    result = unique_by(candidates, lambda candidate: candidate.normalized_value)
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result


def extract_contact_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    _ = text
    context = context or {}
    sender_name = context.get("sender_name") or ""
    if sender_name and not looks_like_company(sender_name) and is_likely_person_name(sender_name):
        return [
            Candidate(
                entity_type="contact_name",
                raw_text=sender_name,
                normalized_value=sender_name.strip(),
                method="sender_metadata",
                score=0.76,
            )
        ]
    return []
