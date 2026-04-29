from __future__ import annotations

from .text_normalizer import normalize_text


def flatten_telegram_text(text: object) -> dict[str, object]:
    fragments: list[dict[str, object]] = []
    structured_phones: list[str] = []
    structured_usernames: list[str] = []
    links: list[str] = []

    parts = text if isinstance(text, list) else [text]
    for part in parts:
        if isinstance(part, str):
            fragments.append({"type": "plain", "text": part})
            continue

        fragment = {
            "type": part.get("type", "plain"),
            "text": part.get("text", ""),
            "href": part.get("href"),
        }
        fragments.append(fragment)

        if fragment["type"] == "phone" and fragment["text"]:
            structured_phones.append(fragment["text"])
        if fragment["type"] == "mention" and fragment["text"]:
            structured_usernames.append(fragment["text"])
        if fragment["type"] in {"link", "text_link"}:
            links.append(fragment.get("href") or fragment["text"])

    raw_text = "".join(fragment["text"] for fragment in fragments)
    normalized = normalize_text(raw_text)
    return {
        "raw_text": raw_text,
        "fragments": fragments,
        "structured_phones": structured_phones,
        "structured_usernames": structured_usernames,
        "links": links,
        **normalized,
    }


def preprocess_message(message: dict) -> dict[str, object]:
    return {
        "message_id": message.get("id"),
        "message_date": message.get("date"),
        "sender_name": message.get("from") or message.get("forwarded_from"),
        "sender_id": message.get("from_id") or message.get("forwarded_from_id"),
        **flatten_telegram_text(message.get("text")),
    }
