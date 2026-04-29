from __future__ import annotations

import re

from ..normalization.currency_normalizer import normalize_currency
from ..normalization.unit_normalizer import normalize_price
from ..schemas.candidate import Candidate, Span
from ..utils import text_window, unique_by

CURRENCY_PART = r"(?:\$+|usd|eur|€|руб(?:лей)?|р\b|тг|тенге|юан(?:ь|ей)?|cny)"
PRICE_CONTEXT = r"(?:фрахт|ставка|цена|стоим(?:ость)?|оплата|прайс)"
CONTEXT_PRICE_PATTERN = re.compile(
    rf"{PRICE_CONTEXT}\s*[:\-]?\s*(договорн\w+|\d{{3,6}}(?:[.,]\d{{1,2}})?)\s*({CURRENCY_PART})?",
    re.IGNORECASE,
)
CURRENCY_PRICE_PATTERN = re.compile(
    rf"(\d{{3,6}}(?:[.,]\d{{1,2}})?)\s*({CURRENCY_PART})",
    re.IGNORECASE,
)


def _create_price_candidate(raw_text: str, amount: str, currency_text: str | None, start: int, end: int, method: str) -> Candidate | None:
    normalized_value = normalize_price(amount)
    if not normalized_value:
        return None
    if float(normalized_value) < 100:
        return None
    currency = normalize_currency(currency_text)
    score = 0.92 if currency and method == "context_price" else 0.85 if currency else 0.72
    return Candidate(
        entity_type="price",
        raw_text=raw_text,
        normalized_value=normalized_value,
        span=Span(start, end),
        method=method,
        score=score,
        metadata={"currency": currency, "raw_currency": currency_text},
    )


def extract_price_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    _ = context
    candidates: list[Candidate] = []

    for match in CONTEXT_PRICE_PATTERN.finditer(text):
        raw_text = match.group(0)
        if re.search(r"договорн", raw_text, re.IGNORECASE):
            continue
        candidate = _create_price_candidate(raw_text, match.group(1), match.group(2), match.start(), match.end(), "context_price")
        if candidate:
            candidates.append(candidate)

    for match in CURRENCY_PRICE_PATTERN.finditer(text):
        start, end = match.span()
        if "%" in text_window(text, start, end, 18):
            continue
        candidate = _create_price_candidate(match.group(0), match.group(1), match.group(2), start, end, "currency_price")
        if candidate:
            candidates.append(candidate)

    result = unique_by(
        candidates,
        lambda candidate: f"{candidate.normalized_value}|{candidate.metadata.get('currency') or ''}",
    )
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result
