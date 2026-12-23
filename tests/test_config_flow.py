"""Tests for the config flow."""

from __future__ import annotations

import aiohttp
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
import pytest

from custom_components.posti_jakopaivat.const import API_URL, CONF_POSTAL_CODE, DOMAIN

from .conftest import POSTAL_CODE, RESPONSE

NEW_CODE = "33100"
NEW_RESPONSE = [{"postalCode": NEW_CODE, "deliveryDates": ["2026-12-29"]}]


async def _submit(hass: HomeAssistant, postal_code: str) -> dict:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_POSTAL_CODE: postal_code}
    )


async def test_user_flow(hass: HomeAssistant, mock_api) -> None:
    """Test adding a postal code, also with spaces around it."""
    result = await _submit(hass, f" {POSTAL_CODE} ")
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Posti 11710"
    assert result["data"] == {CONF_POSTAL_CODE: POSTAL_CODE}
    assert result["result"].unique_id == POSTAL_CODE


@pytest.mark.parametrize("postal_code", ["1171", "117100", "abcde", "", "١١٧١٠"])
async def test_invalid_postal_code(
    hass: HomeAssistant, aioclient_mock, postal_code: str
) -> None:
    """Test that a malformed postal code is refused without a request."""
    result = await _submit(hass, postal_code)
    assert result["errors"] == {CONF_POSTAL_CODE: "invalid_postal_code"}
    assert aioclient_mock.call_count == 0


@pytest.mark.parametrize(
    ("response", "errors"),
    [
        ({"json": []}, {CONF_POSTAL_CODE: "no_delivery_days"}),
        ({"status": 500}, {"base": "cannot_connect"}),
        ({"exc": TimeoutError()}, {"base": "cannot_connect"}),
        ({"exc": aiohttp.ClientError()}, {"base": "cannot_connect"}),
        ({"text": "<html>"}, {"base": "cannot_connect"}),
        ({"exc": RuntimeError()}, {"base": "unknown"}),
    ],
)
async def test_errors_and_recovery(
    hass: HomeAssistant, aioclient_mock, response: dict, errors: dict
) -> None:
    """Test each error, and that the same form then works."""
    aioclient_mock.get(API_URL, **response)
    result = await _submit(hass, POSTAL_CODE)
    assert result["errors"] == errors

    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, json=RESPONSE)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_POSTAL_CODE: POSTAL_CODE}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_already_configured(hass: HomeAssistant, setup_integration) -> None:
    """Test that a postal code can be added only once."""
    result = await _submit(hass, POSTAL_CODE)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_keeps_entities(
    hass: HomeAssistant, setup_integration, aioclient_mock
) -> None:
    """Test that a new postal code keeps the entity IDs."""
    registry = er.async_get(hass)
    before = {
        e.entity_id
        for e in er.async_entries_for_config_entry(registry, setup_integration.entry_id)
    }
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, params={"q": NEW_CODE}, json=NEW_RESPONSE)
    result = await setup_integration.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_POSTAL_CODE: NEW_CODE}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert setup_integration.unique_id == NEW_CODE
    assert setup_integration.title == "Posti 33100"
    after = {
        e.entity_id
        for e in er.async_entries_for_config_entry(registry, setup_integration.entry_id)
    }
    assert after == before
    assert hass.states.get("sensor.posti_11710_next_delivery_day").state == "2026-12-29"


async def test_reconfigure_error(
    hass: HomeAssistant, setup_integration, aioclient_mock
) -> None:
    """Test that a failed change leaves the entry as it was."""
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, json=[])
    result = await setup_integration.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_POSTAL_CODE: NEW_CODE}
    )
    assert result["errors"] == {CONF_POSTAL_CODE: "no_delivery_days"}
    assert setup_integration.unique_id == POSTAL_CODE
