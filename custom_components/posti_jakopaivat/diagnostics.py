"""Diagnostics for the Postin jakopäivät integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import PostiConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: PostiConfigEntry
) -> dict[str, Any]:
    """Return diagnostics without the postal code, which shows where the user lives."""
    coordinator = entry.runtime_data
    error = coordinator.last_exception
    return {
        "last_update_success": coordinator.last_update_success,
        "last_exception": type(error).__name__ if error else None,
        "delivery_dates": [day.isoformat() for day in coordinator.data or []],
        "upcoming": len(coordinator.upcoming),
    }
