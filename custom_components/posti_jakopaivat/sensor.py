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
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.entity_platform import (
    AddConfigEntryEntitiesCallback,
    async_get_current_platform,
)
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .const import (
    ATTR_NAME,
    ATTR_PARCELS,
    ATTR_TRACKING_CODE,
    ATTRIBUTION,
    SERVICE_TRACK_PARCEL,
    SERVICE_UNTRACK_PARCEL,
)
from .coordinator import PostiConfigEntry, PostiCoordinator
from .entity import PostiEntity, device_info
from .parcels import FINISHED, ParcelCoordinator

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
        PostiSensor(entry.runtime_data.delivery, description) for description in SENSORS
    )
    if entry.runtime_data.parcels is None:
        return
    async_add_entities([PostiParcelsSensor(entry.runtime_data.parcels, entry)])
    platform = async_get_current_platform()
    platform.async_register_entity_service(
        SERVICE_TRACK_PARCEL,
        {
            vol.Required(ATTR_TRACKING_CODE): cv.string,
            vol.Optional(ATTR_NAME): cv.string,
        },
        "async_track_parcel",
    )
    platform.async_register_entity_service(
        SERVICE_UNTRACK_PARCEL,
        {vol.Required(ATTR_TRACKING_CODE): cv.string},
        "async_untrack_parcel",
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


class PostiParcelsSensor(CoordinatorEntity[ParcelCoordinator], SensorEntity):
    """The number of parcels on their way, with the tracked parcels."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True
    _attr_icon = "mdi:package-variant-closed"
    _attr_translation_key = ATTR_PARCELS
    _unrecorded_attributes = frozenset({ATTR_PARCELS})

    def __init__(self, coordinator: ParcelCoordinator, entry: PostiConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{ATTR_PARCELS}"
        self._attr_device_info = device_info(entry)

    @property
    def available(self) -> bool:
        """Stay available: the list itself is kept here, not at Posti."""
        return True

    @property
    def native_value(self) -> int:
        """Return the number of parcels that have not arrived."""
        return sum(p["status"] not in FINISHED for p in self.coordinator.data.values())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the parcels, and whether their latest fetch succeeded."""
        return {
            ATTR_PARCELS: self.coordinator.as_list(),
            "update_ok": self.coordinator.last_update_success,
        }

    async def async_track_parcel(
        self, tracking_code: str, name: str | None = None
    ) -> None:
        """Start to track a parcel."""
        await self.coordinator.async_track(tracking_code, name)

    async def async_untrack_parcel(self, tracking_code: str) -> None:
        """Stop tracking a parcel."""
        await self.coordinator.async_untrack(tracking_code)
