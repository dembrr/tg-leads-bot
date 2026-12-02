import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


DEFAULT_SERVICES = "Консультация;Разработка бота;Автоматизация таблиц;Другое"


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: tuple[int, ...]
    services: tuple[str, ...]
    sheet_id: str | None
    google_credentials: Path | None
    sqlite_path: Path


def load_config(env: Mapping[str, str] = os.environ) -> Config:
    bot_token = env.get("BOT_TOKEN", "").strip()
    if not bot_token:
        raise SystemExit("BOT_TOKEN is not set")

    try:
        admin_ids = tuple(
            int(value)
            for value in env.get("ADMIN_IDS", "").split(",")
            if value.strip()
        )
    except ValueError:
        raise SystemExit("ADMIN_IDS must contain comma-separated integers") from None

    services = tuple(
        service.strip()
        for service in env.get("SERVICES", DEFAULT_SERVICES).split(";")
        if service.strip()
    )
    credentials = env.get("GOOGLE_CREDENTIALS", "").strip()
    return Config(
        bot_token=bot_token,
        admin_ids=admin_ids,
        services=services,
        sheet_id=env.get("SHEET_ID", "").strip() or None,
        google_credentials=Path(credentials) if credentials else None,
        sqlite_path=Path(env.get("SQLITE_PATH", "").strip() or "data/leads.db"),
    )
