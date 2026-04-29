from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from telegram_logistics_parser.extractors.phones import extract_phone_candidates
from telegram_logistics_parser.extractors.prices import extract_price_candidates
from telegram_logistics_parser.extractors.weights import extract_weight_candidates
from telegram_logistics_parser.extractors.volumes import extract_volume_candidates
from telegram_logistics_parser.extractors.routes import extract_route_candidates
from telegram_logistics_parser.extractors.vehicles import extract_vehicle_candidates
from telegram_logistics_parser.pipeline import process_telegram_message
from telegram_logistics_parser.preprocess.cleaner import preprocess_message
from telegram_logistics_parser.preprocess.segmenter import segment_message


def run_tests() -> None:
    candidates = extract_phone_candidates("тел: +7 (706) 161-52-27")
    assert candidates[0].normalized_value == "77061615227"

    candidates = extract_price_candidates("Фрахт 5800$ оплата 50,50 безнал 70/30")
    assert len(candidates) == 1
    assert candidates[0].normalized_value == "5800"
    assert candidates[0].metadata["currency"] == "USD"

    assert extract_weight_candidates("ВЕС: 21.5 тонны")[0].normalized_value == "21.5"
    assert extract_volume_candidates("Нужен тент 92 куб")[0].normalized_value == "92"

    route = extract_route_candidates("Алашонкоу Москва 120 куб")[0]
    assert route.normalized_value["from"] == "Алашанькоу, Китай"
    assert route.normalized_value["to"] == "Москва, Россия"

    vehicle = extract_vehicle_candidates("Нужен реф с режимом +15", {"semantic_features": {"vehicle": [], "cold": []}})[0]
    assert vehicle.normalized_value == "refrigerator"

    message = preprocess_message(
        {
            "id": 1,
            "date": "2026-01-01T10:00:00",
            "from": "operator",
            "text": "Алашанькоу Москва 120 куб тандем\n\nАлашанькоу Джизак 92 куб тент 21.5 тонны",
        }
    )
    assert len(segment_message(message)) == 2

    offers = process_telegram_message(
        {
            "id": 2,
            "type": "message",
            "date": "2026-01-01T10:25:59",
            "from": "dispatcher",
            "text": [
                "Хоргос -> Минск\nгабариты: 7310 2450 3320\nВЕС: 29 тонн\n",
                {"type": "phone", "text": "+77071555577"},
                "",
            ],
        }
    )
    assert len(offers) == 1
    assert offers[0].phone == "77071555577"
    assert offers[0].weight_tons == "29"
    assert "В одном объявлении найдено несколько телефонов." not in offers[0].review_reasons

    offers = process_telegram_message(
        {
            "id": 3,
            "type": "message",
            "date": "2026-01-01T10:12:27",
            "from": "dispatcher",
            "text": [
                "Алашанькоу -> Джизак\nНужен тент 92 куб\nВЕС: 21.5 тонны",
                {"type": "phone", "text": "+77071555577"},
            ],
        }
    )
    assert offers[0].loading_date is None
    assert offers[0].weight_tons == "21.5"
    assert offers[0].volume_m3 == "92"

    print("8/8 tests passed")


if __name__ == "__main__":
    run_tests()
