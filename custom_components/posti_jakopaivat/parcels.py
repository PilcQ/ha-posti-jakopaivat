"""Optional parcel tracking with the search behind Posti's own tracking page."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
import logging
import re
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.json import json_loads

from .const import (
    API_TIMEOUT,
    DOMAIN,
    MAX_PARCELS,
    PARCEL_KEEP_FINISHED,
    PARCEL_PAGE_URL,
    PARCEL_SEARCH_URL,
    PARCEL_TOKEN_URL,
    PARCEL_UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1
UNKNOWN = "unknown"
# Phases after which Posti has nothing more to tell.
FINISHED = frozenset({"delivered", "returned"})

# Posti does not document its phases. One that is missing here is "unknown", and
# Posti's own description of the latest event still tells where the parcel is.
STATUSES = {
    "ORDER_RECEIVED": "registered",
    "WAITING": "registered",
    "RECEIVED": "in_transit",
    "IN_TRANSPORT": "in_transit",
    "IN_DELIVERY": "out_for_delivery",
    "READY_FOR_PICKUP": "ready_for_pickup",
    "DELIVERED": "delivered",
    "RETURN_DELIVERED": "returned",
}

# Only what is shown is asked for: no names, home addresses or pickup codes.
SEARCH_QUERY = """
query ($code: String!, $locale: String) {
  consumerSearchShipments(
    page: 1, pageSize: 1, type: PUBLIC_SHIPMENTS, searchTerms: [$code], locale: $locale
  ) {
    totalHits
    hits {
      status { main }
      pickupPoint { lastCollectionDate address { publicName streetAddress city } }
      events { city eventDescription timestamp }
    }
  }
}
""".strip()


# Answers that concern every parcel, not only the one that was asked for.
SERVICE_DOWN = frozenset({401, 403, 429, 502, 503, 504})


class ParcelError(Exception):
    """A parcel could not be looked up."""


class ParcelServiceError(ParcelError):
    """The parcel search itself does not answer or refuses."""


def normalize_code(value: str) -> str:
    """Return a tracking code in capitals, without spaces and separators."""
    return re.sub(r"[^A-Z0-9]", "", value.upper())


class ParcelApi:
    """Small async client for the public parcel search."""

    def __init__(self, hass: HomeAssistant, session: aiohttp.ClientSession) -> None:
        """Initialize the client."""
        self._hass = hass
        self._session = session

    async def _post(
        self, url: str, json: dict[str, Any], headers: dict[str, str]
    ) -> dict[str, Any]:
        # Error texts must not contain tracking codes: they end up in the logs.
        try:
            # Leaving the block frees the connection, also after an error.
            async with (
                asyncio.timeout(API_TIMEOUT),
                self._session.post(url, json=json, headers=headers) as response,
            ):
                if response.status in SERVICE_DOWN:
                    raise ParcelServiceError(f"HTTP {response.status}")
                if response.status >= 400:
                    raise ParcelError(f"HTTP {response.status}")
                raw = await response.read()
            # Parsed outside the event loop.
            data = (
                await self._hass.async_add_executor_job(json_loads, raw)
                if raw.strip()
                else None
            )
        except TimeoutError as err:
            raise ParcelServiceError("Timeout") from err
        except aiohttp.ClientError as err:
            raise ParcelServiceError(type(err).__name__) from err
        except ValueError as err:
            raise ParcelError(type(err).__name__) from err
        if not isinstance(data, dict):
            raise ParcelError("Unexpected response")
        return data

    async def async_login(self) -> dict[str, str]:
        """Return headers of a short anonymous session, like the web page has."""
        data = await self._post(PARCEL_TOKEN_URL, {}, {})
        try:
            role = next(r for r in data["role_tokens"] if r["type"] == "anonymous")
            return {
                "Authorization": role["token"],
                "X-Posti-Token": f"Bearer {data['id_token']}",
            }
        except (KeyError, TypeError, StopIteration) as err:
            raise ParcelError("Unexpected response") from err

    async def async_get_parcel(
        self, headers: dict[str, str], code: str, locale: str
    ) -> dict[str, Any] | None:
        """Return the state of a parcel, or None when Posti does not know it."""
        body = {"query": SEARCH_QUERY, "variables": {"code": code, "locale": locale}}
        data = await self._post(PARCEL_SEARCH_URL, body, headers)
        try:
            hits = data["data"]["consumerSearchShipments"]["hits"]
            return parse_parcel(hits[0]) if hits else None
        except (AttributeError, KeyError, TypeError) as err:
            raise ParcelError("Unexpected response") from err


def parse_parcel(hit: dict[str, Any]) -> dict[str, Any]:
    """Pick the shown details of a search hit."""
    events = [
        (moment, event)
        for event in hit.get("events") or []
        if (moment := _parse_time(event.get("timestamp")))
    ]
    # Posti lists the newest first, and max() keeps the first of equal times.
    updated, latest = max(events, key=lambda item: item[0], default=(None, {}))
    status = STATUSES.get((hit.get("status") or {}).get("main"), UNKNOWN)
    parcel = {
        "status": status,
        "description": (latest.get("eventDescription") or "").strip() or None,
        "city": latest.get("city") or None,
        "updated": updated.isoformat() if updated else None,
        "pickup_point": None,
        "pickup_address": None,
        "pickup_until": None,
    }
    if status == "ready_for_pickup":
        point = hit.get("pickupPoint") or {}
        address = point.get("address") or {}
        street = [address.get("streetAddress"), address.get("city")]
        parcel["pickup_point"] = address.get("publicName") or None
        parcel["pickup_address"] = ", ".join(filter(None, street)) or None
        parcel["pickup_until"] = point.get("lastCollectionDate") or None
    return parcel


def _parse_time(value: Any) -> datetime | None:
    moment = dt_util.parse_datetime(value) if isinstance(value, str) else None
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def parcel_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Return the storage of the tracked parcels of one entry."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.parcels", private=True)


class ParcelCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Keep the tracked parcels, by tracking code, and fetch their state."""

    def __init__(self, hass: HomeAssistant, entry: Any, api: ParcelApi) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} parcels",
            update_interval=PARCEL_UPDATE_INTERVAL,
        )
        self.api = api
        self.data = {}
        self._store = parcel_store(hass, entry.entry_id)

    @property
    def locale(self) -> str:
        """Return the language of Posti's event texts."""
        language = (self.hass.config.language or "")[:2]
        return language if language in ("fi", "sv") else "en"

    async def async_load(self) -> None:
        """Load the parcels saved before a restart."""
        self.data = (await self._store.async_load()) or {}

    async def async_track(self, code: str, name: str | None) -> None:
        """Start to track a parcel, or rename one that is tracked."""
        code = normalize_code(code)
        if not 5 <= len(code) <= 50:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_tracking_code"
            )
        if code not in self.data and len(self.data) >= MAX_PARCELS:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="too_many_parcels",
                translation_placeholders={"max": str(MAX_PARCELS)},
            )
        parcel = self.data.setdefault(code, {"status": UNKNOWN})
        if name is not None:
            parcel["name"] = name.strip() or None
        await self._store.async_save(self.data)
        self.async_update_listeners()
        # Posti may answer slowly: the action and the card do not wait for it.
        self.config_entry.async_create_background_task(
            self.hass, self.async_request_refresh(), f"{DOMAIN} track parcel"
        )

    async def async_untrack(self, code: str) -> None:
        """Stop tracking a parcel."""
        if self.data.pop(normalize_code(code), None) is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="parcel_not_tracked"
            )
        await self._store.async_save(self.data)
        self.async_update_listeners()

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        """Fetch the parcels that are still on their way."""
        oldest = dt_util.utcnow() - PARCEL_KEEP_FINISHED
        for code, parcel in list(self.data.items()):
            updated = _parse_time(parcel.get("updated"))
            if parcel["status"] in FINISHED and updated and updated < oldest:
                del self.data[code]

        codes = [c for c, p in self.data.items() if p["status"] not in FINISHED]
        error: ParcelError | None = None
        if codes:
            try:
                headers = await self.api.async_login()
                for code in codes:
                    try:
                        state = await self.api.async_get_parcel(
                            headers, code, self.locale
                        )
                    except ParcelServiceError:
                        raise
                    except ParcelError as err:
                        # One bad answer does not stop the other parcels.
                        error = err
                        continue
                    # The parcel may have been removed during the request. One that
                    # Posti does not know, or knows no more, keeps its last state.
                    if state and code in self.data:
                        self.data[code].update(state)
            except ParcelError as err:
                error = err
        await self._store.async_save(self.data)
        if error:
            # The parcels keep their last known state. The coordinator is silent
            # about repeated failures, so show here what the others got.
            self.async_update_listeners()
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="parcel_update_failed",
                translation_placeholders={"error": str(error)},
            ) from error
        return self.data

    def as_list(self) -> list[dict[str, Any]]:
        """Return the parcels for the sensor attribute."""
        return [
            {
                "tracking_code": code,
                "name": None,
                **parcel,
                "url": PARCEL_PAGE_URL.format(code=code),
            }
            for code, parcel in self.data.items()
        ]
