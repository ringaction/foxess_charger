"""Binary sensors for the FoxESS EV Charger (read only)."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import FoxESSConfigEntry
from .entity import FoxESSEntity


@dataclass(frozen=True, kw_only=True)
class FoxESSBinaryDescription(BinarySensorEntityDescription):
    """Binary sensor description with a value function."""

    value_fn: Callable[[dict[str, Any]], bool | None]


BINARY_SENSORS: tuple[FoxESSBinaryDescription, ...] = (
    FoxESSBinaryDescription(
        key="plug_connected",
        translation_key="plug_connected",
        device_class=BinarySensorDeviceClass.PLUG,
        value_fn=lambda d: d.get("cc_status") == 1,
    ),
    FoxESSBinaryDescription(
        key="charging",
        translation_key="charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda d: d.get("status") == 3,
    ),
    FoxESSBinaryDescription(
        key="cable_lock",
        translation_key="cable_lock",
        # device_class LOCK means on = unlocked, so invert
        device_class=BinarySensorDeviceClass.LOCK,
        value_fn=lambda d: d.get("lock_status") == 0,
    ),
    FoxESSBinaryDescription(
        key="fault",
        translation_key="fault",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("status") == 6 or bool(d.get("fault_code")),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FoxESSConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(FoxESSBinarySensor(coordinator, d) for d in BINARY_SENSORS)


class FoxESSBinarySensor(FoxESSEntity, BinarySensorEntity):
    """A read-only charger flag."""

    entity_description: FoxESSBinaryDescription

    def __init__(self, coordinator, description: FoxESSBinaryDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self.coordinator.data)
