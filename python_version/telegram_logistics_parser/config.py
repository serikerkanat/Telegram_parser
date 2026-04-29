from __future__ import annotations

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
PACKAGE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT_PATH = ROOT_DIR.parent / "result.json"
DEFAULT_OUTPUT_DIR = ROOT_DIR / "output"

SEMANTIC_EMOJI_GROUPS = {
    "currency": ["$", "€", "¥", "💵", "💰", "💸"],
    "vehicle": ["🚛", "🚚", "🚐", "🚜"],
    "contact": ["📞", "☎", "📲", "📱", "📬", "📨"],
    "cold": ["❄", "🧊"],
    "urgent": ["⚡", "🔥", "🚨", "🔝"],
    "route": ["➡", "➜", "➝", "→"],
}

SEMANTIC_EMOJI_SET = {
    emoji for values in SEMANTIC_EMOJI_GROUPS.values() for emoji in values
}

PRIORITY_FIELDS = [
    "route_from",
    "route_to",
    "phone",
    "price",
    "currency",
    "weight_tons",
    "volume_m3",
    "vehicle_type",
    "loading_type",
    "loading_date",
]

OUTPUT_FIELDS = [
    "source_message_id",
    "source_message_date",
    "source_sender",
    "raw_text",
    "cleaned_text",
    "route_from",
    "route_to",
    "phone",
    "price",
    "currency",
    "weight_tons",
    "volume_m3",
    "vehicle_type",
    "loading_type",
    "loading_date",
    "telegram_username",
    "contact_name",
    "company_name",
    "comment",
    "status",
    "review_reasons",
]

THRESHOLDS = {
    "clean_offer": 0.74,
    "reject_offer": 0.35,
    "review_offer": 0.55,
    "clean_field": 0.70,
}

LIMITS = {
    "max_review_examples": 100,
    "max_debug_candidates_per_field": 5,
}
