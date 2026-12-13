"""Connectivity sensor of a Koko Analytics site."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import KokoAnalyticsConfigEntry, KokoAnalyticsCoordinator
from .entity import KokoAnalyticsEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KokoAnalyticsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the connectivity sensor."""
    async_add_entities([KokoAnalyticsConnectivity(entry.runtime_data)])


class KokoAnalyticsConnectivity(KokoAnalyticsEntity, BinarySensorEntity):
    """On while the site and its Koko Analytics API answer."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "connection"

    def __init__(self, coordinator: KokoAnalyticsCoordinator) -> None:
        """Set up the sensor."""
        super().__init__(coordinator, "connection")

    @property
    def available(self) -> bool:
        """Always available: being off is the information."""
        return True

    @property
    def is_on(self) -> bool:
        """Whether the last update succeeded."""
        return self.coordinator.last_update_success
