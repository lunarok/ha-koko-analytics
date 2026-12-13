"""Tests for the config flow."""

from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.koko_analytics.const import (
    CONF_MAX_ITEMS,
    CONF_PUBLIC,
    CONF_SCAN_INTERVAL_MINUTES,
    DOMAIN,
)

from .conftest import ENTRY_DATA, SITE, mock_site

USER_INPUT = {
    CONF_URL: "https://example.com/",
    CONF_PUBLIC: False,
    CONF_USERNAME: "stats-reader",
    CONF_PASSWORD: "abcd efgh ijkl mnop qrst uvwx",
}


@pytest.fixture(autouse=True)
def no_setup():
    """Do not set up the entry created by the flow."""
    with patch("custom_components.koko_analytics.async_setup_entry", return_value=True):
        yield


async def test_user_flow(hass: HomeAssistant, koko: AiohttpClientMocker) -> None:
    """A site is added with its WordPress name as title."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Example Blog"
    assert result["data"] == {**USER_INPUT, CONF_URL: SITE}
    assert result["result"].unique_id == "example.com"


async def test_public_dashboard(hass: HomeAssistant, aioclient_mock) -> None:
    """A public dashboard needs no account and stores none."""
    mock_site(aioclient_mock)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: SITE, CONF_PUBLIC: True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_URL: SITE, CONF_PUBLIC: True}


async def test_credentials_required(hass: HomeAssistant, koko) -> None:
    """A private dashboard needs a username and an application password."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: SITE, CONF_PUBLIC: False}
    )
    assert result["errors"] == {"base": "credentials_required"}


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, "invalid_auth"),
        (403, "forbidden"),
        (500, "cannot_connect"),
        (404, "rest_unavailable"),
    ],
)
async def test_user_flow_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status: int, error: str
) -> None:
    """Each failure shows its own error, and the flow can then succeed."""
    mock_site(aioclient_mock, status=status)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    mock_site(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    ("kwargs", "error"),
    [
        ({"index": "wp_json_no_koko.json"}, "koko_not_found"),
        ({"posts": "posts_v1.json"}, "unsupported_version"),
    ],
)
async def test_plugin_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, kwargs, error: str
) -> None:
    """A missing or too old plugin is reported."""
    mock_site(aioclient_mock, **kwargs)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["errors"] == {"base": error}


async def test_already_configured(
    hass: HomeAssistant, koko, config_entry: MockConfigEntry
) -> None:
    """The same site cannot be added twice, even written differently."""
    config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER_INPUT, CONF_URL: "http://www.example.com/"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry
) -> None:
    """A revoked application password is replaced."""
    config_entry.add_to_hass(hass)
    result = await config_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"

    mock_site(aioclient_mock, status=401)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USERNAME: "stats-reader", CONF_PASSWORD: "bad"}
    )
    assert result["errors"] == {"base": "invalid_auth"}

    mock_site(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USERNAME: "stats-reader", CONF_PASSWORD: "new one"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert config_entry.data[CONF_PASSWORD] == "new one"


async def test_reconfigure(hass: HomeAssistant, koko, config_entry) -> None:
    """The URL and account of a site can be changed."""
    config_entry.add_to_hass(hass)
    result = await config_entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {**ENTRY_DATA, CONF_URL: "example.com/", CONF_USERNAME: "other"},
    )
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.data[CONF_URL] == SITE
    assert config_entry.data[CONF_USERNAME] == "other"


async def test_reconfigure_other_site(hass: HomeAssistant, koko, config_entry) -> None:
    """Reconfiguring cannot switch to another site."""
    config_entry.add_to_hass(hass)
    result = await config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**ENTRY_DATA, CONF_URL: "https://blog.example.org"}
    )
    assert result["reason"] == "wrong_site"


async def test_options(hass: HomeAssistant, config_entry) -> None:
    """Interval and list size are options."""
    config_entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCAN_INTERVAL_MINUTES: 2.0, CONF_MAX_ITEMS: 5.0}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert config_entry.options == {CONF_SCAN_INTERVAL_MINUTES: 2, CONF_MAX_ITEMS: 5}
