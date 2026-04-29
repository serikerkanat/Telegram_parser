from __future__ import annotations

import re

from ..schemas.candidate import Candidate, Span
from ..utils import digits_only, text_window, unique_by

PHONE_PATTERN = re.compile(r"(?:\+?\d[\d()\s-]{8,}\d)")


def normalize_phone(raw_value: str) -> str | None:
    digits = digits_only(raw_value)
    if not 10 <= len(digits) <= 12:
        return None
    return digits


def extract_phone_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    context = context or {}
    candidates: list[Candidate] = []

    for phone in context.get("structured_phones", []):
        normalized_value = normalize_phone(phone)
        if normalized_value:
            candidates.append(
                Candidate(
                    entity_type="phone",
                    raw_text=phone,
                    normalized_value=normalized_value,
                    method="telegram_entity",
                    score=0.98,
                    metadata={"source": "telegram_entity"},
                )
            )

    for match in PHONE_PATTERN.finditer(text):
        raw_text = match.group(0)
        normalized_value = normalize_phone(raw_text)
        if not normalized_value:
            continue
        start, end = match.span()
        window = text_window(text, start, end, 20).lower()
        has_contact_context = bool(
            re.search(r"(тел|ватсап|whatsapp|звон|контакт|📞|☎|📱|📲)", window)
        )
        looks_like_dimensions = bool(
            re.search(r"\d{3,4}\s+\d{3,4}\s+\d{3,4}", raw_text)
            or re.search(r"(габарит|размер|высота|длина|ширина)", window)
        )
        if looks_like_dimensions and not has_contact_context:
            continue

        candidates.append(
            Candidate(
                entity_type="phone",
                raw_text=raw_text,
                normalized_value=normalized_value,
                span=Span(start, end),
                method="regex_phone",
                score=0.9 if has_contact_context else 0.82,
                metadata={"contact_context": has_contact_context},
            )
        )

    result = unique_by(candidates, lambda candidate: candidate.normalized_value)
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result
