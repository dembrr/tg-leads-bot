import asyncio
import logging
import sqlite3
from contextlib import closing
from pathlib import Path
from threading import Lock
from typing import Protocol

import gspread
from gspread import Worksheet

from leads_bot.config import Config
from leads_bot.models import HEADERS, Lead


class LeadStorage(Protocol):
    async def save(self, lead: Lead) -> None: ...


class SqliteStorage:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as connection, connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    username TEXT NOT NULL,
                    name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    service TEXT NOT NULL,
                    comment TEXT NOT NULL
                )
                """
            )

    async def save(self, lead: Lead) -> None:
        await asyncio.to_thread(self._insert, lead)

    def _insert(self, lead: Lead) -> None:
        with closing(sqlite3.connect(self._path)) as connection, connection:
            connection.execute(
                """
                INSERT INTO leads (created_at, user_id, username, name, phone, service, comment)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                lead.as_row(),
            )

    def all(self) -> list[tuple[int, str, int, str, str, str, str, str]]:
        with closing(sqlite3.connect(self._path)) as connection:
            return connection.execute("SELECT * FROM leads ORDER BY id").fetchall()


class SheetsStorage:
    def __init__(self, sheet_id: str, credentials: Path) -> None:
        self._sheet_id = sheet_id
        self._credentials = credentials
        self._worksheet: Worksheet | None = None
        self._lock = Lock()

    async def save(self, lead: Lead) -> None:
        await asyncio.to_thread(self._append, lead)

    def _append(self, lead: Lead) -> None:
        with self._lock:
            worksheet = self._worksheet
            if worksheet is None:
                client = gspread.service_account(filename=str(self._credentials))
                worksheet = client.open_by_key(self._sheet_id).sheet1
                if not worksheet.acell("A1").value:
                    worksheet.update([HEADERS], "A1:G1", raw=True)
                self._worksheet = worksheet
            worksheet.append_row(lead.as_row(), value_input_option="RAW")


def make_storage(cfg: Config) -> LeadStorage:
    if cfg.sheet_id and cfg.google_credentials:
        logging.info("Using Google Sheets storage")
        return SheetsStorage(cfg.sheet_id, cfg.google_credentials)
    logging.info("Using SQLite storage")
    return SqliteStorage(cfg.sqlite_path)
