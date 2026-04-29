from __future__ import annotations

import re

from ..normalization.cities import find_city_mentions
from ..utils import LETTER_CLASS, normalize_comparable_text, normalize_whitespace


def looks_like_separator(paragraph: str) -> bool:
    return bool(re.fullmatch(r"[#=*_\-]{3,}", paragraph.strip()))


def looks_like_route_hint(value: str) -> bool:
    text = normalize_comparable_text(value)
    if len(find_city_mentions(text)) >= 2:
        return True
    if re.search(
        rf"(?:^|[\s,;])(из|с|от)\s+[{LETTER_CLASS}\- ]+\s+(?:в|до|на)\s+[{LETTER_CLASS}\- ]+",
        text,
    ):
        return True
    return bool(re.search(rf"[{LETTER_CLASS}][{LETTER_CLASS}\- ]{{1,40}}\s*(?:->|-)\s*[{LETTER_CLASS}][{LETTER_CLASS}\- ]{{1,40}}", text))


def split_segment_by_lines(segment_text: str) -> list[str]:
    lines = [
        normalize_whitespace(line)
        for line in re.split(r"\n+", segment_text)
    ]
    lines = [line for line in lines if line]

    if sum(1 for line in lines if looks_like_route_hint(line)) <= 1:
        return [segment_text]

    segments: list[str] = []
    current: list[str] = []
    current_has_route = False

    for line in lines:
        line_has_route = looks_like_route_hint(line)
        if current and line_has_route and current_has_route:
            segments.append("\n".join(current))
            current = [line]
            current_has_route = True
            continue
        current.append(line)
        current_has_route = current_has_route or line_has_route

    if current:
        segments.append("\n".join(current))

    return segments


def segment_message(preprocessed: dict[str, object]) -> list[dict[str, object]]:
    normalized_text = str(preprocessed["normalized_text"])
    paragraphs = [
        normalize_whitespace(paragraph)
        for paragraph in re.split(r"\n\s*\n+", normalized_text)
    ]
    paragraphs = [paragraph for paragraph in paragraphs if paragraph]

    grouped: list[str] = []
    current: list[str] = []
    current_has_route = False

    for paragraph in paragraphs:
        if looks_like_separator(paragraph):
            if current:
                grouped.append("\n\n".join(current))
            current = []
            current_has_route = False
            continue

        paragraph_has_route = looks_like_route_hint(paragraph)
        if current and paragraph_has_route and current_has_route:
            grouped.append("\n\n".join(current))
            current = [paragraph]
            current_has_route = True
            continue

        current.append(paragraph)
        current_has_route = current_has_route or paragraph_has_route

    if current:
        grouped.append("\n\n".join(current))

    segments: list[dict[str, object]] = []
    for index, segment_text in enumerate(
        [segment for group in grouped for segment in split_segment_by_lines(group)]
    ):
        cleaned_text = normalize_comparable_text(segment_text)
        if not cleaned_text:
            continue
        segments.append(
            {
                "segment_index": index,
                "raw_text": segment_text,
                "cleaned_text": cleaned_text,
            }
        )

    if segments:
        return segments

    return [
        {
            "segment_index": 0,
            "raw_text": normalized_text,
            "cleaned_text": preprocessed["cleaned_text"],
        }
    ]
