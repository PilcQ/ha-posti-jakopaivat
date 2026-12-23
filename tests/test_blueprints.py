"""Tests for the automation blueprint."""

from __future__ import annotations

from pathlib import Path

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint.models import Blueprint
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import yaml as yaml_util
import pytest
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    async_mock_service,
)

NAME = "delivery_day_reminder.yaml"
PATH = (
    Path(__file__).parent.parent
    / "blueprints"
    / "automation"
    / "posti_jakopaivat"
    / NAME
)
DEVICE_ACTION = """  - domain: mobile_app
    type: notify
    device_id: !input notify_device"""
SENSOR = "sensor.next_delivery"
DATES = {"delivery_dates": ["2026-12-28", "2026-12-30", "2026-12-31"]}


def test_blueprint_is_valid() -> None:
    """Test that the blueprint passes Home Assistant's schema."""
    Blueprint(
        yaml_util.load_yaml(PATH),
        expected_domain="automation",
        schema=AUTOMATION_BLUEPRINT_SCHEMA,
    )


async def _setup(hass: HomeAssistant, when: str) -> list:
    """Install the blueprint with a test action instead of the phone notification."""
    text = PATH.read_text(encoding="utf-8")
    assert DEVICE_ACTION in text
    head, actions = text.split("\nactions:\n")
    actions = actions.replace(DEVICE_ACTION, "  - action: test.notify\n    data:")
    actions = actions.replace("\n    title:", "\n      title:").replace(
        "\n    message:", "\n      message:"
    )
    target = Path(hass.config.path("blueprints/automation/posti_jakopaivat"))
    await hass.async_add_executor_job(lambda: target.mkdir(parents=True, exist_ok=True))
    await hass.async_add_executor_job(
        (target / NAME).write_text, f"{head}\nactions:\n{actions}", "utf-8"
    )
    calls = async_mock_service(hass, "test", "notify")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "use_blueprint": {
                    "path": f"posti_jakopaivat/{NAME}",
                    "input": {
                        "delivery_sensor": SENSOR,
                        "when": when,
                        "notify_device": "abc123",
                    },
                }
            }
        },
    )
    await hass.async_block_till_done()
    return calls


async def _fire(hass: HomeAssistant, freezer: FrozenDateTimeFactory, day: str) -> None:
    freezer.move_to(f"{day} 05:30:00+00:00")  # 07:30 in Helsinki
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


@pytest.mark.parametrize(
    ("when", "days", "message"),
    [
        ("today", ["2026-12-28", "2026-12-30", "2026-12-31"], "Posti jaetaan tänään."),
        # 30 December is a delivery day itself, and so is the day after it.
        (
            "tomorrow",
            ["2026-12-27", "2026-12-29", "2026-12-30"],
            "Posti jaetaan huomenna.",
        ),
    ],
)
async def test_reminder(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, when, days, message
) -> None:
    """Test that the reminder comes on the right days only."""
    hass.states.async_set(SENSOR, "2026-12-28", DATES)
    calls = await _setup(hass, when)
    sent = []
    for number in range(26, 32):
        day = f"2026-12-{number}"
        before = len(calls)
        await _fire(hass, freezer, day)
        if len(calls) > before:
            sent.append(day)
    assert sent == days
    assert {c.data["message"] for c in calls} == {message}
    assert {c.data["title"] for c in calls} == {"Posti"}
    await _stop(hass)


@pytest.mark.parametrize("state", ["unknown", "unavailable", None])
async def test_quiet_without_data(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, state: str | None
) -> None:
    """Test that nothing is sent without data."""
    if state:
        hass.states.async_set(SENSOR, state)
    calls = await _setup(hass, "today")
    await _fire(hass, freezer, "2026-12-28")
    assert calls == []
    await _stop(hass)


async def _stop(hass: HomeAssistant) -> None:
    """Turn the automation off, so no time trigger is left armed after the test."""
    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": "all"}, blocking=True
    )
    await hass.async_block_till_done()
