from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from telethon import TelegramClient, events
from telethon.utils import get_display_name

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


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


def parse_bool(value: object, default: bool = False) -> bool:
    if value is None:
        return default
    normalized = str(value).strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    return default


def split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass
class ListenerConfig:
    api_id: int
    api_hash: str
    phone: str | None
    showcase_url: str
    session_path: Path
    source_chats: list[str]
    include_outgoing: bool
    use_llm: bool
    llm_model: str
    validate_only: bool
    list_dialogs: bool
    dialogs_limit: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Listen to Telegram and push new messages into realtime showcase")
    parser.add_argument("--showcase-url", default=None)
    parser.add_argument("--session-name", default=None)
    parser.add_argument("--source-chats", default=None, help="Comma-separated usernames, titles, or chat ids")
    parser.add_argument("--phone", default=None)
    parser.add_argument("--include-outgoing", action="store_true")
    parser.add_argument("--use-llm", action="store_true")
    parser.add_argument("--llm-model", default=None)
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--list-dialogs", action="store_true")
    parser.add_argument("--dialogs-limit", type=int, default=100)
    return parser.parse_args()


def build_config(args: argparse.Namespace) -> ListenerConfig:
    load_dotenv(ROOT / ".env", ROOT.parent / ".env")

    api_id_raw = os.environ.get("TG_API_ID")
    api_hash = os.environ.get("TG_API_HASH")
    if not api_id_raw or not api_hash:
        raise ValueError("TG_API_ID and TG_API_HASH must be set in python_version/.env or the environment.")

    try:
        api_id = int(str(api_id_raw).strip())
    except ValueError as error:
        raise ValueError("TG_API_ID must be an integer.") from error

    session_name = args.session_name or os.environ.get("TG_SESSION_NAME") or "realtime_showcase"
    sessions_dir = ROOT / "sessions"
    sessions_dir.mkdir(parents=True, exist_ok=True)

    source_chats = split_csv(args.source_chats if args.source_chats is not None else os.environ.get("TG_SOURCE_CHATS"))

    return ListenerConfig(
        api_id=api_id,
        api_hash=api_hash.strip(),
        phone=(args.phone or os.environ.get("TG_PHONE") or "").strip() or None,
        showcase_url=(args.showcase_url or os.environ.get("TG_SHOWCASE_URL") or "http://localhost:3001/api/realtime-showcase/messages").strip(),
        session_path=sessions_dir / session_name,
        source_chats=source_chats,
        include_outgoing=args.include_outgoing or parse_bool(os.environ.get("TG_INCLUDE_OUTGOING"), default=False),
        use_llm=args.use_llm or parse_bool(os.environ.get("TG_USE_LLM"), default=False),
        llm_model=(args.llm_model or os.environ.get("TG_LLM_MODEL") or "gemini-2.5-flash").strip(),
        validate_only=args.validate_only,
        list_dialogs=args.list_dialogs,
        dialogs_limit=args.dialogs_limit,
    )


def build_headers() -> dict[str, str]:
    return {
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json",
    }


def post_to_showcase(showcase_url: str, payload: dict[str, object]) -> dict[str, object]:
    request = urllib.request.Request(
        showcase_url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=build_headers(),
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Showcase HTTP {error.code}: {details}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Unable to reach showcase endpoint: {error.reason}") from error


def normalize_filter_values(source_chats: list[str]) -> set[str]:
    normalized: set[str] = set()
    for value in source_chats:
        stripped = value.strip()
        if not stripped:
            continue
        normalized.add(stripped.lower())
        normalized.add(stripped.lower().lstrip("@"))
    return normalized


async def event_matches_filters(event, source_filters: set[str]) -> bool:
    if not source_filters:
        return True

    chat = await event.get_chat()
    candidates = {
        str(event.chat_id or "").lower(),
        str(abs(event.chat_id or 0)).lower(),
        str(getattr(chat, "id", "")).lower(),
        str(abs(getattr(chat, "id", 0))).lower(),
        str(getattr(chat, "username", "")).lower(),
        str(getattr(chat, "title", "")).lower(),
        str(get_display_name(chat) if chat else "").lower(),
    }
    candidates = {candidate.lstrip("@") for candidate in candidates if candidate}
    return bool(candidates & source_filters)


async def build_message_payload(event) -> dict[str, object] | None:
    raw_text = (event.raw_text or "").strip()
    if not raw_text:
        return None

    sender = await event.get_sender()
    chat = await event.get_chat()

    sender_name = ""
    if sender:
        sender_name = get_display_name(sender) or ""
    if not sender_name and chat:
        sender_name = getattr(chat, "title", "") or get_display_name(chat) or ""

    message_date = event.message.date.isoformat() if getattr(event.message, "date", None) else None
    chat_title = None
    if chat:
        chat_title = getattr(chat, "title", None) or get_display_name(chat) or None

    return {
        "message": {
            "id": event.message.id,
            "date": message_date,
            "from": sender_name or "Telegram",
            "from_id": getattr(sender, "id", None),
            "chat_id": event.chat_id,
            "chat_title": chat_title,
            "chat_username": getattr(chat, "username", None),
            "text": raw_text,
        }
    }


async def list_dialogs(client: TelegramClient, limit: int) -> None:
    print("Available dialogs:")
    print("id\tusername\ttitle")
    async for dialog in client.iter_dialogs(limit=limit):
        entity = dialog.entity
        username = getattr(entity, "username", "") or ""
        title = dialog.name or get_display_name(entity)
        print(f"{dialog.id}\t@{username if username else ''}\t{title}")


async def run_listener(config: ListenerConfig) -> None:
    source_filters = normalize_filter_values(config.source_chats)
    client = TelegramClient(str(config.session_path), config.api_id, config.api_hash)
    phone_source = config.phone or (lambda: input("Telegram phone (+7707...): ").strip())

    await client.start(phone=phone_source)

    if config.list_dialogs:
        await list_dialogs(client, config.dialogs_limit)
        await client.disconnect()
        return

    if config.validate_only:
        me = await client.get_me()
        display = get_display_name(me) if me else "Unknown"
        print(json.dumps(
            {
                "status": "ok",
                "account": display,
                "showcase_url": config.showcase_url,
                "session_path": str(config.session_path),
                "source_chats": config.source_chats,
                "include_outgoing": config.include_outgoing,
                "use_llm": config.use_llm,
                "llm_model": config.llm_model,
            },
            ensure_ascii=False,
            indent=2,
        ))
        await client.disconnect()
        return

    print(f"Telegram listener connected. Session: {config.session_path}")
    print(f"Forwarding messages to: {config.showcase_url}")
    if config.source_chats:
        print(f"Listening only to chats: {', '.join(config.source_chats)}")
    else:
        print("Listening to all accessible chats.")

    @client.on(events.NewMessage())
    async def handler(event) -> None:
        if event.out and not config.include_outgoing:
            return
        if not await event_matches_filters(event, source_filters):
            return

        payload = await build_message_payload(event)
        if not payload:
            return

        if config.use_llm:
            payload["useLlm"] = True
            payload["llmModel"] = config.llm_model

        try:
            snapshot = await asyncio.to_thread(post_to_showcase, config.showcase_url, payload)
            chat_label = payload["message"].get("chat_title") or payload["message"].get("chat_username") or payload["message"].get("chat_id")
            print(
                f"[forwarded] chat={chat_label} sender={payload['message'].get('from')} "
                f"session_messages={snapshot.get('totals', {}).get('messages', 0)} "
                f"session_offers={snapshot.get('totals', {}).get('offers', 0)}"
            )
        except Exception as error:  # noqa: BLE001
            print(f"[error] {error}", file=sys.stderr)

    await client.disconnected


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    args = parse_args()
    config = build_config(args)
    asyncio.run(run_listener(config))


if __name__ == "__main__":
    main()
