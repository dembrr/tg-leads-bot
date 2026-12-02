import pytest

from leads_bot.config import load_config


def test_missing_bot_token() -> None:
    with pytest.raises(SystemExit, match="^BOT_TOKEN is not set$"):
        load_config({})


def test_parses_admin_ids() -> None:
    cfg = load_config({"BOT_TOKEN": "123:abc", "ADMIN_IDS": "1, 2"})

    assert cfg.admin_ids == (1, 2)


def test_parses_services() -> None:
    cfg = load_config({"BOT_TOKEN": "123:abc", "SERVICES": "Консультация; Другое"})

    assert cfg.services == ("Консультация", "Другое")
