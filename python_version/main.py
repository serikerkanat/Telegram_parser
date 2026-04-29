from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from telegram_logistics_parser.config import DEFAULT_INPUT_PATH, DEFAULT_OUTPUT_DIR, LIMITS, OUTPUT_FIELDS
from telegram_logistics_parser.llm_fallback import GeminiLLMFallback
from telegram_logistics_parser.pipeline import offer_to_dict, process_telegram_export, result_to_dict


def load_dotenv(*paths: Path) -> None:
    for path in paths:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, value = stripped.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Python rule-based Telegram logistics parser")
    parser.add_argument("--input", default=str(DEFAULT_INPUT_PATH))
    parser.add_argument("--out-dir", default=str(DEFAULT_OUTPUT_DIR))
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--use-llm", action="store_true")
    parser.add_argument("--llm-model", default="gemini-2.5-flash")
    parser.add_argument("--llm-max-items", type=int, default=200)
    return parser.parse_args()


def format_csv_value(field_name: str, value):
    if value in (None, ""):
        return ""
    if isinstance(value, list):
        value = " | ".join(str(item) for item in value)
    elif isinstance(value, dict):
        value = json.dumps(value, ensure_ascii=False)
    else:
        value = str(value)
    if field_name in {"phone", "source_message_id"}:
        return f'="{value}"'
    return value


def write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_csv(path: Path, offers: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(OUTPUT_FIELDS)
        for offer in offers:
            writer.writerow([format_csv_value(field, offer.get(field)) for field in OUTPUT_FIELDS])


def main() -> None:
    load_dotenv(ROOT / ".env", ROOT.parent / ".env")
    args = parse_args()
    input_path = Path(args.input).resolve()
    out_dir = Path(args.out_dir).resolve()
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    llm_fallback = None
    if args.use_llm:
        llm_fallback = GeminiLLMFallback(model=args.llm_model, max_items=args.llm_max_items)
    result = process_telegram_export(
        payload,
        source_file=str(input_path),
        limit=args.limit,
        llm_fallback=llm_fallback,
    )
    offers = [offer_to_dict(offer) for offer in result.offers]

    out_dir.mkdir(parents=True, exist_ok=True)
    clean_offers = [offer for offer in offers if offer["status"] == "clean"]
    review_offers = [offer for offer in offers if offer["status"] == "needs_review"]
    rejected_offers = [offer for offer in offers if offer["status"] == "rejected"]
    review_samples = review_offers[: LIMITS["max_review_examples"]]

    write_json(out_dir / "result.json", result_to_dict(result))
    write_json(out_dir / "clean.json", clean_offers)
    write_json(out_dir / "needs_review.json", review_offers)
    write_json(out_dir / "rejected.json", rejected_offers)
    write_json(out_dir / "review_cases.json", review_samples)
    write_csv(out_dir / "offers.csv", offers)

    print(
        json.dumps(
            {
                "input": str(input_path),
                "out_dir": str(out_dir),
                "totals": result.totals,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
