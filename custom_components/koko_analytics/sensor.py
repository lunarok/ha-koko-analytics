"""Sensors of a Koko Analytics site."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import (
    KokoAnalyticsConfigEntry,
    KokoAnalyticsCoordinator,
    KokoAnalyticsData,
    PeriodTotals,
)
from .entity import KokoAnalyticsEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class KokoSensorDescription(SensorEntityDescription):
    """Describes a Koko Analytics sensor."""

    value_fn: Callable[[KokoAnalyticsData], Any]
    attributes_fn: Callable[[KokoAnalyticsData], dict[str, Any]] | None = None


def _count_sensors(
    period: str,
    getter: Callable[[KokoAnalyticsData], PeriodTotals],
    state_class: SensorStateClass,
    *,
    with_change: bool = False,
    enabled: bool = True,
) -> tuple[KokoSensorDescription, ...]:
    """Visitors and pageviews sensors for one period."""

    def attrs(metric: str) -> Callable[[KokoAnalyticsData], dict[str, Any]] | None:
        if not with_change:
            return None
        return lambda data: {"change": getattr(getter(data), f"{metric}_change")}

    return tuple(
        KokoSensorDescription(
            key=f"{metric}_{period}",
            translation_key=f"{metric}_{period}",
            state_class=state_class,
            entity_registry_enabled_default=enabled,
            value_fn=lambda data, metric=metric: getattr(getter(data), metric),
            attributes_fn=attrs(metric),
        )
        for metric in ("visitors", "pageviews")
    )


SENSORS: tuple[KokoSensorDescription, ...] = (
    *_count_sensors(
        "today", lambda data: data.today, SensorStateClass.TOTAL_INCREASING
    ),
    *_count_sensors(
        "yesterday",
        lambda data: data.yesterday,
        SensorStateClass.MEASUREMENT,
        enabled=False,
    ),
    *_count_sensors(
        "7_days",
        lambda data: data.last_7_days,
        SensorStateClass.MEASUREMENT,
        with_change=True,
    ),
    *_count_sensors(
        "30_days",
        lambda data: data.last_30_days,
        SensorStateClass.MEASUREMENT,
        with_change=True,
    ),
    *_count_sensors(
        "this_month",
        lambda data: data.this_month,
        SensorStateClass.TOTAL_INCREASING,
        enabled=False,
    ),
    KokoSensorDescription(
        key="pageviews_last_hour",
        translation_key="pageviews_last_hour",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.pageviews_last_hour,
    ),
    KokoSensorDescription(
        key="top_post",
        translation_key="top_post",
        value_fn=lambda data: data.posts[0].title if data.posts else None,
        attributes_fn=lambda data: {
            "posts": [
                {
                    "title": post.title,
                    "url": post.url,
                    "visitors": post.visitors,
                    "pageviews": post.pageviews,
                }
                for post in data.posts
            ]
        },
    ),
    KokoSensorDescription(
        key="top_referrer",
        translation_key="top_referrer",
        value_fn=lambda data: data.referrers[0].referrer if data.referrers else None,
        attributes_fn=lambda data: {
            "referrers": [
                {
                    "referrer": referrer.referrer,
                    "url": referrer.url,
                    "visitors": referrer.visitors,
                    "pageviews": referrer.pageviews,
                }
                for referrer in data.referrers
            ]
        },
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KokoAnalyticsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors of one site."""
    coordinator = entry.runtime_data
    async_add_entities(
        KokoAnalyticsSensor(coordinator, description) for description in SENSORS
    )


class KokoAnalyticsSensor(KokoAnalyticsEntity, SensorEntity):
    """A statistic of the site."""

    entity_description: KokoSensorDescription
    # Lists change at every update: keep them out of the recorder database.
    _unrecorded_attributes = frozenset({"posts", "referrers"})

    def __init__(
        self,
        coordinator: KokoAnalyticsCoordinator,
        description: KokoSensorDescription,
    ) -> None:
        """Set up the sensor from its description."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Value computed from the latest update."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Change in % for periods, lists for top sensors."""
        if self.entity_description.attributes_fn is None:
            return None
        return self.entity_description.attributes_fn(self.coordinator.data)
