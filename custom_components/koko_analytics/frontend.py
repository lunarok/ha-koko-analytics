"""Serve and register the bundled Lovelace card."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD_FILENAME = "koko-analytics-card.js"
CARD_PATH = Path(__file__).parent / "dist" / CARD_FILENAME
STATIC_URL_PREFIX = f"/{DOMAIN}_static"
DATA_CARD_URL = f"{DOMAIN}_card_url"


def _file_hash(path: Path) -> str | None:
    """Short content hash, so each new card version bypasses browser caches."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    except OSError:
        return None


async def async_register_card(hass: HomeAssistant) -> str | None:
    """Serve the card under a versioned path and load it in every dashboard.

    Returns the card URL, or None when the card cannot be served: no
    frontend (minimal installs) or no built file (a git checkout without
    `npm run build`).
    """
    if url := hass.data.get(DATA_CARD_URL):
        return url
    if "frontend" not in hass.config.components or not hasattr(hass, "http"):
        _LOGGER.debug("Frontend not loaded: the Koko Analytics card is not served")
        return None
    digest = await hass.async_add_executor_job(_file_hash, CARD_PATH)
    if digest is None:
        _LOGGER.warning(
            "Koko Analytics card not found at %s; install a release zip or run "
            "`npm run build` in frontend/",
            CARD_PATH,
        )
        return None

    # Imported here: these components are after_dependencies, not dependencies.
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    url = f"{STATIC_URL_PREFIX}/{digest}/{CARD_FILENAME}"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(url, str(CARD_PATH), cache_headers=True)]
    )
    add_extra_js_url(hass, url)
    hass.data[DATA_CARD_URL] = url
    return url
