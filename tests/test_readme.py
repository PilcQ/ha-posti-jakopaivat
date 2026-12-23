"""Tests for the examples in the README."""

from __future__ import annotations

from pathlib import Path
import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
import yaml

README = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
BLOCKS = [yaml.safe_load(b) for b in re.findall(r"```yaml\n(.*?)```", README, re.S)]
CONTENT = next(b["content"] for b in BLOCKS if b.get("type") == "markdown")


async def test_markdown_card(hass: HomeAssistant, setup_integration) -> None:
    """Test that the Markdown card lists the coming delivery days."""
    content = CONTENT.replace(
        "sensor.posti_11710_seuraava_jakopaiva",
        "sensor.posti_11710_next_delivery_day",
    )
    assert Template(content, hass).async_render().strip().splitlines() == [
        "23.12.2026 - Keskiviikko",
        "28.12.2026 - Maanantai",
        "30.12.2026 - Keskiviikko",
        "31.12.2026 - Torstai",
        "04.01.2027 - Maanantai",
        "05.01.2027 - Tiistai",
    ]


async def test_markdown_card_without_data(hass: HomeAssistant) -> None:
    """Test the text shown when the sensor has no data."""
    result = Template(CONTENT, hass).async_render().strip()
    assert result == "Jakopäiviä ei ole tiedossa."
