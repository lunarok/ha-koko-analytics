"""Tests for the websocket commands used by the card."""

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from .conftest import mock_site


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.usefixtures("frozen_now", "koko")
async def test_entries(hass: HomeAssistant, hass_ws_client, config_entry) -> None:
    """The editor lists the loaded sites."""
    await _setup(hass, config_entry)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "koko_analytics/entries"})
    response = await client.receive_json()
    assert response["result"] == [
        {"entry_id": config_entry.entry_id, "title": "Example Blog"}
    ]


@pytest.mark.usefixtures("frozen_now")
async def test_stats_from_coordinator(
    hass: HomeAssistant, hass_ws_client, koko: AiohttpClientMocker, config_entry
) -> None:
    """Up to 60 days come from the last update, without a new API call."""
    await _setup(hass, config_entry)
    calls = len(koko.mock_calls)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "koko_analytics/stats", "entry_id": config_entry.entry_id, "days": 7}
    )
    result = (await client.receive_json())["result"]
    assert len(koko.mock_calls) == calls
    assert result["title"] == "Example Blog"
    assert result["url"] == "https://example.com"
    assert result["site_date"] == "2026-12-13"
    assert [day["date"] for day in result["days"]][-1] == "2026-12-13"
    assert len(result["days"]) == 7
    assert result["days"][-1] == {
        "date": "2026-12-13",
        "visitors": 60,
        "pageviews": 120,
    }
    assert result["entities"]["visitors_today"] == "sensor.example_blog_visitors_today"
    assert result["entities"]["top_post"] == "sensor.example_blog_top_post_7_days"
    assert result["entities"]["connection"] == "binary_sensor.example_blog_connection"


@pytest.mark.usefixtures("frozen_now")
async def test_stats_90_days_reads_the_api(
    hass: HomeAssistant, hass_ws_client, koko: AiohttpClientMocker, config_entry
) -> None:
    """Longer periods than the coordinator keeps are read on demand."""
    await _setup(hass, config_entry)
    calls = len(koko.mock_calls)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "koko_analytics/stats", "entry_id": config_entry.entry_id, "days": 90}
    )
    response = await client.receive_json()
    assert response["success"]
    assert len(koko.mock_calls) == calls + 1
    assert koko.mock_calls[-1][1].query["start_date"] == "2026-09-15"

    mock_site(koko, status=500)
    await client.send_json_auto_id(
        {"type": "koko_analytics/stats", "entry_id": config_entry.entry_id, "days": 90}
    )
    response = await client.receive_json()
    assert response["error"]["code"] == "fetch_failed"


@pytest.mark.usefixtures("frozen_now", "koko")
async def test_stats_errors(hass: HomeAssistant, hass_ws_client, config_entry) -> None:
    """Unknown sites and invalid periods are refused."""
    await _setup(hass, config_entry)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "koko_analytics/stats", "entry_id": "missing"}
    )
    assert (await client.receive_json())["error"]["code"] == "not_found"
    await client.send_json_auto_id(
        {"type": "koko_analytics/stats", "entry_id": config_entry.entry_id, "days": 12}
    )
    assert (await client.receive_json())["error"]["code"] == "invalid_format"
