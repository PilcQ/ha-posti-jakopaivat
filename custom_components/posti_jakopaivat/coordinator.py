"""Data update coordinator for the Postin jakopäivät integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import PostiApi, PostiError
from .const import CONF_POSTAL_CODE, DOMAIN, UPDATE_INTERVAL
from .parcels import ParcelCoordinator

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1

type PostiConfigEntry = ConfigEntry[PostiData]


@dataclass(slots=True)
class PostiData:
    """Runtime data of a config entry."""

    delivery: PostiCoordinator
    parcels: ParcelCoordinator | None = None


def delivery_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Return the storage of the latest delivery dates of one entry."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.delivery", private=True)


class PostiCoordinator(DataUpdateCoordinator[list[date]]):
    """Fetch the delivery dates of one postal code."""

    config_entry: PostiConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: PostiConfigEntry, api: PostiApi
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.api = api
        self._store = delivery_store(hass, entry.entry_id)
        self._saved: dict[str, Any] | None = None

    @property
    def upcoming(self) -> list[date]:
        """Return the known delivery dates from today on."""
        today = dt_util.now().date()
        return [day for day in self.data or [] if day >= today]

    async def async_load(self) -> bool:
        """Take the saved dates into use, if they still tell about coming days."""
        self._saved = await self._store.async_load()
        try:
            if self._saved["postal_code"] != self.config_entry.data[CONF_POSTAL_CODE]:
                return False
            self.data = [date.fromisoformat(day) for day in self._saved["dates"]]
        except (KeyError, TypeError, ValueError):
            # Nothing saved yet, or the file is damaged.
            return False
        return bool(self.upcoming)

    async def _async_update_data(self) -> list[date]:
        """Fetch the delivery dates, and save them when they have changed."""
        postal_code = self.config_entry.data[CONF_POSTAL_CODE]
        try:
            dates = await self.api.async_get_delivery_dates(postal_code)
        except PostiError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        saved = {
            "postal_code": postal_code,
            "dates": [day.isoformat() for day in dates],
        }
        if saved != self._saved:
            await self._store.async_save(saved)
            self._saved = saved
        return dates
