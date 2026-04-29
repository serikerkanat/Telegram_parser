from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from telegram_logistics_parser.llm_fallback import GeminiLLMFallback
from telegram_logistics_parser.realtime import build_realtime_payload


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
    parser = argparse.ArgumentParser(description="Parse a single Telegram message for realtime showcase")
    parser.add_argument("--input-json", default=None, help="Optional path to a JSON file with one message payload")
    parser.add_argument("--use-llm", action="store_true")
    parser.add_argument("--llm-model", default="gemini-2.5-flash")
    return parser.parse_args()


def read_payload(args: argparse.Namespace) -> dict | str:
    if args.input_json:
        return json.loads(Path(args.input_json).read_text(encoding="utf-8"))

    stdin_payload = sys.stdin.read().strip()
    if not stdin_payload:
        raise ValueError("Expected JSON payload on stdin or via --input-json.")
    return json.loads(stdin_payload)


def main() -> None:
    load_dotenv(ROOT / ".env", ROOT.parent / ".env")
    args = parse_args()
    payload = read_payload(args)
    llm_fallback = GeminiLLMFallback(model=args.llm_model, max_items=1) if args.use_llm else None
    result = build_realtime_payload(payload, llm_fallback=llm_fallback)
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2))
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
