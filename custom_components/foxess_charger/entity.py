"""Base entity for the FoxESS EV Charger."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import FoxESSChargerCoordinator


class FoxESSEntity(CoordinatorEntity[FoxESSChargerCoordinator]):
    """Common device info and unique id."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FoxESSChargerCoordinator, key: str) -> None:
        super().__init__(coordinator)
        info = coordinator.info
        self._attr_unique_id = f"{info.serial}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, info.serial)},
            manufacturer=MANUFACTURER,
            model=info.model,
            serial_number=info.serial,
            sw_version=info.firmware,
            name="FoxESS Wallbox",
        )
