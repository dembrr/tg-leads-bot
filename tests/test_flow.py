from datetime import UTC, datetime, timedelta, timezone

from leads_bot.bot import build_lead
from leads_bot.models import Lead


def test_build_lead_uses_form_and_telegram_user_data() -> None:
    now = datetime(2026, 1, 1, 12, tzinfo=timezone(timedelta(hours=3)))
    data = {
        "name": "Анна",
        "phone": "+79991234567",
        "service": "Консультация",
        "comment": "Перезвоните вечером",
    }

    assert build_lead(data, user_id=1, username="demo", now=now) == Lead(
        created_at=datetime(2026, 1, 1, 9, tzinfo=UTC),
        user_id=1,
        username="demo",
        name="Анна",
        phone="+79991234567",
        service="Консультация",
        comment="Перезвоните вечером",
    )
    assert build_lead(data, user_id=1, username=None, now=now).created_at.tzinfo is UTC


def test_build_lead_with_skipped_comment() -> None:
    now = datetime(2026, 1, 1, microsecond=123456, tzinfo=UTC)
    data = {"name": "Анна", "phone": "+79991234567", "service": "Консультация", "comment": ""}

    assert build_lead(data, user_id=1, username=None, now=now).as_row() == [
        "2026-01-01T00:00:00+00:00",
        "1",
        "",
        "Анна",
        "+79991234567",
        "Консультация",
        "",
    ]
