from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from copy import deepcopy

from .normalization.cities import find_city_mentions, normalize_city
from .schemas.offer import Offer
from .utils import digits_only, normalize_comparable_text, parse_numeric_value
from .validation.business_rules import validate_offer
from .validation.confidence import build_field_confidence


class GeminiLLMFallback:
    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-2.5-flash",
        max_items: int = 200,
        timeout_seconds: int = 45,
        max_retries: int = 2,
        retry_delay_seconds: float = 1.5,
    ) -> None:
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.model = model
        self.max_items = max_items
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self.attempted = 0
        self.applied = 0
        self.failed = 0

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def can_attempt(self, offer: Offer) -> bool:
        return self.enabled and offer.status == "needs_review" and self.attempted < self.max_items

    def maybe_resolve(
        self,
        offer: Offer,
        segment: dict[str, object],
        candidates_by_field: dict[str, list],
        resolutions: dict[str, dict],
    ) -> Offer:
        if not self.can_attempt(offer):
            return offer

        self.attempted += 1
        try:
            llm_result = self._call_gemini(offer, segment, candidates_by_field)
            updated_offer, applied_fields = self._apply_result(offer, segment, llm_result)
            if not applied_fields:
                updated_offer.debug_info.setdefault("llm_fallback", {})
                updated_offer.debug_info["llm_fallback"].update(
                    {
                        "used": True,
                        "model": self.model,
                        "applied_fields": [],
                        "llm_confidence": llm_result.get("llm_confidence"),
                        "notes": llm_result.get("notes"),
                    }
                )
                return updated_offer

            validation = validate_offer(
                updated_offer,
                {"candidates_by_field": candidates_by_field, "resolutions": resolutions},
            )
            confidence = build_field_confidence(resolutions, validation)
            updated_offer.field_confidence = confidence["field_confidence"]
            updated_offer.status = confidence["status"]
            updated_offer.review_reasons = [reason["message"] for reason in validation["reasons"]]
            updated_offer.debug_info.setdefault("llm_fallback", {})
            updated_offer.debug_info["llm_fallback"].update(
                {
                    "used": True,
                    "model": self.model,
                    "applied_fields": applied_fields,
                    "llm_confidence": llm_result.get("llm_confidence"),
                    "notes": llm_result.get("notes"),
                }
            )
            self.applied += 1
            return updated_offer
        except Exception as error:  # noqa: BLE001
            self.failed += 1
            offer.debug_info.setdefault("llm_fallback", {})
            offer.debug_info["llm_fallback"].update(
                {
                    "used": True,
                    "model": self.model,
                    "error": str(error),
                }
            )
            return offer

    def _call_gemini(
        self,
        offer: Offer,
        segment: dict[str, object],
        candidates_by_field: dict[str, list],
    ) -> dict[str, object]:
        prompt = self._build_prompt(offer, segment, candidates_by_field)
        payload = {
            "contents": [
                {
                    "parts": [{"text": prompt}],
                }
            ],
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
                "responseJsonSchema": self._response_schema(),
            },
        }
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        request = urllib.request.Request(
            url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            method="POST",
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key or "",
            },
        )

        body = None
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                    body = json.loads(response.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", errors="replace")
                last_error = RuntimeError(f"Gemini HTTP {error.code}: {detail}")
                if error.code in {429, 500, 502, 503, 504} and attempt < self.max_retries:
                    time.sleep(self.retry_delay_seconds * (2**attempt))
                    continue
                raise last_error from error
            except urllib.error.URLError as error:
                last_error = RuntimeError(f"Gemini URL error: {error.reason}")
                if attempt < self.max_retries:
                    time.sleep(self.retry_delay_seconds * (2**attempt))
                    continue
                raise last_error from error

        if body is None:
            raise last_error or RuntimeError("Gemini request failed without a response body.")

        try:
            text = body["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
        except Exception as error:  # noqa: BLE001
            raise RuntimeError(f"Unexpected Gemini response: {body}") from error

    def _response_schema(self) -> dict[str, object]:
        return {
            "type": "object",
            "properties": {
                "route_from": {"type": "string"},
                "route_to": {"type": "string"},
                "phone": {"type": "string"},
                "price": {"type": "string"},
                "currency": {"type": "string", "enum": ["", "USD", "EUR", "KZT", "RUB", "CNY"]},
                "weight_tons": {"type": "string"},
                "volume_m3": {"type": "string"},
                "vehicle_type": {
                    "type": "string",
                    "enum": ["", "refrigerator", "tent", "tandem", "platform", "lowbed", "trawl", "container", "truck", "mega", "box"],
                },
                "loading_type": {"type": "string", "enum": ["", "top", "side", "rear", "full", "partial"]},
                "loading_date": {"type": "string"},
                "llm_confidence": {"type": "number"},
                "notes": {"type": "string"},
            },
            "required": [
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
                "llm_confidence",
                "notes",
            ],
        }

    def _build_prompt(
        self,
        offer: Offer,
        segment: dict[str, object],
        candidates_by_field: dict[str, list],
    ) -> str:
        candidate_summary = {
            field_name: [
                {
                    "raw_text": candidate.raw_text,
                    "normalized_value": candidate.normalized_value,
                    "score": candidate.score,
                }
                for candidate in candidates[:5]
            ]
            for field_name, candidates in candidates_by_field.items()
        }
        current_offer = {
            "route_from": offer.route_from or "",
            "route_to": offer.route_to or "",
            "phone": offer.phone or "",
            "price": offer.price or "",
            "currency": offer.currency or "",
            "weight_tons": offer.weight_tons or "",
            "volume_m3": offer.volume_m3 or "",
            "vehicle_type": offer.vehicle_type or "",
            "loading_type": offer.loading_type or "",
            "loading_date": offer.loading_date or "",
        }
        instructions = {
            "task": "Resolve only ambiguous logistics fields conservatively.",
            "rules": [
                "Use only facts that are present in the raw text or candidate list.",
                "Do not invent phone numbers, cities, prices, dates, or vehicle types.",
                "If a field is unknown, return an empty string.",
                "Prefer canonical route labels in the form 'Город, Страна'.",
                "Return only valid JSON matching the schema.",
            ],
        }
        return json.dumps(
            {
                "instructions": instructions,
                "raw_text": segment["raw_text"],
                "cleaned_text": segment["cleaned_text"],
                "current_offer": current_offer,
                "review_reasons": offer.review_reasons,
                "candidates": candidate_summary,
            },
            ensure_ascii=False,
            indent=2,
        )

    def _apply_result(
        self,
        offer: Offer,
        segment: dict[str, object],
        llm_result: dict[str, object],
    ) -> tuple[Offer, list[str]]:
        updated = deepcopy(offer)
        raw_text = segment["raw_text"]
        applied_fields: list[str] = []

        for field_name in (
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
        ):
            proposed = str(llm_result.get(field_name, "") or "").strip()
            if not proposed:
                continue
            if not self._is_supported_value(field_name, proposed, raw_text, updated):
                continue
            if getattr(updated, field_name) == proposed:
                continue
            setattr(updated, field_name, proposed)
            applied_fields.append(field_name)

        return updated, applied_fields

    def _is_supported_value(self, field_name: str, proposed: str, raw_text: str, offer: Offer) -> bool:
        normalized_text = normalize_comparable_text(raw_text)

        if field_name == "phone":
            digits = digits_only(proposed)
            return 10 <= len(digits) <= 12 and digits in digits_only(raw_text)

        if field_name in {"route_from", "route_to"}:
            city = normalize_city(proposed.split(",")[0].strip())
            if not city:
                return False
            mentions = find_city_mentions(raw_text)
            return any(mention.canonical == city.canonical for mention in mentions)

        if field_name == "price":
            value = parse_numeric_value(proposed)
            if value is None:
                return False
            digits = re.sub(r"\D", "", proposed)
            return bool(digits) and digits in re.sub(r"\D", "", raw_text)

        if field_name == "currency":
            currency_hints = {
                "USD": r"(\$|usd|дол)",
                "EUR": r"(€|eur|евро)",
                "KZT": r"(тг|тенге|kzt)",
                "RUB": r"(руб|rub|\bр\b)",
                "CNY": r"(юан|cny|¥)",
            }
            return proposed in currency_hints and bool(
                re.search(currency_hints[proposed], normalized_text, re.IGNORECASE)
            )

        if field_name == "weight_tons":
            value = parse_numeric_value(proposed)
            if value is None:
                return False
            return digits_fragment_in_text(proposed, raw_text)

        if field_name == "volume_m3":
            value = parse_numeric_value(proposed)
            return value is not None and digits_fragment_in_text(proposed, raw_text)

        if field_name == "vehicle_type":
            return proposed in {"refrigerator", "tent", "tandem", "platform", "lowbed", "trawl", "container", "truck", "mega", "box"}

        if field_name == "loading_type":
            return proposed in {"top", "side", "rear", "full", "partial"}

        if field_name == "loading_date":
            return bool(re.search(r"\d{1,2}[./,]\d{1,2}", raw_text) or re.search(r"(сегодня|завтра|послезавтра)", normalized_text))

        return False


def digits_fragment_in_text(value: str, raw_text: str) -> bool:
    digits = re.sub(r"\D", "", value)
    return bool(digits) and digits in re.sub(r"\D", "", raw_text)
