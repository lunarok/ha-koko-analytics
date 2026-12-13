"""The Koko Analytics integration.

Brings statistics from WordPress sites running the Koko Analytics plugin
(version 2.0 or later) into Home Assistant, one device per site.
"""

from __future__ import annotations

from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import KokoAnalyticsClient, KokoAuthError, KokoError, KokoForbiddenError
from .const import DOMAIN
from .coordinator import KokoAnalyticsConfigEntry, KokoAnalyticsCoordinator
from .frontend import async_register_card
from .services import async_setup_services
from .websocket import async_register_commands

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]

__all__ = ["DOMAIN"]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the card commands and the actions once for all sites."""
    async_register_commands(hass)
    async_setup_services(hass)
    return True


def create_client(hass: HomeAssistant, data: dict) -> KokoAnalyticsClient:
    """Build an API client from config entry data."""
    return KokoAnalyticsClient(
        async_get_clientsession(hass),
        data[CONF_URL],
        data.get(CONF_USERNAME),
        data.get(CONF_PASSWORD),
    )


async def async_setup_entry(
    hass: HomeAssistant, entry: KokoAnalyticsConfigEntry
) -> bool:
    """Set up one site."""
    client = create_client(hass, dict(entry.data))
    try:
        site = await client.async_get_site_info()
    except (KokoAuthError, KokoForbiddenError) as err:
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN, translation_key="auth_failed"
        ) from err
    except KokoError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="update_failed",
            translation_placeholders={"error": str(err)},
        ) from err

    coordinator = KokoAnalyticsCoordinator(hass, entry, client, site)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await async_register_card(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: KokoAnalyticsConfigEntry
) -> bool:
    """Unload one site."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
