from __future__ import annotations

from ..utils import format_number, parse_numeric_value


def normalize_weight(raw_value: str | None) -> str | None:
    return format_number(parse_numeric_value(raw_value))


def normalize_volume(raw_value: str | None, fallback_value: str | None = None) -> str | None:
    primary = parse_numeric_value(raw_value)
    secondary = parse_numeric_value(fallback_value)
    if primary is not None and secondary is not None:
        return format_number(max(primary, secondary))
    return format_number(primary if primary is not None else secondary)


def normalize_price(raw_value: str | None) -> str | None:
    return format_number(parse_numeric_value(raw_value))
