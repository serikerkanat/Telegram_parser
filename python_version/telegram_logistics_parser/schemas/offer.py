from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Offer:
    source_message_id: int | None = None
    source_message_date: str | None = None
    source_sender: str | None = None
    raw_text: str = ""
    cleaned_text: str = ""
    route_from: str | None = None
    route_to: str | None = None
    phone: str | None = None
    price: str | None = None
    currency: str | None = None
    weight_tons: str | None = None
    volume_m3: str | None = None
    vehicle_type: str | None = None
    loading_type: str | None = None
    loading_date: str | None = None
    telegram_username: str | None = None
    contact_name: str | None = None
    company_name: str | None = None
    comment: str | None = None
    field_confidence: dict[str, float] = field(default_factory=dict)
    review_reasons: list[str] = field(default_factory=list)
    status: str = "needs_review"
    debug_info: dict[str, Any] = field(default_factory=dict)
