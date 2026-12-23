"""Delivery day sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import PostiConfigEntry, PostiCoordinator
from .entity import PostiEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class PostiSensorDescription(SensorEntityDescription):
    """Describe a delivery day sensor."""

    value_fn: Callable[[date], date | int]
    show_dates: bool = False


SENSORS: tuple[PostiSensorDescription, ...] = (
    PostiSensorDescription(
        key="next_delivery",
        icon="mdi:mailbox",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda day: day,
        show_dates=True,
    ),
    PostiSensorDescription(
        key="days_until_delivery",
        icon="mdi:calendar-clock",
        native_unit_of_measurement=UnitOfTime.DAYS,
        value_fn=lambda day: (day - dt_util.now().date()).days,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PostiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    async_add_entities(
        PostiSensor(entry.runtime_data, description) for description in SENSORS
    )


class PostiSensor(PostiEntity, SensorEntity):
    """A value counted from the next delivery day."""

    entity_description: PostiSensorDescription

    def __init__(
        self, coordinator: PostiCoordinator, description: PostiSensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> date | int | None:
        """Return the value, or None when no delivery day is known."""
        upcoming = self.coordinator.upcoming
        return self.entity_description.value_fn(upcoming[0]) if upcoming else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return every known delivery day."""
        if not self.entity_description.show_dates:
            return None
        return {
            "delivery_dates": [day.isoformat() for day in self.coordinator.upcoming]
        }
