from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone

from .config import LIMITS
from .disambiguation.entity_ranker import resolve_single_value
from .disambiguation.phone_resolver import resolve_phone
from .disambiguation.route_resolver import resolve_route
from .extractors.companies import extract_company_candidates, extract_contact_candidates
from .extractors.dates import extract_date_candidates
from .extractors.loading import extract_loading_candidates
from .extractors.phones import extract_phone_candidates
from .extractors.prices import extract_price_candidates
from .extractors.routes import extract_route_candidates
from .extractors.usernames import extract_username_candidates
from .extractors.vehicles import extract_vehicle_candidates
from .extractors.volumes import extract_volume_candidates
from .extractors.weights import extract_weight_candidates
from .llm_fallback import GeminiLLMFallback
from .preprocess.cleaner import preprocess_message
from .preprocess.segmenter import segment_message
from .schemas.offer import Offer
from .schemas.result import PipelineResult
from .validation.business_rules import validate_offer
from .validation.confidence import build_field_confidence


def summarize_candidates(candidates: list) -> list[dict]:
    return [
        {
            "raw_text": candidate.raw_text,
            "normalized_value": candidate.normalized_value,
            "method": candidate.method,
            "score": candidate.score,
            "metadata": candidate.metadata,
        }
        for candidate in candidates[: LIMITS["max_debug_candidates_per_field"]]
    ]


def build_comment(raw_text: str) -> str | None:
    lines = [
        line.strip()
        for line in str(raw_text or "").splitlines()
        if line.strip()
    ]
    lines = [
        line
        for line in lines
        if any(
            token in line.lower()
            for token in (
                "груз",
                "адр",
                "режим",
                "растамож",
                "выгруз",
                "готов",
                "срочно",
                "негабарит",
                "химия",
                "краска",
                "коробк",
                "техник",
            )
        )
    ]
    return " | ".join(lines) if lines else None


def extract_candidates_for_segment(segment: dict[str, object], preprocessed: dict[str, object]) -> dict[str, list]:
    context = {
        "message_date": preprocessed.get("message_date"),
        "sender_name": preprocessed.get("sender_name"),
        "structured_phones": preprocessed.get("structured_phones", []),
        "structured_usernames": preprocessed.get("structured_usernames", []),
        "semantic_features": preprocessed.get("semantic_features", {}),
    }
    text = segment["raw_text"]
    return {
        "phone": extract_phone_candidates(text, context),
        "price": extract_price_candidates(text, context),
        "weight_tons": extract_weight_candidates(text, context),
        "volume_m3": extract_volume_candidates(text, context),
        "route": extract_route_candidates(text, context),
        "vehicle_type": extract_vehicle_candidates(text, context),
        "loading_type": extract_loading_candidates(text, context),
        "loading_date": extract_date_candidates(text, context),
        "telegram_username": extract_username_candidates(text, context),
        "company_name": extract_company_candidates(text, context),
        "contact_name": extract_contact_candidates(text, context),
    }


def build_offer_from_resolution(
    message: dict,
    segment: dict[str, object],
    candidates_by_field: dict[str, list],
    llm_fallback: GeminiLLMFallback | None = None,
) -> Offer:
    resolutions = {
        "route": resolve_route(candidates_by_field["route"]),
        "phone": resolve_phone(candidates_by_field["phone"]),
        "price": resolve_single_value(candidates_by_field["price"]),
        "weight_tons": resolve_single_value(candidates_by_field["weight_tons"]),
        "volume_m3": resolve_single_value(candidates_by_field["volume_m3"]),
        "vehicle_type": resolve_single_value(candidates_by_field["vehicle_type"]),
        "loading_type": resolve_single_value(candidates_by_field["loading_type"]),
        "loading_date": resolve_single_value(candidates_by_field["loading_date"]),
        "telegram_username": resolve_single_value(candidates_by_field["telegram_username"]),
        "company_name": resolve_single_value(candidates_by_field["company_name"]),
        "contact_name": resolve_single_value(candidates_by_field["contact_name"]),
    }

    route_value = resolutions["route"]["candidate"].normalized_value if resolutions["route"]["candidate"] else None
    price_candidate = resolutions["price"]["candidate"]

    offer = Offer(
        source_message_id=message.get("id"),
        source_message_date=message.get("date"),
        source_sender=message.get("from") or message.get("forwarded_from"),
        raw_text=segment["raw_text"],
        cleaned_text=segment["cleaned_text"],
        route_from=route_value["from"] if route_value else None,
        route_to=route_value["to"] if route_value else None,
        phone=resolutions["phone"]["candidate"].normalized_value if resolutions["phone"]["candidate"] else None,
        price=price_candidate.normalized_value if price_candidate else None,
        currency=price_candidate.metadata.get("currency") if price_candidate else None,
        weight_tons=resolutions["weight_tons"]["candidate"].normalized_value if resolutions["weight_tons"]["candidate"] else None,
        volume_m3=resolutions["volume_m3"]["candidate"].normalized_value if resolutions["volume_m3"]["candidate"] else None,
        vehicle_type=resolutions["vehicle_type"]["candidate"].normalized_value if resolutions["vehicle_type"]["candidate"] else None,
        loading_type=resolutions["loading_type"]["candidate"].normalized_value if resolutions["loading_type"]["candidate"] else None,
        loading_date=resolutions["loading_date"]["candidate"].normalized_value if resolutions["loading_date"]["candidate"] else None,
        telegram_username=resolutions["telegram_username"]["candidate"].normalized_value if resolutions["telegram_username"]["candidate"] else None,
        contact_name=resolutions["contact_name"]["candidate"].normalized_value if resolutions["contact_name"]["candidate"] else None,
        company_name=resolutions["company_name"]["candidate"].normalized_value if resolutions["company_name"]["candidate"] else None,
        comment=build_comment(segment["raw_text"]),
    )

    validation = validate_offer(
        offer,
        {"candidates_by_field": candidates_by_field, "resolutions": resolutions},
    )
    confidence = build_field_confidence(resolutions, validation)
    offer.field_confidence = confidence["field_confidence"]
    offer.status = confidence["status"]
    offer.review_reasons = [reason["message"] for reason in validation["reasons"]]
    offer.debug_info = {
        "overall_confidence": confidence["overall"],
        "reasons": validation["reasons"],
        "candidates": {
            field_name: summarize_candidates(candidates)
            for field_name, candidates in candidates_by_field.items()
        },
    }
    if llm_fallback:
        offer = llm_fallback.maybe_resolve(offer, segment, candidates_by_field, resolutions)
    return offer


def process_telegram_message(message: dict, llm_fallback: GeminiLLMFallback | None = None) -> list[Offer]:
    if not message or message.get("type") != "message" or not message.get("text"):
        return []
    preprocessed = preprocess_message(message)
    segments = segment_message(preprocessed)
    return [
        build_offer_from_resolution(
            message,
            segment,
            extract_candidates_for_segment(segment, preprocessed),
            llm_fallback=llm_fallback,
        )
        for segment in segments
    ]


def process_telegram_export(
    payload: dict | list,
    source_file: str | None = None,
    limit: int | None = None,
    llm_fallback: GeminiLLMFallback | None = None,
) -> PipelineResult:
    if isinstance(payload, list):
        messages = payload
    else:
        messages = payload.get("messages", []) if isinstance(payload, dict) else []

    if limit is not None:
        messages = messages[:limit]

    offers = [
        offer
        for message in messages
        for offer in process_telegram_message(message, llm_fallback=llm_fallback)
    ]
    totals = {
        "messages": len(messages),
        "offers": len(offers),
        "clean": sum(1 for offer in offers if offer.status == "clean"),
        "needs_review": sum(1 for offer in offers if offer.status == "needs_review"),
        "rejected": sum(1 for offer in offers if offer.status == "rejected"),
    }
    if llm_fallback:
        totals["llm_attempted"] = llm_fallback.attempted
        totals["llm_applied"] = llm_fallback.applied
        totals["llm_failed"] = llm_fallback.failed
    return PipelineResult(
        source_file=source_file,
        processed_at=datetime.now(timezone.utc).isoformat(),
        totals=totals,
        offers=offers,
    )


def offer_to_dict(offer: Offer) -> dict:
    return asdict(offer)


def result_to_dict(result: PipelineResult) -> dict:
    payload = asdict(result)
    payload["offers"] = [offer_to_dict(offer) for offer in result.offers]
    return payload
