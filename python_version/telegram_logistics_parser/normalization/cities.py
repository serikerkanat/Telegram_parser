from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from ..utils import LETTER_CLASS, normalize_comparable_text


@dataclass
class CityEntry:
    alias: str
    canonical: str
    country: str
    label: str


@dataclass
class CityMention:
    start: int
    end: int
    alias: str
    canonical: str
    country: str
    label: str


def _load_city_entries() -> list[CityEntry]:
    dictionaries_path = Path(__file__).resolve().parents[1] / "dictionaries" / "cities.json"
    payload = json.loads(dictionaries_path.read_text(encoding="utf-8"))
    merged: dict[tuple[str, str], set[str]] = {}

    for city in payload:
        key = (city["canonical"], city["country"])
        aliases = merged.setdefault(key, set())
        aliases.add(normalize_comparable_text(city["canonical"]))
        for alias in city.get("aliases", []):
            aliases.add(normalize_comparable_text(alias))

    entries: list[CityEntry] = []
    for (canonical, country), aliases in merged.items():
        for alias in aliases:
            entries.append(
                CityEntry(
                    alias=alias,
                    canonical=canonical,
                    country=country,
                    label=f"{canonical}, {country}",
                )
            )

    return sorted(entries, key=lambda item: len(item.alias), reverse=True)


CITY_ENTRIES = _load_city_entries()


def _mentions_overlap(left: CityMention, right: CityMention) -> bool:
    return left.start < right.end and right.start < left.end


def find_city_mentions(text: str) -> list[CityMention]:
    comparable = normalize_comparable_text(text)
    mentions: list[CityMention] = []

    for entry in CITY_ENTRIES:
        pattern = re.compile(
            rf"(?<![{LETTER_CLASS}]){re.escape(entry.alias)}(?![{LETTER_CLASS}])"
        )
        for match in pattern.finditer(comparable):
            mention = CityMention(
                start=match.start(),
                end=match.end(),
                alias=match.group(0),
                canonical=entry.canonical,
                country=entry.country,
                label=entry.label,
            )
            if any(_mentions_overlap(existing, mention) for existing in mentions):
                continue
            mentions.append(mention)

    return sorted(mentions, key=lambda item: item.start)


def normalize_city(value: str | None) -> CityEntry | None:
    if not value:
        return None
    comparable = normalize_comparable_text(value)
    for entry in CITY_ENTRIES:
        if entry.alias == comparable:
            return entry
    return None
