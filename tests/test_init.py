"""Smoke tests for the integration package."""

import json
import re
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from custom_components.koko_analytics.const import DOMAIN

INTEGRATION_DIR = Path(__file__).parents[1] / "custom_components" / DOMAIN
SEMVER = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?$")


def test_manifest_matches_domain() -> None:
    """The manifest domain and version are valid."""
    manifest = json.loads((INTEGRATION_DIR / "manifest.json").read_text())
    assert manifest["domain"] == DOMAIN
    assert SEMVER.match(manifest["version"])


async def test_integration_is_discovered(hass: HomeAssistant) -> None:
    """Home Assistant finds the custom integration."""
    integration = await async_get_integration(hass, DOMAIN)
    assert integration.domain == DOMAIN
    assert not integration.is_built_in


def test_brand_images_present() -> None:
    """The local brand images that Home Assistant 2026.3+ reads are shipped."""
    brand = INTEGRATION_DIR / "brand"
    for name in ("icon.png", "icon@2x.png", "logo.png", "logo@2x.png"):
        assert (brand / name).is_file(), name
