"""Base entity for the Postin jakopäivät integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, CONF_POSTAL_CODE, DOMAIN
from .coordinator import PostiCoordinator


class PostiEntity(CoordinatorEntity[PostiCoordinator]):
    """Common entity for delivery days."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(self, coordinator: PostiCoordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        # Built from the entry, not the postal code, so a changed postal code
        # keeps the entities.
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            entry_type=DeviceEntryType.SERVICE,
            manufacturer="Posti",
            name=f"Posti {entry.data[CONF_POSTAL_CODE]}",
            configuration_url="https://posti.fi/deliverydays",
        )

    @property
    def available(self) -> bool:
        """Stay available through an outage while the fetched schedule still holds."""
        return super().available or bool(self.coordinator.upcoming)
