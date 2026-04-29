from __future__ import annotations

import re
from typing import Callable, Iterable, TypeVar

LETTER_CLASS = r"A-Za-zА-Яа-яЁё"

T = TypeVar("T")


def normalize_whitespace(value: object) -> str:
    text = str(value or "")
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_comparable_text(value: object) -> str:
    return normalize_whitespace(value).lower().replace("ё", "е")


def parse_numeric_value(raw_value: object) -> float | None:
    if raw_value is None:
        return None

    normalized = str(raw_value)
    normalized = re.sub(r"\s+", "", normalized)
    normalized = re.sub(r"(\d),(\d{3}\b)", r"\1\2", normalized)
    normalized = normalized.replace(",", ".")

    try:
        value = float(normalized)
    except ValueError:
        return None

    return value


def format_number(value: float | None) -> str | None:
    if value is None:
        return None

    rounded = round(value, 2)
    if float(int(rounded)) == rounded:
        return str(int(rounded))

    return str(rounded)


def unique_by(items: Iterable[T], key_fn: Callable[[T], object]) -> list[T]:
    seen: dict[object, T] = {}
    for item in items:
        key = key_fn(item)
        existing = seen.get(key)
        item_score = getattr(item, "score", 0) or 0
        existing_score = getattr(existing, "score", 0) if existing else 0
        if existing is None or item_score > existing_score:
            seen[key] = item
    return list(seen.values())


def text_window(text: str, start: int | None, end: int | None, radius: int = 24) -> str:
    if start is None or end is None:
        return text
    from_index = max(0, start - radius)
    to_index = min(len(text), end + radius)
    return text[from_index:to_index]


def clamp(value: float, min_value: float = 0.0, max_value: float = 1.0) -> float:
    return max(min_value, min(max_value, value))


def average(values: Iterable[float]) -> float:
    values = list(values)
    if not values:
        return 0.0
    return sum(values) / len(values)


def digits_only(value: object) -> str:
    return re.sub(r"\D", "", str(value or ""))


def is_likely_person_name(value: str | None) -> bool:
    if not value:
        return False
    trimmed = value.strip()
    if len(trimmed) < 4:
        return False
    if re.fullmatch(r"[A-Z]{2,4}", trimmed):
        return False
    return bool(re.fullmatch(r"[A-Za-zА-Яа-яЁё]+(?:[\s-][A-Za-zА-Яа-яЁё]+){0,2}", trimmed))


def looks_like_company(value: str | None) -> bool:
    if not value:
        return False
    return bool(
        re.search(
            r"(logistic|cargo|company|trans|тоо|ооо|llc|express|logistics|логист|карго)",
            value,
            re.IGNORECASE,
        )
    )
