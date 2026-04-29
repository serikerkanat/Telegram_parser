# Python Version

Отдельная Python-реализация того же rule-based baseline, не затрагивающая JS-версию проекта.

## Запуск

Используется локальный portable Python из корня проекта:

```powershell
& 'C:\Users\user\Desktop\Telegram_parser\.python\python.exe' python_version\main.py --input result.json --out-dir python_version\output
```

Для ограниченного прогона:

```powershell
& 'C:\Users\user\Desktop\Telegram_parser\.python\python.exe' python_version\main.py --input result.json --out-dir python_version\output --limit 200
```

## LLM fallback через Gemini

По умолчанию fallback выключен. Он вызывается только для записей со статусом `needs_review`.

Python-версия автоматически подхватывает ключ из:

- `python_version/.env`
- или корневого `.env`

Пример запуска с Gemini:

```powershell
& 'C:\Users\user\Desktop\Telegram_parser\.python\python.exe' python_version\main.py --input result.json --out-dir python_version\output_gemini --use-llm --llm-model gemini-2.5-flash --llm-max-items 200
```

`--llm-max-items` ограничивает число LLM-вызовов за один прогон, чтобы не получить неожиданно дорогую обработку всей очереди `needs_review`.

## Тесты

```powershell
& 'C:\Users\user\Desktop\Telegram_parser\.python\python.exe' python_version\tests\pipeline_test.py
```

## Выходные файлы

- `python_version/output/result.json`
- `python_version/output/clean.json`
- `python_version/output/needs_review.json`
- `python_version/output/rejected.json`
- `python_version/output/review_cases.json`
- `python_version/output/offers.csv`

CSV сохраняется в `UTF-8 BOM`, чтобы Excel корректно показывал кириллицу, а `phone` и `source_message_id` пишутся как текст.
