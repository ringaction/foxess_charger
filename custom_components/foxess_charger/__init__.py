"""FoxESS EV Charger integration (status + work mode, no charging control)."""
from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import BLOCK_MODEL, BLOCK_SERIAL, CONF_SLAVE_ID, PLATFORMS
from .coordinator import ChargerInfo, FoxESSChargerCoordinator, FoxESSConfigEntry
from .modbus_client import FoxESSModbusClient, FoxESSModbusError


async def read_charger_info(client: FoxESSModbusClient) -> ChargerInfo:
    """Read model, serial number and firmware version."""
    model = await client.read_ascii(*BLOCK_MODEL)
    serial = await client.read_ascii(*BLOCK_SERIAL)
    fw = (await client.read_registers(0x1001, 1))[0]
    return ChargerInfo(model=model, serial=serial, firmware=f"{fw >> 8}.{fw & 0xFF}")


async def async_setup_entry(hass: HomeAssistant, entry: FoxESSConfigEntry) -> bool:
    """Set up the charger from a config entry."""
    client = FoxESSModbusClient(
        entry.data[CONF_HOST], entry.data[CONF_PORT], entry.data[CONF_SLAVE_ID]
    )
    try:
        info = await read_charger_info(client)
    except FoxESSModbusError as err:
        await client.close()
        raise ConfigEntryNotReady(str(err)) from err

    coordinator = FoxESSChargerCoordinator(hass, entry, client, info)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: FoxESSConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FoxESSConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.client.close()
    return unload_ok
