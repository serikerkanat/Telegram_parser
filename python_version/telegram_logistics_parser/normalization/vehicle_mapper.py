from __future__ import annotations

import json
import re
from pathlib import Path

from ..utils import LETTER_CLASS, normalize_comparable_text


def _load_definitions() -> list[dict]:
    dictionaries_path = Path(__file__).resolve().parents[1] / "dictionaries" / "vehicle_aliases.json"
    return json.loads(dictionaries_path.read_text(encoding="utf-8"))


VEHICLE_DEFINITIONS = _load_definitions()


def match_vehicle_aliases(text: str, emoji_features: list[str] | None = None) -> list[dict]:
    comparable = normalize_comparable_text(text)
    emoji_features = emoji_features or []
    matches: list[dict] = []

    for definition in VEHICLE_DEFINITIONS:
        for alias in definition.get("aliases", []):
            normalized_alias = normalize_comparable_text(alias)
            pattern = re.compile(
                rf"(?<![{LETTER_CLASS}]){re.escape(normalized_alias)}(?![{LETTER_CLASS}])"
            )
            for match in pattern.finditer(comparable):
                matches.append(
                    {
                        "canonical": definition["canonical"],
                        "raw_text": match.group(0),
                        "start": match.start(),
                        "end": match.end(),
                        "method": "dictionary_alias",
                        "score": 0.74,
                    }
                )

        allow_emoji_signal = definition["canonical"] in {"refrigerator", "truck"}
        matching_emoji = (
            [emoji for emoji in emoji_features if emoji in definition.get("emoji", [])]
            if allow_emoji_signal
            else []
        )
        if matching_emoji:
            matches.append(
                {
                    "canonical": definition["canonical"],
                    "raw_text": " ".join(matching_emoji),
                    "start": None,
                    "end": None,
                    "method": "semantic_emoji",
                    "score": 0.64,
                }
            )

    matches.sort(key=lambda item: item.get("score", 0), reverse=True)
    return matches
