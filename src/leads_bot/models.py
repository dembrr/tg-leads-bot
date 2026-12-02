from dataclasses import dataclass
from datetime import datetime


HEADERS = ["created_at", "user_id", "username", "name", "phone", "service", "comment"]


@dataclass(frozen=True)
class Lead:
    created_at: datetime
    user_id: int
    username: str | None
    name: str
    phone: str
    service: str
    comment: str

    def as_row(self) -> list[str]:
        return [
            self.created_at.isoformat(timespec="seconds"),
            str(self.user_id),
            self.username or "",
            self.name,
            self.phone,
            self.service,
            self.comment,
        ]
