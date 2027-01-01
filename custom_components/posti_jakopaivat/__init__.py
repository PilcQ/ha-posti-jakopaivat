"""The Postin jakopäivät integration."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .api import PostiApi
from .const import ATTR_PARCELS, CARD_FILE, CARD_URL, CONF_TRACK_PARCELS, DOMAIN
from .coordinator import (
    PostiConfigEntry,
    PostiCoordinator,
    PostiData,
    delivery_store,
)
from .parcels import ParcelApi, ParcelCoordinator, parcel_store

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.CALENDAR, Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the bundled dashboard card and load it on every dashboard."""
    card_path = Path(__file__).parent / "www" / CARD_FILE
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(card_path), cache_headers=False)]
    )
    if "frontend" in hass.config.components:
        integration = await async_get_integration(hass, DOMAIN)
        # The version query makes browsers load the new card after an update.
        add_extra_js_url(hass, f"{CARD_URL}?v={integration.version or 'dev'}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PostiConfigEntry) -> bool:
    """Set up a postal code from a config entry."""
    session = async_get_clientsession(hass)
    coordinator = PostiCoordinator(hass, entry, PostiApi(hass, session))
    # With saved dates the start does not wait for Posti, or need it at all.
    has_saved_dates = await coordinator.async_load()
    if not has_saved_dates:
        await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = PostiData(coordinator)

    if entry.options.get(CONF_TRACK_PARCELS):
        parcels = ParcelCoordinator(hass, entry, ParcelApi(hass, session))
        await parcels.async_load()
        entry.runtime_data.parcels = parcels
    else:
        registry = er.async_get(hass)
        if entity_id := registry.async_get_entity_id(
            Platform.SENSOR, DOMAIN, f"{entry.entry_id}_{ATTR_PARCELS}"
        ):
            registry.async_remove(entity_id)

    @callback
    def _midnight(now: datetime) -> None:
        """Move on to the new day from the known dates, without a request."""
        coordinator.async_update_listeners()

    entry.async_on_unload(
        async_track_time_change(hass, _midnight, hour=0, minute=0, second=1)
    )
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if has_saved_dates:
        entry.async_create_background_task(
            hass, coordinator.async_refresh(), f"{DOMAIN} first refresh"
        )
    if parcels := entry.runtime_data.parcels:
        # In the background: the saved parcels show at once, and a slow or failing
        # search holds up neither the start nor the delivery days.
        entry.async_create_background_task(
            hass, parcels.async_refresh(), f"{DOMAIN} first parcel refresh"
        )
    return True


async def _async_update_listener(hass: HomeAssistant, entry: PostiConfigEntry) -> None:
    """Reload when the postal code or the options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_remove_entry(hass: HomeAssistant, entry: PostiConfigEntry) -> None:
    """Delete the saved dates and parcels with the entry."""
    await delivery_store(hass, entry.entry_id).async_remove()
    await parcel_store(hass, entry.entry_id).async_remove()


async def async_unload_entry(hass: HomeAssistant, entry: PostiConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
