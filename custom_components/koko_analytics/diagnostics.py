"""Diagnostics for Koko Analytics."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .const import MIN_KOKO_VERSION
from .coordinator import KokoAnalyticsConfigEntry

TO_REDACT = {CONF_PASSWORD, CONF_USERNAME}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: KokoAnalyticsConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for one site, without credentials."""
    coordinator = entry.runtime_data
    data = coordinator.data
    return {
        "entry": {
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        },
        "site": {
            "timezone": str(coordinator.site.timezone),
            "routes": list(coordinator.site.routes),
            # The plugin does not expose its version; /posts items carrying
            # `path` and `label` prove 2.0 or later.
            "koko_version": f">= {MIN_KOKO_VERSION}",
        },
        "api": {
            "last_update_success": coordinator.last_update_success,
            "last_error": coordinator.client.call_stats.last_error,
            "durations_ms": dict(coordinator.client.call_stats.durations_ms),
        },
        "data": None
        if data is None
        else {
            "site_date": data.site_date.isoformat(),
            "today": asdict(data.today),
            "last_7_days": asdict(data.last_7_days),
            "last_30_days": asdict(data.last_30_days),
            "pageviews_last_hour": data.pageviews_last_hour,
            "posts": len(data.posts),
            "referrers": len(data.referrers),
            "days": len(data.daily),
        },
    }
