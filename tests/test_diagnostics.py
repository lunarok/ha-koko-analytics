"""Tests for diagnostics."""

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)


async def test_diagnostics(
    hass: HomeAssistant, hass_client, koko, config_entry
) -> None:
    """Diagnostics show the API state and never the credentials."""
    assert await async_setup_component(hass, "diagnostics", {})
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    result = await get_diagnostics_for_config_entry(hass, hass_client, config_entry)
    assert result["entry"]["data"]["password"] == "**REDACTED**"
    assert result["entry"]["data"]["username"] == "**REDACTED**"
    assert "abcd" not in str(result)
    assert result["site"]["timezone"] == "Europe/Paris"
    assert "stats" in result["site"]["routes"]
    assert result["api"]["last_update_success"] is True
    assert result["data"]["days"] == 60
    assert result["data"]["posts"] == 3
