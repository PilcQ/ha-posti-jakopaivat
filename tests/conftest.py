"""Fixtures for Postin jakopäivät tests."""

from __future__ import annotations

import asyncio
import importlib
import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.posti_jakopaivat.const import API_URL, CONF_POSTAL_CODE, DOMAIN

POSTAL_CODE = "11710"
RESPONSE: list[dict[str, Any]] = json.loads(
    (Path(__file__).parent / "fixtures" / "11710.json").read_text(encoding="utf-8")
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations."""


@pytest.fixture(autouse=True)
def frozen_today(freezer) -> None:
    """Run every test on 23 December 2026, at noon in Helsinki."""
    freezer.move_to("2026-12-23 10:00:00+00:00")


@pytest.fixture(autouse=True)
async def helsinki_time_zone(hass: HomeAssistant) -> None:
    """Use the Finnish time zone."""
    await hass.config.async_set_time_zone("Europe/Helsinki")


@pytest.fixture
def mock_api(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """Mock the search with a saved response."""
    aioclient_mock.get(API_URL, params={"q": POSTAL_CODE}, json=RESPONSE)
    return aioclient_mock


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """Return a config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"Posti {POSTAL_CODE}",
        unique_id=POSTAL_CODE,
        data={CONF_POSTAL_CODE: POSTAL_CODE},
    )


@pytest.fixture
async def setup_integration(
    hass: HomeAssistant, config_entry: MockConfigEntry, mock_api: AiohttpClientMocker
) -> MockConfigEntry:
    """Set up the integration."""
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


# Every parser, where it is used. Add new ones here.
PARSERS = (
    "custom_components.posti_jakopaivat.api.json_loads",
    "custom_components.posti_jakopaivat.parcels.json_loads",
)


@pytest.fixture(autouse=True)
def no_parsing_in_event_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail when a parser runs in the event loop."""
    for target in PARSERS:
        monkeypatch.setattr(target, _off_loop(target, _resolve(target)))


def _resolve(target: str) -> Any:
    module, name = target.rsplit(".", 1)
    return getattr(importlib.import_module(module), name)


def _off_loop(target: str, func: Any) -> Any:
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return func(*args, **kwargs)
        raise AssertionError(f"{target} ran in the event loop")

    return wrapper
