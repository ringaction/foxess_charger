"""Work mode select – the only thing this integration writes to the charger."""
from __future__ import annotations

import asyncio
import logging

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, REG_WORK_MODE, WORK_MODE_OPTIONS
from .coordinator import FoxESSConfigEntry
from .entity import FoxESSEntity
from .modbus_client import FoxESSModbusError, FoxESSModbusException

_LOGGER = logging.getLogger(__name__)

OPTION_TO_VALUE = {v: k for k, v in WORK_MODE_OPTIONS.items()}
VERIFY_DELAY = 1.0  # s


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FoxESSConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the work mode select."""
    async_add_entities([FoxESSWorkModeSelect(entry.runtime_data)])


class FoxESSWorkModeSelect(FoxESSEntity, SelectEntity):
    """Controlled / Plug & Charge."""

    _attr_translation_key = "work_mode_select"
    _attr_options = list(WORK_MODE_OPTIONS.values())

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "work_mode_select")

    @property
    def current_option(self) -> str | None:
        # "locked" (2) is not selectable -> shown as unknown here, see sensor "work_mode"
        return WORK_MODE_OPTIONS.get(self.coordinator.data.get("work_mode"))

    async def async_select_option(self, option: str) -> None:
        value = OPTION_TO_VALUE[option]
        client = self.coordinator.client
        _LOGGER.info("Setting work mode of %s to %s (%d)", self.coordinator.info.serial, option, value)
        try:
            await client.write_register(REG_WORK_MODE, value)
            await asyncio.sleep(VERIFY_DELAY)
            actual = (await client.read_registers(REG_WORK_MODE, 1))[0]
        except FoxESSModbusException as err:
            # Observed on A011KP1 FW 1.9, both answered with exception 0x03 ("illegal data value"):
            # - while a vehicle is plugged in (same as in the Fox app), even with ModbusTCP control
            # - every write while the control source in the Fox app is "FoxCloud"
            if err.code == 0x03:
                plugged = self.coordinator.data.get("cc_status") == 1
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="plug_connected" if plugged else "write_rejected",
                ) from err
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        except FoxESSModbusError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        finally:
            await self.coordinator.async_request_refresh()
        if actual != value:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="not_applied",
                translation_placeholders={"requested": option, "actual": str(actual)},
            )
