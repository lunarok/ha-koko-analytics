"""The koko_analytics.get_stats action."""

from __future__ import annotations

import asyncio
from datetime import date, timedelta
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_CONFIG_ENTRY_ID, ATTR_DEVICE_ID
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr

from .api import KokoError
from .const import DOMAIN, MAX_ITEMS_LIMIT
from .coordinator import KokoAnalyticsConfigEntry

SERVICE_GET_STATS = "get_stats"

ATTR_START_DATE = "start_date"
ATTR_END_DATE = "end_date"
ATTR_GROUP = "group"
ATTR_INCLUDE = "include"
ATTR_LIMIT = "limit"

INCLUDE_OPTIONS = ("totals", "posts", "referrers")
DEFAULT_DAYS = 7

SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Exclusive(ATTR_CONFIG_ENTRY_ID, "site"): cv.string,
            vol.Exclusive(ATTR_DEVICE_ID, "site"): cv.string,
            vol.Optional(ATTR_START_DATE): cv.date,
            vol.Optional(ATTR_END_DATE): cv.date,
            vol.Optional(ATTR_GROUP, default="day"): vol.In(["day", "month"]),
            vol.Optional(ATTR_INCLUDE, default=["totals"]): vol.All(
                cv.ensure_list, [vol.In(INCLUDE_OPTIONS)]
            ),
            vol.Optional(ATTR_LIMIT, default=10): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=MAX_ITEMS_LIMIT)
            ),
        }
    ),
    cv.has_at_least_one_key(ATTR_CONFIG_ENTRY_ID, ATTR_DEVICE_ID),
)


def _entry_from_call(
    hass: HomeAssistant, call: ServiceCall
) -> KokoAnalyticsConfigEntry:
    """Find the loaded site the call targets, by config entry or device."""
    entry_id = call.data.get(ATTR_CONFIG_ENTRY_ID)
    if device_id := call.data.get(ATTR_DEVICE_ID):
        device = dr.async_get(hass).async_get(device_id)
        entry_ids = device.config_entries if device else set()
        entry_id = next(
            (
                candidate
                for candidate in entry_ids
                if (found := hass.config_entries.async_get_entry(candidate))
                and found.domain == DOMAIN
            ),
            None,
        )
    entry = hass.config_entries.async_get_entry(entry_id) if entry_id else None
    if entry is None or entry.domain != DOMAIN:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="site_not_found"
        )
    if entry.state is not ConfigEntryState.LOADED:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="site_not_loaded",
            translation_placeholders={"site": entry.title},
        )
    return entry


async def _async_get_stats(call: ServiceCall) -> ServiceResponse:
    """Statistics of a site over any range, for automations and scripts."""
    entry = _entry_from_call(call.hass, call)
    coordinator = entry.runtime_data
    client = coordinator.client
    today = coordinator.site_now().date()
    end: date = call.data.get(ATTR_END_DATE) or today
    start: date = call.data.get(ATTR_START_DATE) or end - timedelta(
        days=DEFAULT_DAYS - 1
    )
    if start > end:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="invalid_range",
            translation_placeholders={"start": str(start), "end": str(end)},
        )
    include: list[str] = call.data[ATTR_INCLUDE]
    limit: int = call.data[ATTR_LIMIT]
    monthly = call.data[ATTR_GROUP] == "month"

    try:
        stats, posts, referrers = await asyncio.gather(
            client.async_get_stats(start, end, monthly=monthly),
            client.async_get_posts(start, end, limit)
            if "posts" in include
            else asyncio.sleep(0, None),
            client.async_get_referrers(start, end, limit)
            if "referrers" in include
            else asyncio.sleep(0, None),
        )
    except KokoError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="update_failed",
            translation_placeholders={"error": str(err)},
        ) from err

    response: dict[str, Any] = {
        "site": entry.title,
        "url": client.url,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "group": call.data[ATTR_GROUP],
        "stats": [
            {
                "date": row.day.isoformat(),
                "visitors": row.visitors,
                "pageviews": row.pageviews,
            }
            for row in stats
        ],
    }
    if "totals" in include:
        response["totals"] = {
            "visitors": sum(row.visitors for row in stats),
            "pageviews": sum(row.pageviews for row in stats),
        }
    if posts is not None:
        response["posts"] = [
            {
                "title": coordinator.site.name
                if post.path == "/" and post.post_id == 0
                else post.title,
                "url": post.url,
                "visitors": post.visitors,
                "pageviews": post.pageviews,
            }
            for post in posts
        ]
    if referrers is not None:
        response["referrers"] = [
            {
                "referrer": referrer.referrer,
                "url": referrer.url,
                "visitors": referrer.visitors,
                "pageviews": referrer.pageviews,
            }
            for referrer in referrers
        ]
    return response


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the integration actions."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_STATS,
        _async_get_stats,
        schema=SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
