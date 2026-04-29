from __future__ import annotations

import json
from pathlib import Path

from ..utils import normalize_comparable_text


def _build_alias_map() -> dict[str, str]:
    dictionaries_path = Path(__file__).resolve().parents[1] / "dictionaries" / "currency_keywords.json"
    payload = json.loads(dictionaries_path.read_text(encoding="utf-8"))
    alias_map: dict[str, str] = {}
    for currency in payload:
        for alias in currency["aliases"]:
            alias_map[normalize_comparable_text(alias)] = currency["code"]
    return alias_map


ALIAS_TO_CODE = _build_alias_map()


def normalize_currency(raw_value: str | None) -> str | None:
    if not raw_value:
        return None
    comparable = normalize_comparable_text(raw_value).strip()
    return ALIAS_TO_CODE.get(comparable)
