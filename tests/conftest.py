"""Shared fixtures for the Koko Analytics tests."""

import json
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.koko_analytics.const import CONF_PUBLIC, DOMAIN

FIXTURES = Path(__file__).parent / "fixtures"
SITE = "https://example.com"
API = f"{SITE}/wp-json/koko-analytics/v1"
# 10:00 in Paris, where the fixture site lives.
NOW = "2026-12-13 09:00:00+00:00"

ENTRY_DATA = {
    CONF_URL: SITE,
    CONF_PUBLIC: False,
    CONF_USERNAME: "stats-reader",
    CONF_PASSWORD: "abcd efgh ijkl mnop qrst uvwx",
}


def load_fixture(name: str) -> Any:
    """Read a JSON fixture."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load integrations from custom_components."""
    return


@pytest.fixture
def frozen_now(freezer) -> Generator[Any]:
    """Freeze time on the day the fixtures were made for."""
    freezer.move_to(NOW)
    return freezer


def mock_site(
    aioclient_mock: AiohttpClientMocker,
    *,
    index: str = "wp_json.json",
    posts: str = "posts.json",
    status: int = 200,
) -> None:
    """Answer every route of the fixture site."""
    aioclient_mock.clear_requests()
    if status != 200:
        aioclient_mock.get(f"{SITE}/wp-json/", status=status)
        aioclient_mock.get(f"{API}/stats", status=status)
        aioclient_mock.get(f"{API}/totals", status=status)
        aioclient_mock.get(f"{API}/posts", status=status)
        aioclient_mock.get(f"{API}/referrers", status=status)
        aioclient_mock.get(f"{API}/realtime", status=status)
        return
    aioclient_mock.get(f"{SITE}/wp-json/", json=load_fixture(index))
    aioclient_mock.get(f"{API}/stats", json=load_fixture("stats.json"))
    aioclient_mock.get(f"{API}/totals", json=load_fixture("totals.json"))
    aioclient_mock.get(f"{API}/posts", json=load_fixture(posts))
    aioclient_mock.get(f"{API}/referrers", json=load_fixture("referrers.json"))
    aioclient_mock.get(f"{API}/realtime", text="12")


@pytest.fixture
def koko(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """A working fixture site."""
    mock_site(aioclient_mock)
    return aioclient_mock


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """Config entry of the fixture site."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Example Blog",
        unique_id="example.com",
        data=dict(ENTRY_DATA),
    )
