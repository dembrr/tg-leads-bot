import pytest

from leads_bot.validation import clean_text, normalize_phone


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("+7 (999) 123-45-67", "+79991234567"),
        ("89991234567", "+79991234567"),
        ("+66 81 234 5678", "+66812345678"),
        ("123", None),
        ("abc", None),
    ],
)
def test_normalize_phone(raw: str, expected: str | None) -> None:
    assert normalize_phone(raw) == expected


def test_clean_text_collapses_whitespace() -> None:
    assert clean_text("  Первая\n\t вторая  ", 64) == "Первая вторая"


def test_clean_text_returns_none_for_empty_input() -> None:
    assert clean_text(" \n\t ", 64) is None


def test_clean_text_truncates() -> None:
    assert clean_text("  Пример  ", 3) == "При"
