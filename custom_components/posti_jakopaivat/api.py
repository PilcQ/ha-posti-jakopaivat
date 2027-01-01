"""Client for Posti's mail delivery day search."""

from __future__ import annotations

import asyncio
from datetime import date
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.util.json import json_loads

from .const import API_TIMEOUT, API_URL


class PostiError(Exception):
    """The delivery days could not be fetched."""


class PostiApi:
    """Small async client for the delivery day search."""

    def __init__(self, hass: HomeAssistant, session: aiohttp.ClientSession) -> None:
        """Initialize the client."""
        self._hass = hass
        self._session = session

    async def async_get_delivery_dates(self, postal_code: str) -> list[date]:
        """Return the coming delivery dates, or an empty list if there are none."""
        # Error texts must not contain the postal code: they end up in the logs.
        try:
            # Leaving the block frees the connection, also after an error.
            async with (
                asyncio.timeout(API_TIMEOUT),
                self._session.get(API_URL, params={"q": postal_code}) as response,
            ):
                if response.status >= 400:
                    raise PostiError(f"HTTP {response.status}")
                # An empty result comes without a content type.
                raw = await response.read()
            # Parsed outside the event loop.
            data = (
                await self._hass.async_add_executor_job(json_loads, raw)
                if raw.strip()
                else None
            )
        except TimeoutError as err:
            raise PostiError("Timeout") from err
        except (aiohttp.ClientError, ValueError) as err:
            raise PostiError(type(err).__name__) from err
        return parse_delivery_dates(data, postal_code)


def parse_delivery_dates(data: Any, postal_code: str) -> list[date]:
    """Return the sorted, unique delivery dates of one postal code."""
    if not isinstance(data, list):
        raise PostiError("Unexpected response")
    dates: set[date] = set()
    for item in data:
        if not isinstance(item, dict):
            raise PostiError("Unexpected response")
        if item.get("postalCode") != postal_code:
            continue
        values = item.get("deliveryDates")
        if not isinstance(values, list):
            raise PostiError("Unexpected response")
        try:
            dates.update(date.fromisoformat(value) for value in values)
        except (TypeError, ValueError) as err:
            raise PostiError("Unexpected date in the response") from err
    return sorted(dates)
