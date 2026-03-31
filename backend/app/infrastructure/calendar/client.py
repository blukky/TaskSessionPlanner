from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any


@dataclass
class CalendarEvent:
    event_id: str
    title: str
    description: str
    participants: list[str]
    start_at: datetime
    end_at: datetime
    location: str | None


class InMemoryCalendarAdapter:
    def __init__(self) -> None:
        self._events: list[CalendarEvent] = []
        self._counter = 1

    def find_slots(
        self,
        participants: list[str],
        duration_minutes: int,
        date_from: datetime,
        date_to: datetime,
    ) -> list[dict[str, Any]]:
        slots: list[dict[str, Any]] = []
        current = date_from
        while current + timedelta(minutes=duration_minutes) <= date_to and len(slots) < 5:
            end = current + timedelta(minutes=duration_minutes)
            slots.append(
                {
                    "start_at": current.isoformat(),
                    "end_at": end.isoformat(),
                    "participants": participants,
                }
            )
            current += timedelta(hours=4)
        return slots

    def create_event(
        self,
        title: str,
        description: str,
        participants: list[str],
        start_at: datetime,
        end_at: datetime,
        location: str | None,
    ) -> dict[str, Any]:
        event_id = f"evt-{self._counter}"
        self._counter += 1
        event = CalendarEvent(
            event_id=event_id,
            title=title,
            description=description,
            participants=participants,
            start_at=start_at,
            end_at=end_at,
            location=location,
        )
        self._events.append(event)
        return {"event_id": event_id, "start_at": start_at.isoformat(), "end_at": end_at.isoformat()}
