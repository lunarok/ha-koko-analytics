"""Base entity for Koko Analytics."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import KokoAnalyticsCoordinator


class KokoAnalyticsEntity(CoordinatorEntity[KokoAnalyticsCoordinator]):
    """An entity of the device that stands for one site."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: KokoAnalyticsCoordinator, key: str) -> None:
        """Attach the entity to the site device."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name=entry.title,
            manufacturer="Koko Analytics",
            model="WordPress",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=coordinator.client.dashboard_url,
        )
