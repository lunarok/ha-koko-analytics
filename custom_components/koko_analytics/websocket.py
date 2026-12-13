"""Websocket commands used by the Lovelace card."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .api import KokoError
from .const import DOMAIN
from .coordinator import KokoAnalyticsConfigEntry

PERIODS = (7, 30, 90)


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register the card's commands (idempotent)."""
    websocket_api.async_register_command(hass, ws_entries)
    websocket_api.async_register_command(hass, ws_stats)


def _loaded_entries(hass: HomeAssistant) -> list[KokoAnalyticsConfigEntry]:
    return [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/entries"})
@callback
def ws_entries(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """List the configured sites, for the card editor."""
    connection.send_result(
        msg["id"],
        [
            {"entry_id": entry.entry_id, "title": entry.title}
            for entry in _loaded_entries(hass)
        ],
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/stats",
        vol.Required("entry_id"): str,
        vol.Optional("days", default=30): vol.In(PERIODS),
    }
)
@websocket_api.async_response
async def ws_stats(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Daily series of a site and the entity of each statistic."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if (
        entry is None
        or entry.domain != DOMAIN
        or entry.state is not ConfigEntryState.LOADED
    ):
        connection.send_error(msg["id"], "not_found", "Koko Analytics site not found")
        return

    coordinator = entry.runtime_data
    days: int = msg["days"]
    data = coordinator.data
    today = data.site_date
    start = today - timedelta(days=days - 1)
    series = [day for day in data.daily if start <= day.day <= today]
    if len(series) < days:
        # The coordinator keeps 60 days; longer periods are read on demand.
        try:
            series = await coordinator.client.async_get_stats(start, today)
        except KokoError as err:
            connection.send_error(msg["id"], "fetch_failed", str(err))
            return

    registry = er.async_get(hass)
    prefix = f"{entry.unique_id}_"
    entities: dict[str, Any] = {
        reg.unique_id.removeprefix(prefix): reg.entity_id
        for reg in er.async_entries_for_config_entry(registry, entry.entry_id)
        if reg.unique_id.startswith(prefix)
    }
    connection.send_result(
        msg["id"],
        {
            "title": entry.title,
            "url": coordinator.client.url,
            "site_date": today.isoformat(),
            "days": [
                {
                    "date": day.day.isoformat(),
                    "visitors": day.visitors,
                    "pageviews": day.pageviews,
                }
                for day in series
            ],
            "entities": entities,
        },
    )
