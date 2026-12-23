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

ATTRIBUTION: Final = "Tiedot: Posti (posti.fi)"

CARD_FILE: Final = "postin-jakopaivat-card.js"
CARD_URL: Final = f"/{DOMAIN}/{CARD_FILE}"

# Optional parcel tracking
CONF_TRACK_PARCELS: Final = "track_parcels"
ATTR_NAME: Final = "name"
ATTR_PARCELS: Final = "parcels"
ATTR_TRACKING_CODE: Final = "tracking_code"
SERVICE_TRACK_PARCEL: Final = "track_parcel"
SERVICE_UNTRACK_PARCEL: Final = "untrack_parcel"

PARCEL_TOKEN_URL: Final = "https://auth-service.posti.fi/api/v1/anonymous_token"
PARCEL_SEARCH_URL: Final = "https://graphql.posti.fi/graphql"
PARCEL_PAGE_URL: Final = "https://www.posti.fi/seuranta/{code}"
PARCEL_UPDATE_INTERVAL: Final = timedelta(minutes=30)
# A finished parcel leaves the list by itself after this time.
PARCEL_KEEP_FINISHED: Final = timedelta(days=7)
MAX_PARCELS: Final = 20
