"""Tests for the optional parcel tracking."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import json
from threading import Timer
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMockResponse,
)

from custom_components.posti_jakopaivat.const import (
    CONF_TRACK_PARCELS,
    DOMAIN,
    PARCEL_SEARCH_URL,
    PARCEL_TOKEN_URL,
)
from custom_components.posti_jakopaivat.diagnostics import (
    async_get_config_entry_diagnostics,
)

PARCELS = "sensor.posti_11710_parcels"
CODE = "JJFI00000000000000001"
TOKENS = {
    "id_token": "test-id",
    "role_tokens": [{"type": "anonymous", "token": "test-role"}],
}


def _hit(main: str, *events: tuple[str, str]) -> dict[str, Any]:
    return {
        "status": {"main": main},
        "pickupPoint": {
            "lastCollectionDate": "2026-12-30",
            "address": {
                "publicName": "Pakettiautomaatti, Esimerkkikauppa",
                "streetAddress": "Esimerkkikatu 1",
                "city": "RIIHIMÄKI",
            },
        },
        "events": [
            {"timestamp": time, "eventDescription": text, "city": "VANTAA"}
            for time, text in events
        ],
    }


IN_TRANSPORT = _hit(
    "IN_TRANSPORT",
    ("2026-12-22T15:52:17.000Z", "Lähetys on lajittelussa "),
    ("2026-12-21T10:00:00.000Z", "Lähetys on rekisteröity"),
)


@pytest.fixture
def posti(mock_api):
    """Answer parcel searches from a dict, and keep the requests."""

    class Posti:
        hits: dict[str, Any] = {}
        requests: list[dict[str, Any]] = []
        status = 200

    server = Posti()
    server.hits = {CODE: IN_TRANSPORT}
    server.requests = []

    async def search(method, url, data):
        server.requests.append(data["variables"])
        hit = server.hits.get(data["variables"]["code"])
        result = {"totalHits": int(bool(hit)), "hits": [hit] if hit else []}
        return AiohttpClientMockResponse(
            method,
            url,
            status=server.status,
            json={"data": {"consumerSearchShipments": result}},
        )

    mock_api.post(PARCEL_TOKEN_URL, json=TOKENS)
    mock_api.post(PARCEL_SEARCH_URL, side_effect=search)
    return server


@pytest.fixture
async def tracking(hass: HomeAssistant, posti, setup_integration):
    """Turn parcel tracking on in the options."""
    assert hass.states.get(PARCELS) is None
    result = await hass.config_entries.options.async_init(setup_integration.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_TRACK_PARCELS: True}
    )
    await hass.async_block_till_done()
    assert hass.states.get(PARCELS).state == "0"
    assert posti.requests == []
    return setup_integration


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(
        DOMAIN, service, {"entity_id": PARCELS, **data}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)


async def _poll(hass: HomeAssistant, freezer, delta: timedelta) -> None:
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


def _parcels(hass: HomeAssistant) -> list[dict[str, Any]]:
    return hass.states.get(PARCELS).attributes["parcels"]


async def test_track_and_untrack(hass: HomeAssistant, tracking, posti) -> None:
    """Test adding a parcel, renaming it and removing it."""
    await _call(
        hass, "track_parcel", tracking_code="jjfi 0000-000000000 0001", name="Kengät"
    )
    assert posti.requests == [{"code": CODE, "locale": "en"}]
    assert hass.states.get(PARCELS).state == "1"
    assert _parcels(hass) == [
        {
            "tracking_code": CODE,
            "name": "Kengät",
            "status": "in_transit",
            "description": "Lähetys on lajittelussa",
            "city": "VANTAA",
            "updated": "2026-12-22T15:52:17+00:00",
            "pickup_point": None,
            "pickup_address": None,
            "pickup_until": None,
            "url": f"https://www.posti.fi/seuranta/{CODE}",
        }
    ]
    await _call(hass, "track_parcel", tracking_code=CODE, name="Takki")
    assert [p["name"] for p in _parcels(hass)] == ["Takki"]
    await _call(hass, "untrack_parcel", tracking_code=CODE)
    assert _parcels(hass) == []


async def test_finnish_texts(hass: HomeAssistant, tracking, posti) -> None:
    """Test that Posti's texts are asked for in Home Assistant's language."""
    hass.config.language = "fi"
    await _call(hass, "track_parcel", tracking_code=CODE)
    assert posti.requests[-1]["locale"] == "fi"


async def test_pickup_then_delivered(
    hass: HomeAssistant, tracking, posti, freezer
) -> None:
    """Test the pickup point, the end of polling and the automatic removal."""
    await _call(hass, "track_parcel", tracking_code=CODE)
    posti.hits[CODE] = _hit("READY_FOR_PICKUP", ("2026-12-23T10:20:00.000Z", "Nouto"))
    await _poll(hass, freezer, timedelta(minutes=31))
    parcel = _parcels(hass)[0]
    assert parcel["status"] == "ready_for_pickup"
    assert parcel["pickup_point"] == "Pakettiautomaatti, Esimerkkikauppa"
    assert parcel["pickup_address"] == "Esimerkkikatu 1, RIIHIMÄKI"
    assert parcel["pickup_until"] == "2026-12-30"

    posti.hits[CODE] = _hit("DELIVERED", ("2026-12-23T10:50:00.000Z", "Toimitettu"))
    await _poll(hass, freezer, timedelta(minutes=31))
    assert hass.states.get(PARCELS).state == "0"
    assert _parcels(hass)[0]["status"] == "delivered"
    assert _parcels(hass)[0]["pickup_point"] is None

    requests = len(posti.requests)
    await _poll(hass, freezer, timedelta(minutes=31))
    assert len(posti.requests) == requests
    await _poll(hass, freezer, timedelta(days=7))
    assert _parcels(hass) == []


async def test_unknown_code_and_phase(hass: HomeAssistant, tracking, posti) -> None:
    """Test a parcel that Posti does not know yet, and an unknown phase."""
    posti.hits = {"ABCDE2": _hit("SOMETHING_NEW", ("2026-12-22T10:00:00Z", "Uusi"))}
    await _call(hass, "track_parcel", tracking_code="ABCDE1")
    await _call(hass, "track_parcel", tracking_code="ABCDE2")
    # A second refresh within the cooldown waits, so do it now.
    await tracking.runtime_data.parcels.async_refresh()
    first, second = _parcels(hass)
    assert (first["status"], first.get("description")) == ("unknown", None)
    assert (second["status"], second["description"]) == ("unknown", "Uusi")


async def test_outage_and_restart_keep_parcels(
    hass: HomeAssistant, tracking, posti
) -> None:
    """Test that an outage or a restart does not lose anything."""
    await _call(hass, "track_parcel", tracking_code=CODE, name="Kengät")
    before = _parcels(hass)
    posti.status = 503
    await tracking.runtime_data.parcels.async_refresh()
    assert _parcels(hass) == before
    assert hass.states.get(PARCELS).attributes["update_ok"] is False

    await hass.config_entries.async_reload(tracking.entry_id)
    await hass.async_block_till_done()
    assert _parcels(hass) == before
    # The delivery days work without the parcel search.
    assert hass.states.get("sensor.posti_11710_next_delivery_day").state == "2026-12-23"


async def test_invalid_calls(hass: HomeAssistant, tracking) -> None:
    """Test a bad code, removing a missing parcel and the maximum."""
    with pytest.raises(ServiceValidationError):
        await _call(hass, "track_parcel", tracking_code="--")
    with pytest.raises(ServiceValidationError):
        await _call(hass, "untrack_parcel", tracking_code="ABCDE1")
    for number in range(20):
        await _call(hass, "track_parcel", tracking_code=f"ABCDE{number}")
    with pytest.raises(ServiceValidationError):
        await _call(hass, "track_parcel", tracking_code="ABCDE20")
    await tracking.runtime_data.parcels.async_shutdown()


async def test_diagnostics_and_logs_hide_codes(
    hass: HomeAssistant, tracking, posti, caplog
) -> None:
    """Test that diagnostics and errors do not show tracking codes."""
    await _call(hass, "track_parcel", tracking_code=CODE, name="Kengät")
    posti.status = 500
    await tracking.runtime_data.parcels.async_refresh()
    result = await async_get_config_entry_diagnostics(hass, tracking)
    assert result["parcels"] == {
        "last_update_success": False,
        "statuses": ["in_transit"],
    }
    assert CODE not in json.dumps(result)
    errors = [r.getMessage() for r in caplog.records if r.levelname == "ERROR"]
    assert errors
    assert not any(CODE in message for message in errors)


async def test_turning_off_and_removal(
    hass: HomeAssistant, tracking, hass_storage
) -> None:
    """Test that the sensor goes with the option and the codes with the entry."""
    await _call(hass, "track_parcel", tracking_code=CODE)
    key = f"{DOMAIN}.{tracking.entry_id}.parcels"
    assert CODE in hass_storage[key]["data"]
    hass.config_entries.async_update_entry(
        tracking, options={CONF_TRACK_PARCELS: False}
    )
    await hass.async_block_till_done()
    assert hass.states.get(PARCELS) is None
    assert er.async_get(hass).async_get(PARCELS) is None
    await hass.config_entries.async_remove(tracking.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage


@pytest.fixture
async def silent_search(mock_api, posti):
    """Make the parcel search wait until the test lets it answer.

    The clock is frozen, so asyncio timeouts never end here. A real timer opens the
    gate instead, and a test that had to wait for it finds the gate open.
    """
    gate = asyncio.Event()
    timer = Timer(3, asyncio.get_running_loop().call_soon_threadsafe, (gate.set,))
    timer.start()

    async def wait(method, url, data):
        await gate.wait()
        return AiohttpClientMockResponse(method, url, json=TOKENS)

    mock_api._mocks = [m for m in mock_api._mocks if str(m.url) != PARCEL_TOKEN_URL]
    mock_api.post(PARCEL_TOKEN_URL, side_effect=wait)
    yield gate
    timer.cancel()
    timer.join()


async def test_silent_search_does_not_hold_up_start(
    hass: HomeAssistant, config_entry, hass_storage, silent_search
) -> None:
    """Test that the entry starts while the parcel search gives no answer."""
    key = f"{DOMAIN}.{config_entry.entry_id}.parcels"
    hass_storage[key] = {
        "version": 1,
        "key": key,
        "data": {CODE: {"status": "registered", "name": "Kengät"}},
    }
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        config_entry, options={CONF_TRACK_PARCELS: True}
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    assert not silent_search.is_set()
    assert hass.states.get("sensor.posti_11710_next_delivery_day").state == "2026-12-23"
    assert _parcels(hass)[0]["status"] == "registered"

    silent_search.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _parcels(hass)[0]["status"] == "in_transit"


async def test_silent_search_does_not_hold_up_action(
    hass: HomeAssistant, silent_search, tracking
) -> None:
    """Test that adding a parcel returns at once, and that unloading ends the wait."""
    await hass.services.async_call(
        DOMAIN,
        "track_parcel",
        {"entity_id": PARCELS, "tracking_code": CODE},
        blocking=True,
    )
    assert _parcels(hass)[0]["status"] == "unknown"
    assert await hass.config_entries.async_unload(tracking.entry_id)
    assert not silent_search.is_set()


async def test_one_bad_parcel_does_not_stop_the_others(
    hass: HomeAssistant, tracking, posti
) -> None:
    """Test that an answer that cannot be read affects only its own parcel."""
    await _call(hass, "track_parcel", tracking_code="ABCDE1")
    await _call(hass, "track_parcel", tracking_code=CODE)
    posti.hits["ABCDE1"] = {"events": ["not an event"]}
    coordinator = tracking.runtime_data.parcels
    await coordinator.async_refresh()
    assert coordinator.last_update_success is False
    assert [p["status"] for p in _parcels(hass)] == ["unknown", "in_transit"]

    # The others also show their changes while the fault goes on.
    posti.hits[CODE] = _hit("DELIVERED", ("2026-12-23T09:00:00.000Z", "Toimitettu"))
    await coordinator.async_refresh()
    assert [p["status"] for p in _parcels(hass)] == ["unknown", "delivered"]


@pytest.mark.parametrize("status", [429, 503])
async def test_service_down_ends_the_round(
    hass: HomeAssistant, tracking, posti, status: int
) -> None:
    """Test that the other parcels are not asked for when the service is down."""
    await _call(hass, "track_parcel", tracking_code="ABCDE1")
    await _call(hass, "track_parcel", tracking_code=CODE)
    posti.status = status
    posti.requests.clear()
    await tracking.runtime_data.parcels.async_refresh()
    assert len(posti.requests) == 1
