"""Sensors for the FoxESS EV Charger (read only)."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    ALARM_BITS,
    CP_STATUS,
    EVC_STATUS,
    FAULT_BITS,
    INVALID_U16,
    PHASE_SEQUENCE,
    STOP_REASON,
    WORK_MODE_STATES,
)
from .coordinator import FoxESSConfigEntry
from .entity import FoxESSEntity


def _scaled(key: str, factor: float = 0.1) -> Callable[[dict[str, Any]], float | None]:
    def fn(d: dict[str, Any]) -> float | None:
        raw = d.get(key)
        return None if raw is None or raw == INVALID_U16 else round(raw * factor, 2)

    return fn


def _temperature(key: str) -> Callable[[dict[str, Any]], float | None]:
    def fn(d: dict[str, Any]) -> float | None:
        raw = d.get(key)
        return None if raw is None or raw == INVALID_U16 else round(raw * 0.1 - 50, 1)

    return fn


def _enum(key: str, mapping: dict[int, str]) -> Callable[[dict[str, Any]], str | None]:
    def fn(d: dict[str, Any]) -> str | None:
        raw = d.get(key)
        return None if raw is None else mapping.get(raw, "unknown")

    return fn


def _bits(value: int, names: dict[int, str]) -> list[str]:
    return [name for bit, name in names.items() if value & (1 << bit)]


@dataclass(frozen=True, kw_only=True)
class FoxESSSensorDescription(SensorEntityDescription):
    """Sensor description with a value function."""

    value_fn: Callable[[dict[str, Any]], Any]
    attrs_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None


def _enum_desc(key: str, data_key: str, mapping: dict[int, str], **kw: Any) -> FoxESSSensorDescription:
    return FoxESSSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.ENUM,
        options=[*dict.fromkeys(mapping.values()), "unknown"],
        value_fn=_enum(data_key, mapping),
        **kw,
    )


SENSORS: tuple[FoxESSSensorDescription, ...] = (
    _enum_desc("status", "status", EVC_STATUS),
    _enum_desc("work_mode", "work_mode", WORK_MODE_STATES),
    _enum_desc("stop_reason", "stop_reason", STOP_REASON),
    _enum_desc("cp_status", "cp_status", CP_STATUS, entity_category=EntityCategory.DIAGNOSTIC),
    _enum_desc(
        "phase_sequence", "phase_sequence", PHASE_SEQUENCE,
        entity_category=EntityCategory.DIAGNOSTIC, entity_registry_enabled_default=False,
    ),
    FoxESSSensorDescription(
        key="power",
        translation_key="power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        suggested_display_precision=1,
        value_fn=_scaled("power_raw"),
    ),
    FoxESSSensorDescription(
        key="session_energy",
        translation_key="session_energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=1,
        value_fn=_scaled("session_energy_raw"),
    ),
    FoxESSSensorDescription(
        key="meter_energy",
        translation_key="meter_energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=1,
        value_fn=_scaled("meter_energy_raw"),
    ),
    *(
        FoxESSSensorDescription(
            key=f"current_{p}",
            translation_key=f"current_{p}",
            device_class=SensorDeviceClass.CURRENT,
            state_class=SensorStateClass.MEASUREMENT,
            native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
            suggested_display_precision=1,
            value_fn=_scaled(f"current_{p}_raw"),
        )
        for p in ("l1", "l2", "l3")
    ),
    *(
        FoxESSSensorDescription(
            key=f"voltage_{p}",
            translation_key=f"voltage_{p}",
            device_class=SensorDeviceClass.VOLTAGE,
            state_class=SensorStateClass.MEASUREMENT,
            native_unit_of_measurement=UnitOfElectricPotential.VOLT,
            suggested_display_precision=0,
            entity_category=EntityCategory.DIAGNOSTIC,
            value_fn=_scaled(f"voltage_{p}_raw"),
        )
        for p in ("l1", "l2", "l3")
    ),
    FoxESSSensorDescription(
        key="ambient_temperature",
        translation_key="ambient_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_temperature("ambient_temp_raw"),
    ),
    FoxESSSensorDescription(
        key="port_temperature",
        translation_key="port_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,  # not available on plug versions (0xFFFF)
        value_fn=_temperature("port_temp_raw"),
    ),
    FoxESSSensorDescription(
        key="max_current",
        translation_key="max_current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_scaled("max_current_raw"),
    ),
    FoxESSSensorDescription(
        key="max_power",
        translation_key="max_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_scaled("max_power_raw"),
    ),
    FoxESSSensorDescription(
        key="fault_code",
        translation_key="fault_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("fault_code"),
        attrs_fn=lambda d: {"faults": _bits(d.get("fault_code", 0), FAULT_BITS)},
    ),
    FoxESSSensorDescription(
        key="alarm_code",
        translation_key="alarm_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("alarm_code"),
        attrs_fn=lambda d: {"alarms": _bits(d.get("alarm_code", 0), ALARM_BITS)},
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FoxESSConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator = entry.runtime_data
    async_add_entities(FoxESSSensor(coordinator, desc) for desc in SENSORS)


class FoxESSSensor(FoxESSEntity, SensorEntity):
    """A read-only charger value."""

    entity_description: FoxESSSensorDescription

    def __init__(self, coordinator, description: FoxESSSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)
