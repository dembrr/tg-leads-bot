from string import digits


NAME_LIMIT = 64
COMMENT_LIMIT = 500


def normalize_phone(raw: str) -> str | None:
    number = "".join(char for char in raw if char in digits)
    if not 10 <= len(number) <= 15:
        return None
    if len(number) == 11 and number.startswith("8") and not raw.lstrip().startswith("+"):
        number = "7" + number[1:]
    return "+" + number


def clean_text(raw: str, max_len: int) -> str | None:
    return " ".join(raw.split())[:max_len] or None
