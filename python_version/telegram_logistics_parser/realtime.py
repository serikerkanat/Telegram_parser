from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone

from .llm_fallback import GeminiLLMFallback
from .pipeline import offer_to_dict, process_telegram_message
from .preprocess.cleaner import preprocess_message
from .schemas.offer import Offer
from .utils import parse_numeric_value


def coerce_realtime_message(payload: dict | str) -> dict:
    source = payload.get("message") if isinstance(payload, dict) and isinstance(payload.get("message"), dict) else payload
    if isinstance(source, str):
        source = {"text": source}

    if not isinstance(source, dict):
        raise ValueError("Realtime payload must be a message object or raw text.")

    message_text = source.get("text")
    if message_text in (None, ""):
        message_text = source.get("raw_text") or source.get("message_text") or ""

    now = datetime.now(timezone.utc).isoformat()
    message_id = source.get("id") or source.get("message_id")
    if message_id is None:
        message_id = int(datetime.now(timezone.utc).timestamp() * 1000)

    return {
        "id": message_id,
        "type": source.get("type") or "message",
        "date": source.get("date") or source.get("source_message_date") or now,
        "from": source.get("from") or source.get("source_sender") or source.get("sender") or source.get("sender_name"),
        "from_id": source.get("from_id") or source.get("sender_id"),
        "chat_id": source.get("chat_id"),
        "chat_title": source.get("chat_title"),
        "chat_username": source.get("chat_username"),
        "forwarded_from": source.get("forwarded_from"),
        "forwarded_from_id": source.get("forwarded_from_id"),
        "text": message_text,
    }


def build_realtime_stats(offers: list[Offer], message_count: int = 1) -> dict[str, object]:
    price_values = [value for value in (parse_numeric_value(offer.price) for offer in offers) if value is not None]
    status_counts = Counter(offer.status for offer in offers)

    route_price_buckets: dict[str, list[float]] = defaultdict(list)
    route_counts: Counter[str] = Counter()
    vehicle_counts: Counter[str] = Counter()

    for offer in offers:
        if offer.route_from and offer.route_to:
            route_key = f"{offer.route_from} - {offer.route_to}"
            route_counts[route_key] += 1
            price_value = parse_numeric_value(offer.price)
            if price_value is not None:
                route_price_buckets[route_key].append(price_value)
        if offer.vehicle_type:
            vehicle_counts[offer.vehicle_type] += 1

    total_vehicle_mentions = sum(vehicle_counts.values())
    top_routes = [
        {
            "route": route,
            "count": count,
            "avgRate": round(sum(route_price_buckets[route]) / len(route_price_buckets[route]))
            if route_price_buckets[route]
            else 0,
        }
        for route, count in route_counts.most_common(5)
    ]
    truck_type_stats = [
        {
            "type": vehicle_type,
            "count": count,
            "percentage": round((count / total_vehicle_mentions) * 100) if total_vehicle_mentions else 0,
        }
        for vehicle_type, count in vehicle_counts.most_common(5)
    ]

    unique_contacts = {
        (offer.contact_name or "", offer.phone or "", offer.telegram_username or "")
        for offer in offers
        if offer.contact_name or offer.phone or offer.telegram_username
    }

    return {
        "totalMessages": message_count,
        "totalOffers": len(offers),
        "cleanOffers": status_counts.get("clean", 0),
        "needsReviewOffers": status_counts.get("needs_review", 0),
        "rejectedOffers": status_counts.get("rejected", 0),
        "averageRate": round(sum(price_values) / len(price_values)) if price_values else 0,
        "uniqueContacts": len(unique_contacts),
        "topRoutes": top_routes,
        "truckTypeStats": truck_type_stats,
    }


def build_realtime_payload(
    payload: dict | str,
    llm_fallback: GeminiLLMFallback | None = None,
) -> dict[str, object]:
    message = coerce_realtime_message(payload)
    preprocessed = preprocess_message(message)
    offers = process_telegram_message(message, llm_fallback=llm_fallback)

    totals = {
        "messages": 1,
        "offers": len(offers),
        "clean": sum(1 for offer in offers if offer.status == "clean"),
        "needs_review": sum(1 for offer in offers if offer.status == "needs_review"),
        "rejected": sum(1 for offer in offers if offer.status == "rejected"),
    }
    if llm_fallback:
        totals["llm_attempted"] = llm_fallback.attempted
        totals["llm_applied"] = llm_fallback.applied
        totals["llm_failed"] = llm_fallback.failed

    return {
        "message": {
            "id": message["id"],
            "date": message["date"],
            "sender": message.get("from") or message.get("forwarded_from"),
            "chatId": message.get("chat_id"),
            "chatTitle": message.get("chat_title"),
            "chatUsername": message.get("chat_username"),
            "rawText": preprocessed["raw_text"],
            "cleanedText": preprocessed["cleaned_text"],
            "structuredPhones": preprocessed.get("structured_phones", []),
            "structuredUsernames": preprocessed.get("structured_usernames", []),
            "receivedAt": datetime.now(timezone.utc).isoformat(),
        },
        "totals": totals,
        "stats": build_realtime_stats(offers, message_count=1),
        "offers": [offer_to_dict(offer) for offer in offers],
    }
