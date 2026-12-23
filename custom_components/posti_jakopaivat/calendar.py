"""Delivery day calendar."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import PostiConfigEntry, PostiCoordinator
from .entity import PostiEntity

PARALLEL_UPDATES = 0

SUMMARIES = {"fi": "Postin jakopäivä", "sv": "Postutdelning"}
DEFAULT_SUMMARY = "Mail delivery"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PostiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the calendar."""
    async_add_entities([PostiCalendar(entry.runtime_data.delivery)])


class PostiCalendar(PostiEntity, CalendarEntity):
    """An all-day event for each delivery day."""

    _attr_icon = "mdi:mailbox"

    def __init__(self, coordinator: PostiCoordinator) -> None:
        """Initialize the calendar."""
        super().__init__(coordinator, "delivery_days")

    def _event(self, day: date) -> CalendarEvent:
        language = (self.hass.config.language or "")[:2]
        return CalendarEvent(
            start=day,
            end=day + timedelta(days=1),
            summary=SUMMARIES.get(language, DEFAULT_SUMMARY),
        )

    @property
    def event(self) -> CalendarEvent | None:
        """Return today's or the next delivery day."""
        upcoming = self.coordinator.upcoming
        return self._event(upcoming[0]) if upcoming else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the delivery days within a range."""
        return [
            self._event(day)
            for day in self.coordinator.data or []
            if dt_util.start_of_local_day(day) < end_date
            and dt_util.start_of_local_day(day + timedelta(days=1)) > start_date
        ]
