from __future__ import annotations

from ..config import THRESHOLDS
from ..utils import average, clamp


def _field_reason_penalty(field_name: str, reasons: list[dict[str, object]]) -> float:
    field_reasons = [
        reason
        for reason in reasons
        if reason.get("field") == field_name
        or (field_name in {"route_from", "route_to"} and reason.get("field") == "route")
    ]
    return sum(0.25 if reason.get("severity") == "critical" else 0.12 for reason in field_reasons)


def build_field_confidence(resolutions: dict[str, dict], validation: dict[str, object]) -> dict[str, object]:
    reasons = validation["reasons"]
    field_confidence = {
        "route_from": 0.0,
        "route_to": 0.0,
        "phone": 0.0,
        "price": 0.0,
        "currency": 0.0,
        "weight_tons": 0.0,
        "volume_m3": 0.0,
        "vehicle_type": 0.0,
        "loading_type": 0.0,
        "loading_date": 0.0,
        "telegram_username": 0.0,
        "contact_name": 0.0,
        "company_name": 0.0,
    }

    for field_name, resolution in resolutions.items():
        candidate = resolution.get("candidate")
        if not candidate:
            continue
        field_confidence[field_name] = clamp(
            resolution.get("confidence", 0.0) - _field_reason_penalty(field_name, reasons)
        )

    route_resolution = resolutions.get("route")
    if route_resolution and route_resolution.get("candidate"):
        value = clamp(route_resolution.get("confidence", 0.0) - _field_reason_penalty("route_from", reasons))
        field_confidence["route_from"] = value
        field_confidence["route_to"] = value

    price_resolution = resolutions.get("price")
    if price_resolution and price_resolution.get("candidate"):
        field_confidence["currency"] = clamp(
            (price_resolution.get("confidence", 0.0) if price_resolution["candidate"].metadata.get("currency") else 0.45)
            - _field_reason_penalty("currency", reasons)
        )

    core_fields = [
        field_confidence["route_from"],
        field_confidence["route_to"],
        field_confidence["phone"],
        field_confidence["vehicle_type"],
        field_confidence["weight_tons"],
        field_confidence["volume_m3"],
        field_confidence["price"],
    ]
    overall = clamp(
        average([value for value in core_fields if value > 0])
        - sum(0.08 if reason["severity"] == "critical" else 0.03 for reason in reasons)
    )

    if validation["has_critical"] or overall < THRESHOLDS["reject_offer"]:
        status = "rejected"
    elif reasons or overall < THRESHOLDS["clean_offer"]:
        status = "needs_review"
    else:
        status = "clean"

    return {"field_confidence": field_confidence, "overall": overall, "status": status}
