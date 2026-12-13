"""Config flow for Koko Analytics."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from . import create_client
from .api import (
    KokoAuthError,
    KokoConnectionError,
    KokoError,
    KokoForbiddenError,
    KokoNotInstalledError,
    KokoRestUnavailableError,
    KokoUnsupportedVersionError,
    SiteInfo,
    normalize_url,
    site_unique_id,
)
from .const import (
    CONF_MAX_ITEMS,
    CONF_PUBLIC,
    CONF_SCAN_INTERVAL_MINUTES,
    DEFAULT_MAX_ITEMS,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    MAX_ITEMS_LIMIT,
    MAX_SCAN_INTERVAL_MINUTES,
    MIN_SCAN_INTERVAL_MINUTES,
)
from .coordinator import KokoAnalyticsConfigEntry

_LOGGER = logging.getLogger(__name__)

ERRORS: tuple[tuple[type[KokoError], str], ...] = (
    (KokoAuthError, "invalid_auth"),
    (KokoForbiddenError, "forbidden"),
    (KokoNotInstalledError, "koko_not_found"),
    (KokoRestUnavailableError, "rest_unavailable"),
    (KokoUnsupportedVersionError, "unsupported_version"),
    (KokoConnectionError, "cannot_connect"),
)

EXAMPLE_URL = {"example_url": "https://example.com"}
PASSWORD_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def _site_schema(defaults: Mapping[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_URL, default=defaults.get(CONF_URL, "")): TextSelector(
                TextSelectorConfig(type=TextSelectorType.URL)
            ),
            vol.Optional(CONF_PUBLIC, default=defaults.get(CONF_PUBLIC, False)): bool,
            vol.Optional(
                CONF_USERNAME,
                description={"suggested_value": defaults.get(CONF_USERNAME)},
            ): str,
            vol.Optional(CONF_PASSWORD): PASSWORD_SELECTOR,
        }
    )


class KokoAnalyticsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a WordPress site running Koko Analytics."""

    VERSION = 1

    async def _async_validate(
        self, data: dict[str, Any]
    ) -> tuple[SiteInfo | None, dict[str, str]]:
        """Try the credentials; return the site or form errors."""
        if not data.get(CONF_PUBLIC) and not (
            data.get(CONF_USERNAME) and data.get(CONF_PASSWORD)
        ):
            return None, {"base": "credentials_required"}
        try:
            return await create_client(self.hass, data).async_validate(), {}
        except KokoError as err:
            for error_type, key in ERRORS:
                if isinstance(err, error_type):
                    return None, {"base": key}
            _LOGGER.exception("Unexpected Koko Analytics error")
            return None, {"base": "unknown"}

    @staticmethod
    def _entry_data(user_input: dict[str, Any]) -> dict[str, Any]:
        """Keep credentials only for a private dashboard."""
        data: dict[str, Any] = {
            CONF_URL: normalize_url(user_input[CONF_URL]),
            CONF_PUBLIC: bool(user_input.get(CONF_PUBLIC)),
        }
        if not data[CONF_PUBLIC]:
            data[CONF_USERNAME] = user_input[CONF_USERNAME]
            data[CONF_PASSWORD] = user_input[CONF_PASSWORD]
        return data

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the site URL and the WordPress application password."""
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(site_unique_id(user_input[CONF_URL]))
            self._abort_if_unique_id_configured()
            site, errors = await self._async_validate(
                {**user_input, CONF_URL: normalize_url(user_input[CONF_URL])}
            )
            if site is not None:
                return self.async_create_entry(
                    title=site.name, data=self._entry_data(user_input)
                )
        return self.async_show_form(
            step_id="user",
            data_schema=_site_schema(user_input or {}),
            description_placeholders=EXAMPLE_URL,
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start reauthentication when the application password is refused."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new application password."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**entry.data, **user_input, CONF_PUBLIC: False}
            site, errors = await self._async_validate(data)
            if site is not None:
                return self.async_update_reload_and_abort(
                    entry, data=self._entry_data(data)
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_USERNAME, default=entry.data.get(CONF_USERNAME, "")
                    ): str,
                    vol.Required(CONF_PASSWORD): PASSWORD_SELECTOR,
                }
            ),
            description_placeholders={"url": entry.data[CONF_URL]},
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the URL or the account of a site."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(site_unique_id(user_input[CONF_URL]))
            self._abort_if_unique_id_mismatch(reason="wrong_site")
            site, errors = await self._async_validate(
                {**user_input, CONF_URL: normalize_url(user_input[CONF_URL])}
            )
            if site is not None:
                return self.async_update_reload_and_abort(
                    entry, data=self._entry_data(user_input)
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_site_schema(user_input or entry.data),
            description_placeholders=EXAMPLE_URL,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: KokoAnalyticsConfigEntry,
    ) -> KokoAnalyticsOptionsFlow:
        """Options: update interval and list sizes."""
        return KokoAnalyticsOptionsFlow()


class KokoAnalyticsOptionsFlow(OptionsFlowWithReload):
    """Change the update interval and how many posts and referrers to keep."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the options form."""
        if user_input is not None:
            return self.async_create_entry(
                data={key: int(value) for key, value in user_input.items()}
            )
        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL_MINUTES,
                        default=options.get(
                            CONF_SCAN_INTERVAL_MINUTES, DEFAULT_SCAN_INTERVAL_MINUTES
                        ),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL_MINUTES,
                            max=MAX_SCAN_INTERVAL_MINUTES,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="min",
                        )
                    ),
                    vol.Required(
                        CONF_MAX_ITEMS,
                        default=options.get(CONF_MAX_ITEMS, DEFAULT_MAX_ITEMS),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=1,
                            max=MAX_ITEMS_LIMIT,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                }
            ),
        )
