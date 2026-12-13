"""Client for the Koko Analytics REST API (plugin version 2.0 or later)."""

from __future__ import annotations

import asyncio
import html
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone, tzinfo
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import aiohttp

from .const import API_NAMESPACE, REQUEST_TIMEOUT


class KokoError(Exception):
    """Base error of the Koko Analytics client."""


class KokoConnectionError(KokoError):
    """The site cannot be reached."""


class KokoRestUnavailableError(KokoError):
    """The site answers, but its WordPress REST API is disabled or blocked."""


class KokoNotInstalledError(KokoError):
    """The WordPress REST API has no Koko Analytics routes."""


class KokoAuthError(KokoError):
    """The credentials are refused (HTTP 401)."""


class KokoForbiddenError(KokoError):
    """The account lacks the view_koko_analytics capability (HTTP 403)."""


class KokoUnsupportedVersionError(KokoError):
    """Koko Analytics is older than 2.0."""


def normalize_url(url: str) -> str:
    """Return the site URL with a scheme and without a trailing slash."""
    url = url.strip()
    if "://" not in url:
        url = f"https://{url}"
    parts = urlsplit(url)
    path = parts.path.rstrip("/")
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}{path}"


def site_unique_id(url: str) -> str:
    """Identify a site by host and path, ignoring scheme, `www.` and slashes."""
    parts = urlsplit(normalize_url(url))
    host = parts.netloc.removeprefix("www.")
    return f"{host}{parts.path}"


@dataclass(frozen=True, slots=True)
class SiteInfo:
    """What the WordPress REST index says about the site."""

    name: str
    timezone: tzinfo
    routes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DayStats:
    """Visitors and pageviews of one day."""

    day: date
    visitors: int
    pageviews: int


@dataclass(frozen=True, slots=True)
class PostStats:
    """Visitors and pageviews of one post or path."""

    title: str
    url: str
    path: str
    post_id: int
    visitors: int
    pageviews: int


@dataclass(frozen=True, slots=True)
class ReferrerStats:
    """Visitors and pageviews coming from one referrer."""

    referrer: str
    url: str
    visitors: int
    pageviews: int


@dataclass(slots=True)
class CallStats:
    """Timing and errors of API calls, for diagnostics."""

    durations_ms: dict[str, float] = field(default_factory=dict)
    last_error: str | None = None


def _int(value: Any) -> int:
    """Koko returns numbers as strings in some routes (/totals)."""
    try:
        return int(value)
    except TypeError, ValueError:
        return 0


def _timezone(index: dict[str, Any]) -> tzinfo:
    """Read the site timezone from the REST index."""
    if name := index.get("timezone_string"):
        try:
            return ZoneInfo(name)
        except ZoneInfoNotFoundError, ValueError:
            pass
    try:
        offset = float(index.get("gmt_offset") or 0)
    except TypeError, ValueError:
        offset = 0.0
    return timezone(timedelta(hours=offset))


class KokoAnalyticsClient:
    """Read statistics of one WordPress site."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        url: str,
        username: str | None = None,
        password: str | None = None,
    ) -> None:
        """Set up the client; no credentials means a public dashboard."""
        self._session = session
        self.url = normalize_url(url)
        self._headers = {"Accept": "application/json"}
        if username:
            self._headers["Authorization"] = aiohttp.encode_basic_auth(
                username, password or ""
            )
        self.call_stats = CallStats()

    @property
    def dashboard_url(self) -> str:
        """URL of the Analytics page of the WordPress admin."""
        return f"{self.url}/wp-admin/index.php?page=koko-analytics"

    async def _request(self, route: str, params: dict[str, Any] | None = None) -> Any:
        """GET a REST route and return its decoded JSON."""
        url = f"{self.url}/wp-json/{route.lstrip('/')}"
        started = time.monotonic()
        try:
            async with self._session.get(
                url,
                params=params,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT.total_seconds()),
                headers=self._headers,
            ) as response:
                if response.status == 401:
                    raise KokoAuthError(f"{route}: credentials refused")
                if response.status == 403:
                    raise KokoForbiddenError(f"{route}: access forbidden")
                if response.status == 404:
                    body = await self._json_or_none(response)
                    if isinstance(body, dict) and body.get("code") == "rest_no_route":
                        raise KokoNotInstalledError(f"{route}: no such route")
                    raise KokoRestUnavailableError(f"{route}: HTTP 404")
                if response.status >= 400:
                    raise KokoConnectionError(f"{route}: HTTP {response.status}")
                body = await self._json_or_none(response)
                if body is None:
                    raise KokoRestUnavailableError(f"{route}: response is not JSON")
                return body
        except (TimeoutError, aiohttp.ClientError) as err:
            raise KokoConnectionError(f"{route}: {err or type(err).__name__}") from err
        finally:
            self.call_stats.durations_ms[route.split("?")[0]] = round(
                (time.monotonic() - started) * 1000, 1
            )

    @staticmethod
    async def _json_or_none(response: aiohttp.ClientResponse) -> Any:
        try:
            return await response.json(content_type=None)
        except ValueError, aiohttp.ContentTypeError:
            return None

    async def async_get_site_info(self) -> SiteInfo:
        """Read the REST index: site name, timezone and Koko routes."""
        index = await self._request("/")
        if not isinstance(index, dict) or "namespaces" not in index:
            raise KokoRestUnavailableError("REST index has no namespaces")
        if API_NAMESPACE not in index["namespaces"]:
            raise KokoNotInstalledError("Koko Analytics namespace not found")
        prefix = f"/{API_NAMESPACE}/"
        routes = tuple(
            sorted(
                route.removeprefix(prefix)
                for route in index.get("routes", {})
                if route.startswith(prefix)
            )
        )
        name = str(index.get("name") or "").strip() or urlsplit(self.url).netloc
        return SiteInfo(name=name, timezone=_timezone(index), routes=routes)

    async def async_get_stats(
        self, start: date, end: date, *, monthly: bool = False
    ) -> list[DayStats]:
        """Visitors and pageviews per day (or per month, dated the 1st)."""
        params: dict[str, Any] = {
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        }
        if monthly:
            params["monthly"] = "true"
        rows = await self._request(f"{API_NAMESPACE}/stats", params)
        return [
            DayStats(
                day=date.fromisoformat(str(row["date"])[:10]),
                visitors=_int(row.get("visitors")),
                pageviews=_int(row.get("pageviews")),
            )
            for row in rows
        ]

    async def async_get_totals(self, start: date, end: date) -> tuple[int, int]:
        """Total visitors and pageviews of a range."""
        body = await self._request(
            f"{API_NAMESPACE}/totals",
            {"start_date": start.isoformat(), "end_date": end.isoformat()},
        )
        return _int(body.get("visitors")), _int(body.get("pageviews"))

    async def async_get_posts(
        self, start: date, end: date, limit: int
    ) -> list[PostStats]:
        """Most viewed posts and paths of a range."""
        rows = await self._request(
            f"{API_NAMESPACE}/posts",
            {
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "limit": limit,
            },
        )
        if rows and not all("path" in row and "label" in row for row in rows):
            raise KokoUnsupportedVersionError("Koko Analytics 2.0 or later required")
        posts = []
        for row in rows:
            path = str(row["path"])
            posts.append(
                PostStats(
                    # WordPress titles come HTML-encoded (&rsquo;, &amp;...).
                    title=html.unescape(str(row.get("label") or path)),
                    url=str(row.get("post_permalink") or f"{self.url}{path}"),
                    path=path,
                    post_id=_int(row.get("post_id")),
                    visitors=_int(row.get("visitors")),
                    pageviews=_int(row.get("pageviews")),
                )
            )
        return posts

    async def async_get_referrers(
        self, start: date, end: date, limit: int
    ) -> list[ReferrerStats]:
        """Main referrers of a range."""
        rows = await self._request(
            f"{API_NAMESPACE}/referrers",
            {
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "limit": limit,
            },
        )
        referrers = []
        for row in rows:
            referrer = str(row.get("url") or row.get("value") or "")
            if not referrer:
                continue
            link = referrer if "://" in referrer else f"https://{referrer}"
            referrers.append(
                ReferrerStats(
                    referrer=referrer,
                    url=link,
                    visitors=_int(row.get("visitors", row.get("unique_hits"))),
                    pageviews=_int(row.get("pageviews", row.get("hits"))),
                )
            )
        return referrers

    async def async_get_realtime(self, since: datetime) -> int:
        """Pageviews recorded since a moment (the plugin defaults to 5 min).

        The plugin validates `since` with PHP strtotime(), which rejects a bare
        Unix timestamp (HTTP 400) but accepts the "@<timestamp>" form.
        """
        body = await self._request(
            f"{API_NAMESPACE}/realtime", {"since": f"@{int(since.timestamp())}"}
        )
        return _int(body)

    async def async_validate(self) -> SiteInfo:
        """Check access and version, as done when a site is added."""
        info = await self.async_get_site_info()
        today = datetime.now(info.timezone).date()
        await asyncio.gather(
            self.async_get_totals(today, today),
            self.async_get_posts(today - timedelta(days=30), today, 1),
        )
        return info
