"""Data update coordinator: one grouped update per site."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    DayStats,
    KokoAnalyticsClient,
    KokoAuthError,
    KokoError,
    KokoForbiddenError,
    PostStats,
    ReferrerStats,
    SiteInfo,
)
from .const import (
    CONF_MAX_ITEMS,
    CONF_SCAN_INTERVAL_MINUTES,
    DEFAULT_MAX_ITEMS,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    STATS_HISTORY_DAYS,
    TOP_LISTS_DAYS,
)

_LOGGER = logging.getLogger(__name__)

type KokoAnalyticsConfigEntry = ConfigEntry[KokoAnalyticsCoordinator]


@dataclass(frozen=True, slots=True)
class PeriodTotals:
    """Visitors and pageviews of a period, with the change versus the one before."""

    visitors: int
    pageviews: int
    visitors_change: float | None = None
    pageviews_change: float | None = None


@dataclass(frozen=True, slots=True)
class KokoAnalyticsData:
    """Everything the entities of one site read."""

    site_date: date
    today: PeriodTotals
    yesterday: PeriodTotals
    last_7_days: PeriodTotals
    last_30_days: PeriodTotals
    this_month: PeriodTotals
    pageviews_last_hour: int | None
    posts: list[PostStats]
    referrers: list[ReferrerStats]
    daily: list[DayStats]


def _change(current: int, previous: int) -> float | None:
    """Percentage change; None when the previous period had nothing."""
    if previous == 0:
        return None
    return round((current - previous) * 100 / previous, 1)


def _sum(days: list[DayStats], start: date, end: date) -> tuple[int, int]:
    selected = [day for day in days if start <= day.day <= end]
    return (
        sum(day.visitors for day in selected),
        sum(day.pageviews for day in selected),
    )


def _period(days: list[DayStats], today: date, length: int) -> PeriodTotals:
    """Totals of the last `length` days (today included) and their change."""
    start = today - timedelta(days=length - 1)
    visitors, pageviews = _sum(days, start, today)
    prev_visitors, prev_pageviews = _sum(
        days, start - timedelta(days=length), start - timedelta(days=1)
    )
    return PeriodTotals(
        visitors,
        pageviews,
        _change(visitors, prev_visitors),
        _change(pageviews, prev_pageviews),
    )


def summarize(
    days: list[DayStats],
    today: date,
    pageviews_last_hour: int | None,
    posts: list[PostStats],
    referrers: list[ReferrerStats],
) -> KokoAnalyticsData:
    """Compute every period from one daily series."""
    yesterday = today - timedelta(days=1)
    month = _sum(days, today.replace(day=1), today)
    return KokoAnalyticsData(
        site_date=today,
        today=PeriodTotals(*_sum(days, today, today)),
        yesterday=PeriodTotals(*_sum(days, yesterday, yesterday)),
        last_7_days=_period(days, today, 7),
        last_30_days=_period(days, today, 30),
        this_month=PeriodTotals(*month),
        pageviews_last_hour=pageviews_last_hour,
        posts=posts,
        referrers=referrers,
        daily=days,
    )


class KokoAnalyticsCoordinator(DataUpdateCoordinator[KokoAnalyticsData]):
    """Fetch the statistics of one site in a single grouped update."""

    config_entry: KokoAnalyticsConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: KokoAnalyticsConfigEntry,
        client: KokoAnalyticsClient,
        site: SiteInfo,
    ) -> None:
        """Set up the coordinator with the interval chosen in the options."""
        minutes = entry.options.get(
            CONF_SCAN_INTERVAL_MINUTES, DEFAULT_SCAN_INTERVAL_MINUTES
        )
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {site.name}",
            update_interval=timedelta(minutes=minutes),
        )
        self.client = client
        self.site = site

    @property
    def max_items(self) -> int:
        """How many posts and referrers to keep."""
        return self.config_entry.options.get(CONF_MAX_ITEMS, DEFAULT_MAX_ITEMS)

    def site_now(self) -> datetime:
        """Current time in the site timezone (Koko dates follow it)."""
        return dt_util.utcnow().astimezone(self.site.timezone)

    async def _async_get_realtime(self, since: datetime) -> int | None:
        """Realtime count; its failure must not hide the other statistics."""
        try:
            return await self.client.async_get_realtime(since)
        except KokoAuthError, KokoForbiddenError:
            raise
        except KokoError as err:
            self.client.call_stats.last_error = repr(err)
            _LOGGER.warning("Realtime pageviews unavailable: %s", err)
            return None

    async def _async_update_data(self) -> KokoAnalyticsData:
        now = self.site_now()
        today = now.date()
        top_start = today - timedelta(days=TOP_LISTS_DAYS - 1)
        try:
            days, posts, referrers, realtime = await asyncio.gather(
                self.client.async_get_stats(
                    today - timedelta(days=STATS_HISTORY_DAYS - 1), today
                ),
                self.client.async_get_posts(top_start, today, self.max_items),
                self.client.async_get_referrers(top_start, today, self.max_items),
                self._async_get_realtime(now - timedelta(hours=1)),
            )
        except (KokoAuthError, KokoForbiddenError) as err:
            self.client.call_stats.last_error = repr(err)
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="auth_failed"
            ) from err
        except KokoError as err:
            self.client.call_stats.last_error = repr(err)
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        # The home page comes as the bare path "/": show the site name instead.
        posts = [
            replace(post, title=self.site.name)
            if post.path == "/" and post.post_id == 0
            else post
            for post in posts
        ]
        return summarize(days, today, realtime, posts, referrers)
