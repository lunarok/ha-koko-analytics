"""Tests for serving the Lovelace card."""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant

from custom_components.koko_analytics import frontend


def _fake_http(hass: HomeAssistant) -> AsyncMock:
    hass.http = MagicMock()
    hass.http.async_register_static_paths = AsyncMock()
    hass.config.components.add("frontend")
    return hass.http.async_register_static_paths


async def test_card_served_under_a_versioned_path(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    """The URL carries a content hash and the module is loaded once."""
    card = tmp_path / frontend.CARD_FILENAME
    card.write_text("console.log('card v1');")
    register = _fake_http(hass)
    with (
        patch.object(frontend, "CARD_PATH", card),
        patch("homeassistant.components.frontend.add_extra_js_url") as add_js,
    ):
        url = await frontend.async_register_card(hass)
        assert await frontend.async_register_card(hass) == url

    assert url.startswith("/koko_analytics_static/")
    assert url.endswith("/koko-analytics-card.js")
    digest = url.split("/")[2]
    assert len(digest) == 12
    register.assert_awaited_once()
    config = register.await_args.args[0][0]
    assert config.url_path == url
    assert config.path == str(card)
    add_js.assert_called_once_with(hass, url)


async def test_new_card_version_changes_the_url(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    """A different file gives a different URL, so browsers reload it."""
    card = tmp_path / frontend.CARD_FILENAME
    urls = []
    for content in ("v1", "v2"):
        card.write_text(content)
        hass.data.pop(frontend.DATA_CARD_URL, None)
        _fake_http(hass)
        with (
            patch.object(frontend, "CARD_PATH", card),
            patch("homeassistant.components.frontend.add_extra_js_url"),
        ):
            urls.append(await frontend.async_register_card(hass))
    assert urls[0] != urls[1]


async def test_missing_card_file(hass: HomeAssistant, tmp_path: Path, caplog) -> None:
    """A checkout without a built card still loads, with a warning."""
    _fake_http(hass)
    with patch.object(frontend, "CARD_PATH", tmp_path / "missing.js"):
        assert await frontend.async_register_card(hass) is None
    assert "npm run build" in caplog.text


async def test_no_frontend(hass: HomeAssistant) -> None:
    """Without the frontend component nothing is registered."""
    assert await frontend.async_register_card(hass) is None
