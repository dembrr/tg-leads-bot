from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import gspread
import pytest

from leads_bot.config import load_config
from leads_bot.models import HEADERS, Lead
from leads_bot.storage import SheetsStorage, SqliteStorage, make_storage


@pytest.fixture
def lead() -> Lead:
    return Lead(
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        user_id=1,
        username="demo",
        name='=HYPERLINK("x")',
        phone="+79991234567",
        service="Консультация",
        comment="",
    )


async def test_sqlite_saves_leads_in_order(tmp_path: Path, lead: Lead) -> None:
    storage = SqliteStorage(tmp_path / "data" / "leads.db")
    second = replace(lead, user_id=2, name="Анна", username=None)

    await storage.save(lead)
    await storage.save(second)

    assert storage.all() == [
        (1, "2026-01-01T00:00:00+00:00", 1, "demo", '=HYPERLINK("x")', "+79991234567", "Консультация", ""),
        (2, "2026-01-01T00:00:00+00:00", 2, "", "Анна", "+79991234567", "Консультация", ""),
    ]


@pytest.mark.parametrize(
    "sheet_env",
    [{}, {"SHEET_ID": "demo-sheet"}, {"GOOGLE_CREDENTIALS": "demo.json"}],
)
def test_make_storage_uses_sqlite_without_both_sheet_variables(
    tmp_path: Path, sheet_env: dict[str, str]
) -> None:
    cfg = load_config(
        {"BOT_TOKEN": "123:abc", "SQLITE_PATH": str(tmp_path / "leads.db"), **sheet_env}
    )

    assert isinstance(make_storage(cfg), SqliteStorage)


async def test_sheets_opens_lazily_and_appends_raw(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, lead: Lead
) -> None:
    account = Mock()
    sheet = account.return_value.open_by_key.return_value.sheet1
    sheet.acell.return_value.value = ""
    monkeypatch.setattr(gspread, "service_account", account)
    credentials = tmp_path / "demo.json"
    storage = SheetsStorage("demo-sheet", credentials)

    account.assert_not_called()
    await storage.save(lead)
    await storage.save(lead)

    account.assert_called_once_with(filename=str(credentials))
    account.return_value.open_by_key.assert_called_once_with("demo-sheet")
    sheet.acell.assert_called_once_with("A1")
    sheet.update.assert_called_once_with([HEADERS], "A1:G1", raw=True)
    assert sheet.append_row.call_count == 2
    sheet.append_row.assert_called_with(lead.as_row(), value_input_option="RAW")
