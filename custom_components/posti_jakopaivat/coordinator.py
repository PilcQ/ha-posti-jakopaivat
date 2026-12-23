"""Data update coordinator for the Postin jakopäivät integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import PostiApi, PostiError
from .const import CONF_POSTAL_CODE, DOMAIN, UPDATE_INTERVAL
from .parcels import ParcelCoordinator

_LOGGER = logging.getLogger(__name__)

type PostiConfigEntry = ConfigEntry[PostiData]


@dataclass(slots=True)
class PostiData:
    """Runtime data of a config entry."""

    delivery: PostiCoordinator
    parcels: ParcelCoordinator | None = None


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

    @property
    def upcoming(self) -> list[date]:
        """Return the known delivery dates from today on."""
        today = dt_util.now().date()
        return [day for day in self.data or [] if day >= today]

    async def _async_update_data(self) -> list[date]:
        """Fetch the delivery dates."""
        try:
            return await self.api.async_get_delivery_dates(
                self.config_entry.data[CONF_POSTAL_CODE]
            )
        except PostiError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
