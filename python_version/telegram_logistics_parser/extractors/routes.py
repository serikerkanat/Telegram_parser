from __future__ import annotations

import re

from ..normalization.cities import CityMention, find_city_mentions
from ..schemas.candidate import Candidate, Span
from ..utils import normalize_comparable_text, unique_by


def _create_route_candidate(
    text: str,
    from_mention: CityMention,
    to_mention: CityMention,
    via_mentions: list[CityMention],
    score: float,
    method: str,
) -> Candidate:
    return Candidate(
        entity_type="route",
        raw_text=text[from_mention.start : to_mention.end],
        normalized_value={
            "from": from_mention.label,
            "to": to_mention.label,
            "via": [mention.label for mention in via_mentions],
        },
        span=Span(from_mention.start, to_mention.end),
        method=method,
        score=score,
        metadata={
            "from_alias": from_mention.alias,
            "to_alias": to_mention.alias,
            "via": [mention.alias for mention in via_mentions],
        },
    )


def _score_between(text_between: str, start_offset: int) -> float:
    score = 0.62
    if start_offset < 20:
        score += 0.06
    if re.search(r"(->|-)", text_between):
        score += 0.12
    if re.search(r"(?:из|с|от)\s*$", text_between) or re.search(r"^(?:из|с|от)\s+", text_between):
        score += 0.10
    if re.search(r"(?:в|до|на)\s*$", text_between) or re.search(r"^(?:в|до|на)\s+", text_between):
        score += 0.08
    if re.search(r"(растамож|выгруз|тамож)", text_between):
        score += 0.08
    if len(text_between) <= 16:
        score += 0.05
    return min(score, 0.96)


def extract_route_candidates(text: str, context: dict | None = None) -> list[Candidate]:
    _ = context
    comparable_text = normalize_comparable_text(text)
    mentions = find_city_mentions(comparable_text)
    if len(mentions) < 2:
        return []

    candidates: list[Candidate] = []
    limited_mentions = mentions[:5]
    for index, from_mention in enumerate(limited_mentions[:-1]):
        for target_index in range(index + 1, min(len(limited_mentions), index + 4)):
            to_mention = limited_mentions[target_index]
            text_between = comparable_text[from_mention.end : to_mention.start]
            if len(text_between) > 48 and not re.search(r"(растамож|выгруз)", text_between):
                continue
            if (
                not re.search(r"(->|-|из|с|от|в|до|на|растамож|выгруз)", text_between)
                and from_mention.start > 18
            ):
                continue
            via_mentions = limited_mentions[index + 1 : target_index]
            candidates.append(
                _create_route_candidate(
                    comparable_text,
                    from_mention,
                    to_mention,
                    via_mentions,
                    _score_between(text_between, from_mention.start),
                    "city_route_pair",
                )
            )

    if len(limited_mentions) >= 3:
        from_mention = limited_mentions[0]
        to_mention = limited_mentions[-1]
        via_mentions = limited_mentions[1:-1]
        bridge = comparable_text[from_mention.end : to_mention.start]
        if re.search(r"(->|-|растамож|выгруз|через|тамож)", bridge):
            candidates.append(
                _create_route_candidate(
                    comparable_text,
                    from_mention,
                    to_mention,
                    via_mentions,
                    0.84,
                    "multi_point_route",
                )
            )

    result = unique_by(
        candidates,
        lambda candidate: (
            candidate.normalized_value["from"],
            candidate.normalized_value["to"],
            tuple(candidate.normalized_value["via"]),
        ),
    )
    result.sort(key=lambda candidate: candidate.score, reverse=True)
    return result
