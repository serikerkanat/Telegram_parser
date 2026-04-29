from __future__ import annotations

from ..utils import digits_only


def _push_reason(
    reasons: list[dict[str, object]],
    message: str,
    severity: str = "warning",
    field: str | None = None,
    code: str | None = None,
) -> None:
    reasons.append({"message": message, "severity": severity, "field": field, "code": code})


def _looks_like_logistics_offer(offer, candidates_by_field: dict[str, list]) -> bool:
    return bool(
        offer.route_from
        or offer.route_to
        or offer.vehicle_type
        or offer.weight_tons
        or offer.volume_m3
        or offer.price
        or offer.phone
        or candidates_by_field.get("route")
        or candidates_by_field.get("vehicle_type")
    )


def validate_offer(offer, context: dict | None = None) -> dict[str, object]:
    context = context or {}
    reasons: list[dict[str, object]] = []
    candidates_by_field = context.get("candidates_by_field", {})
    resolutions = context.get("resolutions", {})

    if not _looks_like_logistics_offer(offer, candidates_by_field):
        _push_reason(reasons, "Сообщение не похоже на логистическое объявление.", "critical", code="non_logistics")
    if not offer.route_from or not offer.route_to:
        _push_reason(reasons, "Не удалось уверенно определить обе точки маршрута.", field="route", code="missing_route")
    if not offer.phone:
        _push_reason(reasons, "Не найден телефон контакта.", field="phone", code="missing_phone")
    if offer.phone:
        length = len(digits_only(offer.phone))
        if length < 10 or length > 12:
            _push_reason(reasons, "Телефон выглядит неправдоподобно после нормализации.", "critical", "phone", "bad_phone_length")
    if offer.price and not offer.currency:
        _push_reason(reasons, "Цена найдена без уверенной валюты.", field="price", code="missing_currency")
    if offer.currency and not offer.price:
        _push_reason(reasons, "Найдена валюта, но цена не определена.", field="price", code="missing_price")
    if offer.weight_tons:
        weight = float(offer.weight_tons)
        if weight < 0.5 or weight > 80:
            _push_reason(reasons, "Вес выходит за ожидаемый диапазон для стандартного объявления.", field="weight_tons", code="weight_outlier")
    if offer.volume_m3:
        volume = float(offer.volume_m3)
        if volume < 5 or volume > 200:
            _push_reason(reasons, "Объем выглядит нетипично и требует проверки.", field="volume_m3", code="volume_outlier")
    if offer.route_from and offer.route_to and offer.route_from == offer.route_to:
        _push_reason(reasons, "Маршрут отправления и назначения совпадают.", field="route", code="same_route_points")
    if resolutions.get("phone", {}).get("multiple_distinct_phones"):
        _push_reason(reasons, "В одном объявлении найдено несколько телефонов.", field="phone", code="multiple_phones")
    if resolutions.get("route", {}).get("ambiguous"):
        _push_reason(reasons, "Маршрут неоднозначен, есть несколько близких кандидатов.", field="route", code="ambiguous_route")

    strong_signals = sum(
        1
        for value in [
            offer.route_from and offer.route_to,
            offer.phone,
            offer.vehicle_type,
            offer.weight_tons,
            offer.volume_m3,
            offer.price,
        ]
        if value
    )
    if strong_signals < 2:
        _push_reason(reasons, "Слишком мало сильных полей для надежного использования записи.", "critical", code="too_few_signals")

    return {
        "reasons": reasons,
        "has_critical": any(reason["severity"] == "critical" for reason in reasons),
    }
