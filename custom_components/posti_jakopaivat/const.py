"""Constants for the Postin jakopäivät integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "posti_jakopaivat"

CONF_POSTAL_CODE: Final = "postal_code"

API_URL: Final = "https://www.posti.fi/maildelivery-api-proxy/"
API_TIMEOUT: Final = 15

# The schedule covers about two weeks and changes rarely.
UPDATE_INTERVAL: Final = timedelta(hours=6)

ATTRIBUTION: Final = "Jakopäivät: Posti (posti.fi)"

CARD_FILE: Final = "postin-jakopaivat-card.js"
CARD_URL: Final = f"/{DOMAIN}/{CARD_FILE}"
