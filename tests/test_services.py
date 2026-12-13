"""Tests for the koko_analytics.get_stats action."""

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.koko_analytics.const import DOMAIN

from .conftest import mock_site


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _call(hass: HomeAssistant, **data):
    return await hass.services.async_call(
        DOMAIN, "get_stats", data, blocking=True, return_response=True
    )


def _query(koko: AiohttpClientMocker, route: str) -> dict:
    return next(
        call[1].query for call in reversed(koko.mock_calls) if route in str(call[1])
    )


@pytest.mark.usefixtures("frozen_now")
async def test_defaults_to_last_7_days(
    hass: HomeAssistant, koko: AiohttpClientMocker, config_entry
) -> None:
    """Without dates the action covers the last 7 days with totals."""
    await _setup(hass, config_entry)
    response = await _call(hass, config_entry_id=config_entry.entry_id)
    assert response["site"] == "Example Blog"
    assert response["start_date"] == "2026-12-07"
    assert response["end_date"] == "2026-12-13"
    assert response["group"] == "day"
    query = _query(koko, "/stats")
    assert query["start_date"] == "2026-12-07"
    assert "monthly" not in query
    # The fixture answers its whole 60-day series whatever the dates.
    assert response["totals"] == {"visitors": 1830, "pageviews": 3660}
    assert "posts" not in response
    assert "referrers" not in response


@pytest.mark.usefixtures("frozen_now")
async def test_by_device_with_lists_and_months(
    hass: HomeAssistant,
    koko: AiohttpClientMocker,
    config_entry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """A device targets its site; month grouping and lists are passed on."""
    await _setup(hass, config_entry)
    [device] = dr.async_entries_for_config_entry(device_registry, config_entry.entry_id)
    response = await _call(
        hass,
        device_id=device.id,
        start_date="2026-10-01",
        end_date="2026-11-30",
        group="month",
        include=["posts", "referrers"],
        limit=2,
    )
    assert _query(koko, "/stats")["monthly"] == "true"
    assert _query(koko, "/posts") == {
        "start_date": "2026-10-01",
        "end_date": "2026-11-30",
        "limit": "2",
    }
    assert response["group"] == "month"
    assert "totals" not in response
    assert response["posts"][0]["title"] == "Example Blog"
    assert response["posts"][1] == {
        "title": "Growing tomatoes on a balcony",
        "url": "https://example.com/growing-tomatoes-on-a-balcony/",
        "visitors": 20,
        "pageviews": 24,
    }
    assert response["referrers"][0]["url"] == "https://search.example.net"


@pytest.mark.usefixtures("frozen_now", "koko")
async def test_validation_errors(hass: HomeAssistant, config_entry) -> None:
    """Bad targets and ranges are explained."""
    await _setup(hass, config_entry)
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, config_entry_id="missing")
    assert err.value.translation_key == "site_not_found"

    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass,
            config_entry_id=config_entry.entry_id,
            start_date="2026-12-10",
            end_date="2026-12-01",
        )
    assert err.value.translation_key == "invalid_range"

    other = MockConfigEntry(domain=DOMAIN, title="Other", unique_id="other")
    other.add_to_hass(hass)
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, config_entry_id=other.entry_id)
    assert err.value.translation_key == "site_not_loaded"


@pytest.mark.usefixtures("frozen_now")
async def test_api_error(
    hass: HomeAssistant, koko: AiohttpClientMocker, config_entry
) -> None:
    """An unreachable site raises a translated error."""
    await _setup(hass, config_entry)
    mock_site(koko, status=500)
    with pytest.raises(HomeAssistantError) as err:
        await _call(hass, config_entry_id=config_entry.entry_id)
    assert err.value.translation_key == "update_failed"
