"""Config flow for the Postin jakopäivät integration."""

from __future__ import annotations

import logging
import re
from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector
import voluptuous as vol

from .api import PostiApi, PostiError
from .const import CONF_POSTAL_CODE, DOMAIN

_LOGGER = logging.getLogger(__name__)

POSTAL_CODE = re.compile(r"[0-9]{5}")
SCHEMA = vol.Schema({vol.Required(CONF_POSTAL_CODE): TextSelector()})


class PostiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Postin jakopäivät."""

    VERSION = 1

    async def _async_validate(self, postal_code: str) -> dict[str, str]:
        """Return form errors, or an empty dict when the postal code works."""
        if not POSTAL_CODE.fullmatch(postal_code):
            return {CONF_POSTAL_CODE: "invalid_postal_code"}
        api = PostiApi(async_get_clientsession(self.hass))
        try:
            dates = await api.async_get_delivery_dates(postal_code)
        except PostiError:
            return {"base": "cannot_connect"}
        except Exception:
            _LOGGER.exception("Unexpected error while checking the postal code")
            return {"base": "unknown"}
        return {} if dates else {CONF_POSTAL_CODE: "no_delivery_days"}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the postal code."""
        errors: dict[str, str] = {}
        if user_input is not None:
            postal_code = user_input[CONF_POSTAL_CODE].strip()
            await self.async_set_unique_id(postal_code)
            self._abort_if_unique_id_configured()
            errors = await self._async_validate(postal_code)
            if not errors:
                return self.async_create_entry(
                    title=f"Posti {postal_code}", data={CONF_POSTAL_CODE: postal_code}
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the postal code and keep the entities."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            postal_code = user_input[CONF_POSTAL_CODE].strip()
            if postal_code != entry.unique_id:
                await self.async_set_unique_id(postal_code)
                self._abort_if_unique_id_configured()
            errors = await self._async_validate(postal_code)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=postal_code,
                    title=f"Posti {postal_code}",
                    data={CONF_POSTAL_CODE: postal_code},
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                SCHEMA, user_input or entry.data
            ),
            errors=errors,
        )
