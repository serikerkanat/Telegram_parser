from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from ..schemas.candidate import Candidate, Span
from ..utils import text_window, unique_by

DATE_PATTERN = re.compile(r"\b(\d{1,2})[./,](\d{1,2})(?:[./,](\d{2,4}))?\b")
RELATIVE_PATTERN = re.compile(r"\b(сегодня|завтра|послезавтра)\b", re.IGNORECASE)


def _reference_datetime(reference_date: str | None) -> datetime:
    if reference_date:
        try:
            return datetime.fromisoformat(reference_date.replace("Z", "+00:00"))
        except ValueError:
            pass
    return datetime.now(timezone.utc)


def parse_date_parts(day_text: str, month_text: str, year_text: str | None, reference_date: str | None) -> str | None:
    day = int(day_text)
    month = int(month_text)
    if not (1 <= day <= 31 and 1 <= month <= 12):
        return None
    ref = _reference_datetime(reference_date)
    year = int(year_text) if year_text else ref.year
    if year_text and year < 100:
        year += 2000
    try:
        candidate = datetime(year, month, day, tzinfo=timezone.utc)
    except ValueError:
        return None
    if not year_text and month + 6 < ref.month:
        candidate = candidate.replace(year=candidate.year + 1)
    return candidate.date().isoformat()


def parse_relative_date(raw_text: str, reference_date: str | None) -> str:
    ref = _reference_datetime(reference_date)
    normalized = raw_text.lower()
    offset = 0 if normalized == "сегодня" else 1 if normalized == "завтра" else 2
    return (ref + timedelta(days=offset)).date().isoformat()


def extract_date_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    context = context or {}
    candidates: list[Candidate] = []

    for match in DATE_PATTERN.finditer(text):
        start, end = match.span()
        line_start = text.rfind("\n", 0, start) + 1
        line_end = text.find("\n", end)
        if line_end == -1:
            line_end = len(text)
        line = text[line_start:line_end].strip()
        immediate_after = text[end : end + 2]
        immediate_before = text[max(0, start - 2) : start]
        if re.search(r"[*xх]", immediate_after, re.IGNORECASE) or re.search(r"[*xх]", immediate_before, re.IGNORECASE):
            continue

        normalized_value = parse_date_parts(
            match.group(1),
            match.group(2),
            match.group(3),
            context.get("message_date"),
        )
        if not normalized_value:
            continue

        window = text_window(text, start, end, 20).lower()
        after_token = text[end : end + 12].lower()
        before_token = text[max(0, start - 12) : start].lower()
        if re.match(r"\s*(тон|т\b|куб|м3|м³|ос|ед)", after_token):
            continue
        if re.search(r"(вес|тон|куб|габарит|размер)", before_token) and not match.group(3):
            continue

        has_date_context = bool(
            re.search(r"(дата|погруз|загруз|срочно)", window)
            or re.search(r"\b(?:на|к)\s+\d{1,2}[./,]\d{1,2}(?:[./,]\d{2,4})?\b", line, re.IGNORECASE)
        )
        standalone_line = line == match.group(0)
        if not match.group(3) and not has_date_context and not standalone_line:
            continue

        candidates.append(
            Candidate(
                entity_type="loading_date",
                raw_text=match.group(0),
                normalized_value=normalized_value,
                span=Span(start, end),
                method="regex_date",
                score=0.86 if has_date_context or standalone_line else 0.76,
                metadata={"has_date_context": has_date_context},
            )
        )

    for match in RELATIVE_PATTERN.finditer(text.lower()):
        start, end = match.span()
        candidates.append(
            Candidate(
                entity_type="loading_date",
                raw_text=match.group(0),
                normalized_value=parse_relative_date(match.group(0), context.get("message_date")),
                span=Span(start, end),
                method="relative_date",
                score=0.8,
            )
        )

    result = unique_by(candidates, lambda candidate: candidate.normalized_value)
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result
