"""Tests for setup, entities, updates and diagnostics."""

from __future__ import annotations

from datetime import datetime, timedelta
import json
from pathlib import Path

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.posti_jakopaivat.api import PostiError, parse_delivery_dates
from custom_components.posti_jakopaivat.const import API_URL, CARD_URL, DOMAIN
from custom_components.posti_jakopaivat.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import POSTAL_CODE, RESPONSE

NEXT = "sensor.posti_11710_next_delivery_day"
DAYS = "sensor.posti_11710_days_until_next_delivery"
TODAY = "binary_sensor.posti_11710_mail_delivery_today"
TOMORROW = "binary_sensor.posti_11710_mail_delivery_tomorrow"
CALENDAR = "calendar.posti_11710_delivery_days"
ALL = (NEXT, DAYS, TODAY, TOMORROW, CALENDAR)


def _states(hass: HomeAssistant) -> list[str]:
    return [hass.states.get(entity_id).state for entity_id in ALL]


async def _go(hass: HomeAssistant, freezer: FrozenDateTimeFactory, at: str) -> None:
    freezer.move_to(at)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_states(hass: HomeAssistant, setup_integration) -> None:
    """Test the states on a delivery day."""
    assert _states(hass) == ["2026-12-23", "0", "on", "off", "on"]
    assert hass.states.get(NEXT).attributes["delivery_dates"] == [
        "2026-12-23",
        "2026-12-28",
        "2026-12-30",
        "2026-12-31",
        "2027-01-04",
        "2027-01-05",
    ]


async def test_midnight_without_request(
    hass: HomeAssistant, setup_integration, mock_api, freezer
) -> None:
    """Test that the day changes at Finnish midnight from the known dates."""
    setup_integration.runtime_data.delivery._unschedule_refresh()  # only midnight is tested
    calls = mock_api.call_count
    # 00:00:01 in Helsinki is 22:00:01 UTC the day before.
    freezer.move_to("2026-12-23 22:00:01+00:00")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(milliseconds=600))
    await hass.async_block_till_done()
    assert _states(hass) == ["2026-12-28", "4", "off", "off", "off"]
    assert mock_api.call_count == calls


async def test_outage_keeps_known_dates_until_they_end(
    hass: HomeAssistant, setup_integration, aioclient_mock, freezer
) -> None:
    """Test an outage: the schedule holds, then the entities become unavailable."""
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, status=503)
    await _go(hass, freezer, "2026-12-27 10:00:00+00:00")
    assert setup_integration.runtime_data.delivery.last_update_success is False
    assert _states(hass) == ["2026-12-28", "1", "off", "on", "off"]
    await _go(hass, freezer, "2027-01-06 10:00:00+00:00")
    assert _states(hass) == ["unavailable"] * 5


async def test_empty_response_is_unknown(
    hass: HomeAssistant, setup_integration, aioclient_mock, freezer
) -> None:
    """Test that a missing schedule is unknown, not a day without delivery."""
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, json=[])
    await _go(hass, freezer, "2026-12-23 17:00:00+00:00")
    assert _states(hass)[:4] == ["unknown"] * 4


async def test_tomorrow_beyond_schedule_is_unknown(
    hass: HomeAssistant, setup_integration, aioclient_mock, freezer
) -> None:
    """Test the last known day."""
    await _go(hass, freezer, "2027-01-05 10:00:00+00:00")
    assert _states(hass) == ["2027-01-05", "0", "on", "unknown", "on"]


async def test_setup_retry(hass: HomeAssistant, config_entry, aioclient_mock) -> None:
    """Test a failing first fetch, and that the postal code is not in its reason."""
    aioclient_mock.get(API_URL, status=500)
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    assert POSTAL_CODE not in (config_entry.reason or "")


async def test_unload(hass: HomeAssistant, setup_integration) -> None:
    """Test unloading."""
    assert await hass.config_entries.async_unload(setup_integration.entry_id)
    assert setup_integration.state is ConfigEntryState.NOT_LOADED


async def test_calendar_events(hass: HomeAssistant, setup_integration) -> None:
    """Test the events of a range, whose end is exclusive."""
    tz = dt_util.get_default_time_zone()
    result = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": CALENDAR,
            "start_date_time": datetime(2026, 12, 24, tzinfo=tz),
            "end_date_time": datetime(2026, 12, 31, tzinfo=tz),
        },
        blocking=True,
        return_response=True,
    )
    assert [(e["start"], e["end"]) for e in result[CALENDAR]["events"]] == [
        ("2026-12-28", "2026-12-29"),
        ("2026-12-30", "2026-12-31"),
    ]


async def test_card_is_served(hass: HomeAssistant, hass_client_no_auth) -> None:
    """Test that the bundled card can be loaded."""
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_client_no_auth()
    response = await client.get(CARD_URL)
    assert response.status == 200
    assert "postin-jakopaivat-card" in await response.text()


async def test_diagnostics_hide_postal_code(
    hass: HomeAssistant, setup_integration
) -> None:
    """Test that diagnostics do not show where the user lives."""
    result = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert result["upcoming"] == 6
    assert result["last_exception"] is None
    assert POSTAL_CODE not in json.dumps(result)


@pytest.mark.parametrize(
    "data",
    [
        {},
        ["x"],
        [{"postalCode": POSTAL_CODE}],
        [{"postalCode": POSTAL_CODE, "deliveryDates": ["23.12.2026"]}],
        [{"postalCode": POSTAL_CODE, "deliveryDates": [None]}],
    ],
)
def test_unexpected_response(data) -> None:
    """Test that a changed response is an error, not an empty schedule."""
    with pytest.raises(PostiError):
        parse_delivery_dates(data, POSTAL_CODE)


def test_other_postal_code_is_ignored() -> None:
    """Test that only the asked postal code counts."""
    data = [{"postalCode": "00100", "deliveryDates": ["2026-12-23"]}]
    assert parse_delivery_dates(data, POSTAL_CODE) == []


def test_translations_have_same_keys() -> None:
    """Test that both languages are complete."""

    def keys(node, prefix="") -> set[str]:
        if not isinstance(node, dict):
            return {prefix}
        return {k for name, v in node.items() for k in keys(v, f"{prefix}.{name}")}

    folder = Path(__file__).parent.parent / "custom_components" / DOMAIN
    fi, en = (
        json.loads((folder / "translations" / f"{lang}.json").read_text("utf-8"))
        for lang in ("fi", "en")
    )
    assert keys(fi) == keys(en)


def _save(hass_storage, entry, postal_code: str, dates) -> str:
    key = f"{DOMAIN}.{entry.entry_id}.delivery"
    hass_storage[key] = {
        "version": 1,
        "key": key,
        "data": {"postal_code": postal_code, "dates": dates},
    }
    return key


async def test_start_without_network_uses_saved_dates(
    hass: HomeAssistant, config_entry, hass_storage, aioclient_mock, freezer
) -> None:
    """Test that saved dates show at once and are replaced when Posti answers."""
    key = _save(hass_storage, config_entry, POSTAL_CODE, ["2026-12-22", "2026-12-24"])
    asked = []

    async def no_answer(method, url, data):
        asked.append(hass.states.get(NEXT).state)
        raise TimeoutError

    aioclient_mock.get(API_URL, side_effect=no_answer)
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert asked == ["2026-12-24"]  # shown before the request
    assert config_entry.state is ConfigEntryState.LOADED
    assert _states(hass) == ["2026-12-24", "1", "off", "on", "off"]

    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, json=RESPONSE)
    await _go(hass, freezer, "2026-12-23 17:00:00+00:00")
    assert hass.states.get(NEXT).state == "2026-12-23"
    assert hass_storage[key]["data"]["dates"][0] == "2026-12-23"


@pytest.mark.parametrize(
    ("postal_code", "dates"),
    [
        ("00100", ["2026-12-24"]),
        (POSTAL_CODE, ["2026-12-22"]),
        (POSTAL_CODE, []),
        (POSTAL_CODE, ["24.12.2026"]),
        (POSTAL_CODE, None),
    ],
)
async def test_useless_saved_dates_are_not_shown(
    hass: HomeAssistant, config_entry, hass_storage, aioclient_mock, postal_code, dates
) -> None:
    """Test another postal code, past days, no days and a damaged file."""
    _save(hass_storage, config_entry, postal_code, dates)
    aioclient_mock.get(API_URL, status=500)
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_saved_dates_are_removed_with_the_entry(
    hass: HomeAssistant, setup_integration, hass_storage
) -> None:
    """Test that the postal code does not stay on the disk."""
    key = f"{DOMAIN}.{setup_integration.entry_id}.delivery"
    assert hass_storage[key]["data"]["postal_code"] == POSTAL_CODE
    await hass.config_entries.async_remove(setup_integration.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage
