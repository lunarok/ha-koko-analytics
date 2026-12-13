"""The Koko Analytics integration.

Brings statistics from WordPress sites running the Koko Analytics plugin
(version 2.0 or later) into Home Assistant, one device per site.
"""

from __future__ import annotations

from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import KokoAnalyticsClient, KokoAuthError, KokoError, KokoForbiddenError
from .const import DOMAIN
from .coordinator import KokoAnalyticsConfigEntry, KokoAnalyticsCoordinator

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]

__all__ = ["DOMAIN"]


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
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: KokoAnalyticsConfigEntry
) -> bool:
    """Unload one site."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
