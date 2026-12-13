"""Tests for the sensors and the connectivity binary sensor."""

from datetime import timedelta

import pytest
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.koko_analytics.const import DOMAIN

from .conftest import mock_site

# The fixture series gives day N of 60 N visitors and 2N pageviews;
# day 60 is 2026-12-13, the frozen "today".
EXPECTED = {
    "sensor.example_blog_visitors_today": "60",
    "sensor.example_blog_pageviews_today": "120",
    "sensor.example_blog_visitors_7_days": "399",
    "sensor.example_blog_pageviews_7_days": "798",
    "sensor.example_blog_visitors_30_days": "1365",
    "sensor.example_blog_pageviews_30_days": "2730",
    "sensor.example_blog_pageviews_last_hour": "12",
    "sensor.example_blog_top_post_7_days": "Example Blog",
    "sensor.example_blog_top_referrer_7_days": "search.example.net",
    "binary_sensor.example_blog_connection": STATE_ON,
}


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.usefixtures("frozen_now", "koko")
async def test_sensors(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """Every period is computed from one daily series."""
    await _setup(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED
    for entity_id, state in EXPECTED.items():
        assert hass.states.get(entity_id).state == state, entity_id

    seven = hass.states.get("sensor.example_blog_visitors_7_days")
    assert seven.attributes["change"] == 14.0
    assert seven.attributes["unit_of_measurement"] == "visitors"
    assert seven.attributes["state_class"] == "measurement"
    today = hass.states.get("sensor.example_blog_visitors_today")
    assert today.attributes["state_class"] == "total_increasing"
    thirty = hass.states.get("sensor.example_blog_pageviews_30_days")
    assert thirty.attributes["change"] == 193.5

    posts = hass.states.get("sensor.example_blog_top_post_7_days").attributes["posts"]
    assert posts[0] == {
        "title": "Example Blog",
        "url": "https://example.com/",
        "visitors": 30,
        "pageviews": 41,
    }
    assert posts[1]["title"] == "Growing tomatoes on a balcony"
    referrers = hass.states.get("sensor.example_blog_top_referrer_7_days").attributes[
        "referrers"
    ]
    assert referrers[1]["url"] == "https://github.com/example/project"


@pytest.mark.usefixtures("frozen_now", "koko")
async def test_optional_sensors_disabled(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Yesterday and this-month sensors exist but start disabled."""
    await _setup(hass, config_entry)
    for key in ("visitors_yesterday", "pageviews_this_month"):
        entity_id = entity_registry.async_get_entity_id(
            "sensor", DOMAIN, f"example.com_{key}"
        )
        assert entity_registry.async_get(entity_id).disabled_by is not None


@pytest.mark.usefixtures("frozen_now", "koko")
async def test_optional_sensor_values(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Enabled, yesterday and this month have their own values."""
    for key in ("visitors_yesterday", "visitors_this_month"):
        entity_registry.async_get_or_create(
            "sensor",
            DOMAIN,
            f"example.com_{key}",
            suggested_object_id=f"example_blog_{key}",
            disabled_by=None,
        )
    await _setup(hass, config_entry)
    assert hass.states.get("sensor.example_blog_visitors_yesterday").state == "59"
    # 1 to 13 December are days 48 to 60 of the series.
    assert hass.states.get("sensor.example_blog_visitors_this_month").state == "702"


async def test_day_change_resets_today(
    hass: HomeAssistant,
    frozen_now,
    koko: AiohttpClientMocker,
    config_entry: MockConfigEntry,
) -> None:
    """At midnight, site time, today's counters start again from 0."""
    await _setup(hass, config_entry)
    assert hass.states.get("sensor.example_blog_visitors_today").state == "60"

    # 00:30 on 14 December in Paris: the series has no data for that day yet.
    frozen_now.move_to("2026-12-13 23:30:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("sensor.example_blog_visitors_today").state == "0"
    assert hass.states.get("sensor.example_blog_visitors_7_days").state == str(
        sum(range(55, 61))
    )


async def test_connection_lost(
    hass: HomeAssistant,
    frozen_now,
    aioclient_mock: AiohttpClientMocker,
    config_entry: MockConfigEntry,
) -> None:
    """When the site stops answering, the connection sensor turns off."""
    mock_site(aioclient_mock)
    await _setup(hass, config_entry)

    mock_site(aioclient_mock, status=500)
    frozen_now.tick(timedelta(minutes=6))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("binary_sensor.example_blog_connection").state == STATE_OFF
    assert hass.states.get("sensor.example_blog_visitors_today").state == "unavailable"


async def test_revoked_password_starts_reauth(
    hass: HomeAssistant,
    frozen_now,
    aioclient_mock: AiohttpClientMocker,
    config_entry: MockConfigEntry,
) -> None:
    """A 401 during updates asks the user for a new application password."""
    mock_site(aioclient_mock)
    await _setup(hass, config_entry)

    mock_site(aioclient_mock, status=401)
    frozen_now.tick(timedelta(minutes=6))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    flows = hass.config_entries.flow.async_progress()
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]


async def test_setup_retries_when_offline(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry
) -> None:
    """An unreachable site is retried later."""
    mock_site(aioclient_mock, status=500)
    await _setup(hass, config_entry)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload(hass: HomeAssistant, frozen_now, koko, config_entry) -> None:
    """The entry unloads cleanly."""
    await _setup(hass, config_entry)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.NOT_LOADED


async def test_realtime_failure_keeps_other_sensors(
    hass: HomeAssistant,
    frozen_now,
    aioclient_mock: AiohttpClientMocker,
    config_entry: MockConfigEntry,
) -> None:
    """A /realtime error only leaves the last-hour sensor unknown."""
    mock_site(aioclient_mock)
    aioclient_mock._mocks = [
        mock for mock in aioclient_mock._mocks if "realtime" not in str(mock._url)
    ]
    aioclient_mock.get(
        "https://example.com/wp-json/koko-analytics/v1/realtime",
        status=400,
        json={"code": "rest_invalid_param"},
    )
    await _setup(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.example_blog_visitors_today").state == "60"
    assert hass.states.get("sensor.example_blog_pageviews_last_hour").state == "unknown"
