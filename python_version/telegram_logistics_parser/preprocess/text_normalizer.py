from __future__ import annotations

import re
import unicodedata

from ..config import SEMANTIC_EMOJI_GROUPS, SEMANTIC_EMOJI_SET
from ..utils import normalize_comparable_text, normalize_whitespace


def extract_semantic_features(text: str) -> dict[str, list[str]]:
    detected = {
        "all": [],
        "currency": [],
        "vehicle": [],
        "contact": [],
        "cold": [],
        "urgent": [],
        "route": [],
    }
    for char in text or "":
        if char not in SEMANTIC_EMOJI_SET:
            continue
        detected["all"].append(char)
        for group, emojis in SEMANTIC_EMOJI_GROUPS.items():
            if char in emojis:
                detected[group].append(char)
    return detected


def strip_noise_emoji(text: str) -> str:
    cleaned: list[str] = []
    for char in text or "":
        if char in {"\uFE0F", "\u200D"}:
            continue
        if char in SEMANTIC_EMOJI_SET:
            cleaned.extend([" ", char, " "])
            continue
        if unicodedata.category(char) == "So" and ord(char) > 0x2600:
            cleaned.append(" ")
            continue
        cleaned.append(char)
    return "".join(cleaned)


def normalize_text(raw_text: str) -> dict[str, object]:
    normalized_source = unicodedata.normalize("NFKC", str(raw_text or ""))
    semantic_features = extract_semantic_features(normalized_source)
    normalized_text = normalize_whitespace(
        strip_noise_emoji(normalized_source)
        .replace("➡", " -> ")
        .replace("➜", " -> ")
        .replace("➝", " -> ")
        .replace("→", " -> ")
    )
    normalized_text = re.sub(r"[•▪◾◽]", "\n", normalized_text)
    normalized_text = re.sub(r"[*_~`]+", " ", normalized_text)
    normalized_text = re.sub(r"[|]+", " ", normalized_text)
    normalized_text = re.sub(r"\t+", " ", normalized_text)
    normalized_text = re.sub(r"\s*-\s*", " - ", normalized_text)
    normalized_text = normalize_whitespace(normalized_text)

    return {
        "normalized_text": normalized_text,
        "cleaned_text": normalize_comparable_text(normalized_text),
        "semantic_features": semantic_features,
    }
