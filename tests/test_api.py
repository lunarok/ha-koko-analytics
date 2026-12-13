"""Tests for the API client."""

from datetime import date, datetime, timedelta

import aiohttp
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.koko_analytics.api import (
    KokoAnalyticsClient,
    KokoAuthError,
    KokoConnectionError,
    KokoForbiddenError,
    KokoNotInstalledError,
    KokoRestUnavailableError,
    KokoUnsupportedVersionError,
    normalize_url,
    site_unique_id,
)

from .conftest import API, SITE, load_fixture, mock_site

DAY = date(2026, 12, 13)


@pytest.mark.parametrize(
    ("url", "normalized", "unique_id"),
    [
        ("https://example.com/", "https://example.com", "example.com"),
        ("example.com", "https://example.com", "example.com"),
        ("https://www.Example.com", "https://www.example.com", "example.com"),
        (
            "http://blog.example.org/news/",
            "http://blog.example.org/news",
            "blog.example.org/news",
        ),
    ],
)
def test_url_helpers(url: str, normalized: str, unique_id: str) -> None:
    """URLs are normalized and sites identified without www or slash."""
    assert normalize_url(url) == normalized
    assert site_unique_id(url) == unique_id


def _client(hass: HomeAssistant) -> KokoAnalyticsClient:
    return KokoAnalyticsClient(async_get_clientsession(hass), SITE, "user", "pass")


async def test_reads_every_route(
    hass: HomeAssistant, koko: AiohttpClientMocker
) -> None:
    """Responses are parsed, strings are cast and dates are sent."""
    client = _client(hass)
    site = await client.async_get_site_info()
    assert site.name == "Example Blog"
    assert str(site.timezone) == "Europe/Paris"
    assert site.routes == ("posts", "realtime", "referrers", "stats", "totals")

    assert await client.async_get_totals(DAY, DAY) == (60, 120)
    days = await client.async_get_stats(DAY - timedelta(days=59), DAY)
    assert len(days) == 60
    assert days[-1].day == DAY

    posts = await client.async_get_posts(DAY, DAY, 3)
    assert posts[1].title == "Growing tomatoes on a balcony"
    assert posts[0].path == "/"
    assert posts[2].title == "A week of sourdough & rye\u2019s secrets"

    referrers = await client.async_get_referrers(DAY, DAY, 3)
    assert referrers[0].url == "https://search.example.net"
    assert referrers[0].visitors == 21

    since = datetime(2026, 12, 13, 9, 0)
    assert await client.async_get_realtime(since) == 12

    queries = {str(call[1].path): call[1].query for call in koko.mock_calls}
    assert queries["/wp-json/koko-analytics/v1/stats"]["start_date"] == "2026-10-15"
    assert queries["/wp-json/koko-analytics/v1/posts"]["limit"] == "3"
    # strtotime() in the plugin rejects a bare timestamp: send "@<timestamp>".
    assert queries["/wp-json/koko-analytics/v1/realtime"]["since"] == (
        f"@{int(since.timestamp())}"
    )
    assert set(client.call_stats.durations_ms) >= {"/", "koko-analytics/v1/stats"}


async def test_old_koko_version(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Posts without path and label come from Koko Analytics 1.x."""
    mock_site(aioclient_mock, posts="posts_v1.json")
    with pytest.raises(KokoUnsupportedVersionError):
        await _client(hass).async_validate()


async def test_namespace_missing(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A REST index without the Koko namespace means the plugin is missing."""
    mock_site(aioclient_mock, index="wp_json_no_koko.json")
    with pytest.raises(KokoNotInstalledError):
        await _client(hass).async_get_site_info()


@pytest.mark.parametrize(
    ("kwargs", "error"),
    [
        ({"status": 401}, KokoAuthError),
        ({"status": 403}, KokoForbiddenError),
        ({"status": 500}, KokoConnectionError),
        ({"status": 404}, KokoRestUnavailableError),
        ({"json": {"code": "rest_no_route"}, "status": 404}, KokoNotInstalledError),
        ({"text": "<html>blocked</html>"}, KokoRestUnavailableError),
        ({"exc": aiohttp.ClientError()}, KokoConnectionError),
        ({"exc": TimeoutError()}, KokoConnectionError),
    ],
)
async def test_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, kwargs, error
) -> None:
    """HTTP and network failures map to distinct errors."""
    aioclient_mock.get(f"{API}/totals", **kwargs)
    with pytest.raises(error):
        await _client(hass).async_get_totals(DAY, DAY)


async def test_public_dashboard_sends_no_auth(
    hass: HomeAssistant, koko: AiohttpClientMocker
) -> None:
    """Without a username the client works anonymously."""
    client = KokoAnalyticsClient(async_get_clientsession(hass), SITE)
    assert await client.async_get_totals(DAY, DAY) == (60, 120)
    assert load_fixture("totals.json")["visitors"] == "60"
