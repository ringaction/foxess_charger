"""Data update coordinator for the FoxESS EV Charger."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    BLOCK_ENERGY,
    BLOCK_STATUS,
    BLOCK_WORK_MODE,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .modbus_client import FoxESSModbusClient, FoxESSModbusError

_LOGGER = logging.getLogger(__name__)


@dataclass
class ChargerInfo:
    """Static device information, read once at setup."""

    model: str
    serial: str
    firmware: str


type FoxESSConfigEntry = ConfigEntry[FoxESSChargerCoordinator]


def _u32(hi: int, lo: int) -> int:
    return (hi << 16) | lo


class FoxESSChargerCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the charger."""

    config_entry: FoxESSConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: FoxESSConfigEntry,
        client: FoxESSModbusClient,
        info: ChargerInfo,
    ) -> None:
        self.client = client
        self.info = info
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {info.serial}",
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            status = await self.client.read_registers(*BLOCK_STATUS)
            energy = await self.client.read_registers(*BLOCK_ENERGY)
            work_mode = (await self.client.read_registers(*BLOCK_WORK_MODE))[0]
        except FoxESSModbusError as err:
            raise UpdateFailed(str(err)) from err

        return {
            "device_address": status[0],
            "software_version": status[1],
            "stop_reason": status[2],
            "status": status[3],
            "cp_status": status[4],
            "cc_status": status[5],
            "port_temp_raw": status[6],
            "ambient_temp_raw": status[7],
            "voltage_l1_raw": status[8],
            "voltage_l2_raw": status[9],
            "voltage_l3_raw": status[10],
            "current_l1_raw": status[11],
            "current_l2_raw": status[12],
            "current_l3_raw": status[13],
            "power_raw": status[14],
            "lock_status": status[15],
            "phase_sequence": status[16],
            "max_power_raw": status[17],
            "min_power_raw": status[18],
            "max_current_raw": status[19],
            "min_current_raw": status[20],
            "alarm_code": status[21],
            "meter_energy_raw": _u32(energy[0], energy[1]),
            "session_energy_raw": _u32(energy[2], energy[3]),
            "fault_code": _u32(energy[4], energy[5]),
            "rfid_card": _u32(energy[6], energy[7]),
            "work_mode": work_mode,
        }
