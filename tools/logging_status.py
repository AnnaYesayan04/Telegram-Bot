from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class EventLog:
    events: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def add(self, message: str) -> None:
        self.events.append(f"{datetime.now().strftime('%H:%M:%S')} {message}")
        self.events = self.events[-20:]

    def error(self, message: str) -> None:
        self.errors.append(f"{datetime.now().strftime('%H:%M:%S')} {message}")
        self.errors = self.errors[-10:]

    def render(self) -> str:
        events = "\n".join(self.events[-8:]) or "No events yet."
        errors = "\n".join(self.errors[-5:]) or "No errors recorded."
        return f"Recent events:\n{events}\n\nRecent errors:\n{errors}"
