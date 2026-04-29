# Telegram Realtime Setup

## What is already configured

- `TG_API_ID` and `TG_API_HASH` are saved in `python_version/.env`
- the listener forwards new messages into:
  - `http://localhost:3001/api/realtime-showcase/messages`

## What you still need to fill

In `python_version/.env` set:

```env
TG_PHONE=+7XXXXXXXXXX
```

Optional filters:

```env
TG_SOURCE_CHATS=@logistics_group,@cargo_channel,-1001234567890
TG_USE_LLM=false
TG_INCLUDE_OUTGOING=false
```

If `TG_SOURCE_CHATS` is empty, the listener will watch all accessible chats.

## Useful commands

Start backend:

```powershell
cd C:\Users\user\Desktop\Telegram_parser\new\cargo\server
npm run dev
```

Start frontend:

```powershell
cd C:\Users\user\Desktop\Telegram_parser\new\cargo
npm run dev
```

List your Telegram dialogs so you can choose source chats:

```powershell
cd C:\Users\user\Desktop\Telegram_parser
& '.\.python\python.exe' '.\python_version\telegram_listener.py' --list-dialogs
```

Validate Telegram login and config without starting the live listener:

```powershell
cd C:\Users\user\Desktop\Telegram_parser
& '.\.python\python.exe' '.\python_version\telegram_listener.py' --validate-only
```

Start the realtime Telegram listener:

```powershell
cd C:\Users\user\Desktop\Telegram_parser
& '.\.python\python.exe' '.\python_version\telegram_listener.py'
```

## First run

On first launch Telegram will ask for:

1. phone number, if `TG_PHONE` is empty
2. login code sent by Telegram
3. 2FA password, only if it is enabled on the account

After that a session file will be created in `python_version/sessions/` and next launches will not require re-login.
