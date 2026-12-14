"""Websocket commands used by the Lovelace card."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .api import DayStats, KokoError
from .const import DOMAIN
from .coordinator import KokoAnalyticsConfigEntry, KokoAnalyticsCoordinator

PERIODS = (7, 30, 90)
COMPARE_PREVIOUS = "previous"
COMPARE_YEAR = "year"
# One year earlier, shifted to the same weekdays (52 weeks).
YEAR_SHIFT = timedelta(weeks=52)
# Past ranges never change: keep a few of them instead of asking again.
_PAST_CACHE_SIZE = 16
_PAST_CACHE_KEY = f"{DOMAIN}_past_stats"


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
        vol.Optional("compare"): vol.In((COMPARE_PREVIOUS, COMPARE_YEAR)),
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
    today = coordinator.data.site_date
    start = today - timedelta(days=days - 1)
    compare: str | None = msg.get("compare")
    try:
        series = await _async_series(hass, entry.entry_id, coordinator, start, today)
        previous: list[DayStats] | None = None
        if compare is not None:
            shift = YEAR_SHIFT if compare == COMPARE_YEAR else timedelta(days=days)
            previous = await _async_series(
                hass, entry.entry_id, coordinator, start - shift, today - shift
            )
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
            "days": _days(series),
            "compare": compare,
            "previous_days": None if previous is None else _days(previous),
            "entities": entities,
        },
    )


def _days(series: list[DayStats]) -> list[dict[str, Any]]:
    return [
        {
            "date": day.day.isoformat(),
            "visitors": day.visitors,
            "pageviews": day.pageviews,
        }
        for day in series
    ]


async def _async_series(
    hass: HomeAssistant,
    entry_id: str,
    coordinator: KokoAnalyticsCoordinator,
    start: date,
    end: date,
) -> list[DayStats]:
    """One row per day from start to end, days without visits included."""
    rows = [day for day in coordinator.data.daily if start <= day.day <= end]
    expected = (end - start).days + 1
    if len(rows) < expected:
        # The coordinator keeps 60 days; older ranges are read on demand.
        rows = await _async_fetch(hass, entry_id, coordinator, start, end)
    by_day = {day.day: day for day in rows}
    return [
        by_day.get(day, DayStats(day=day, visitors=0, pageviews=0))
        for day in (start + timedelta(days=i) for i in range(expected))
    ]


async def _async_fetch(
    hass: HomeAssistant,
    entry_id: str,
    coordinator: KokoAnalyticsCoordinator,
    start: date,
    end: date,
) -> list[DayStats]:
    if end >= coordinator.data.site_date:
        return await coordinator.client.async_get_stats(start, end)
    cache: dict[tuple[str, date, date], list[DayStats]] = hass.data.setdefault(
        _PAST_CACHE_KEY, {}
    )
    key = (entry_id, start, end)
    if key not in cache:
        rows = await coordinator.client.async_get_stats(start, end)
        if len(cache) >= _PAST_CACHE_SIZE:
            cache.pop(next(iter(cache)))
        cache[key] = rows
    return cache[key]
