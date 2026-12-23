"""Delivery today and tomorrow binary sensors."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import PostiConfigEntry, PostiCoordinator
from .entity import PostiEntity

PARALLEL_UPDATES = 0

# Entity key and the number of days from today.
BINARY_SENSORS = (("delivery_today", 0), ("delivery_tomorrow", 1))


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PostiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    async_add_entities(
        PostiBinarySensor(entry.runtime_data.delivery, key, offset)
        for key, offset in BINARY_SENSORS
    )


class PostiBinarySensor(PostiEntity, BinarySensorEntity):
    """On when mail is delivered on the day."""

    _attr_icon = "mdi:mailbox-up"

    def __init__(self, coordinator: PostiCoordinator, key: str, offset: int) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, key)
        self._offset = timedelta(days=offset)

    @property
    def is_on(self) -> bool | None:
        """Return true on a delivery day, None when the schedule is not known."""
        day = dt_util.now().date() + self._offset
        dates = self.coordinator.data
        if not dates or day > dates[-1]:
            return None
        return day in dates
