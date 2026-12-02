Demo project.

# tg-leads-bot

## What it does

In a private Telegram chat, `/start` asks for a name, a phone number, a service, and an optional comment. Users can share their own Telegram contact or type a number. Use `/skip` at the comment step or `/cancel` to end the form.

The bot saves each lead to the first worksheet in Google Sheets when both Sheets settings are present. Otherwise it writes to SQLite. After saving, it sends a plain-text summary to each configured admin.

The dialog (test run on a VPS, test phone number):

![dialog](docs/dialog.png)

After the service is picked the buttons are replaced with the choice. The admin gets a plain-text card:

![result](docs/result.png)

## Quick start locally

Use Python 3.12 or newer. Get a bot token from BotFather and enter it in `.env`. SQLite works with the example settings. If using Google Sheets locally, set `GOOGLE_CREDENTIALS` to the local path of the service account JSON.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
cp .env.example .env
```

After editing `.env`, export its settings and start polling.

```sh
set -a
. ./.env
set +a
python -m leads_bot
```

Open the bot in Telegram and send `/start`. Each admin should also start a chat with the bot so it can send them notifications.

## Deploy on a VPS

```sh
git clone https://github.com/dembrr/tg-leads-bot.git
cd tg-leads-bot
cp .env.example .env
mkdir -p secrets
```

Set `BOT_TOKEN` and optionally `ADMIN_IDS` in `.env`. For Google Sheets, put the service account JSON at `secrets/service_account.json`, share the spreadsheet with the service account email as an editor, and set `SHEET_ID` in `.env`.

SQLite data lives in the named volume `leads-data`, so it survives rebuilds and needs no permission setup. For Google Sheets, give the container user read access to the key:

```sh
bot_uid=$(docker compose run --rm --build --no-deps --entrypoint id bot -u)
sudo chown "$bot_uid" secrets secrets/service_account.json
sudo chmod 700 secrets
sudo chmod 600 secrets/service_account.json
```

```sh
docker compose up -d --build
docker compose logs -f
```

## Configuration

| Variable | Value |
| --- | --- |
| `BOT_TOKEN` | Required bot token from BotFather. |
| `ADMIN_IDS` | Optional comma-separated Telegram user IDs. Empty disables notifications. |
| `SERVICES` | Semicolon-separated service names. Defaults to `Консультация;Разработка бота;Автоматизация таблиц;Другое`. |
| `SHEET_ID` | Google spreadsheet ID. Requires `GOOGLE_CREDENTIALS` to enable Sheets. |
| `GOOGLE_CREDENTIALS` | Path to the service account JSON. The Compose example uses `/app/secrets/service_account.json`. |
| `SQLITE_PATH` | SQLite file path. Defaults to `data/leads.db` (in Docker: the `leads-data` volume). Copy it out with `docker compose cp bot:/app/data/leads.db .` |

## Security notes

- Keep the bot token only in `.env`. Git ignores `.env` and `secrets/`.
- Compose mounts the `secrets/` directory read-only.
- Google Sheets uses RAW writes, so formulas entered by users are stored as text.
- The container runs as the non-root user `bot`.

## Tests

```sh
python -m pip install -e '.[dev]'
python -m pytest -q
```

The tests run without network access or a Telegram account.

## По-русски

Это демо Telegram-бота для сбора заявок. Бот спрашивает имя и телефон, предлагает выбрать услугу и оставить комментарий. Номер можно ввести вручную или отправить свой контакт. Заявки сохраняются в Google Таблицы или SQLite. После сохранения бот отправляет уведомление каждому указанному администратору.
