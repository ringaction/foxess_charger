"""Constants for the FoxESS EV Charger integration (Modbus TCP Protocol V1.6)."""
from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "foxess_charger"
MANUFACTURER = "FoxESS"

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.SELECT]

CONF_SLAVE_ID = "slave_id"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_PORT = 502
DEFAULT_SLAVE_ID = 1
DEFAULT_SCAN_INTERVAL = 10  # s
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 300

# ── Read-only registers ───────────────────────────────────────────────────────
# Read in blocks. NOTE: 0x3007–0x3009 (OTA) reject reads with exception 0x02,
# so the config area must never be read as one 12-register block.
BLOCK_STATUS = (0x1000, 22)   # 0x1000–0x1015
BLOCK_ENERGY = (0x1016, 8)    # 0x1016–0x101D: current energy, session energy, fault, rfid (UINT32 each)
BLOCK_MODEL = (0x101E, 4)     # ASCII, 8 bytes
BLOCK_SERIAL = (0x1022, 16)   # ASCII, 32 bytes
BLOCK_WORK_MODE = (0x3000, 1)

# ── Writable register (the only one this integration writes) ────────────────
REG_WORK_MODE = 0x3000  # R/W, written with FC 0x10

WORK_MODE_CONTROLLED = 0
WORK_MODE_PLUG_AND_CHARGE = 1
WORK_MODE_LOCKED = 2

# Options offered in the select entity. "Locked" is shown as state only and
# deliberately not selectable (no charging control via this integration).
WORK_MODE_OPTIONS: dict[int, str] = {
    WORK_MODE_CONTROLLED: "controlled",
    WORK_MODE_PLUG_AND_CHARGE: "plug_and_charge",
}
WORK_MODE_STATES: dict[int, str] = {**WORK_MODE_OPTIONS, WORK_MODE_LOCKED: "locked"}

EVC_STATUS: dict[int, str] = {
    0: "idle",
    1: "connected",
    2: "starting",
    3: "charging",
    4: "paused",
    5: "finished",
    6: "fault",
    7: "reserved",
    8: "locked",
}

CP_STATUS: dict[int, str] = {0: "fault", 1: "12v", 2: "9v", 3: "6v"}

PHASE_SEQUENCE: dict[int, str] = {0: "three_phase", 1: "l2", 2: "l3", 3: "reserved"}

STOP_REASON: dict[int, str] = {
    0: "none", 1: "command", 2: "time_completed", 3: "s2_timeout",
    4: "pause_timeout", 5: "emergency_stop", 6: "cp_abnormal",
    7: "connector_abnormal", 8: "ac_contactor", 9: "electronic_lock",
    10: "card_reader", 11: "overcurrent", 12: "overvoltage", 13: "undervoltage",
    14: "port_overtemperature", 15: "leakage_current", 16: "n_line_reversed",
    17: "frequency", 18: "stop_button", 19: "circuit_breaker", 20: "phase_loss",
    21: "pe_abnormal", 22: "external_meter", 23: "ambient_overtemperature",
    24: "metering_chip", 25: "access_control", 26: "pbox_phase_switch",
    27: "energy_reached",
}

FAULT_BITS: dict[int, str] = {
    0: "Emergency stop", 1: "Overvoltage", 2: "Undervoltage", 3: "Overcurrent",
    4: "Charging port temperature", 5: "PE grounding", 6: "Leakage current",
    7: "Frequency", 8: "CP", 9: "Connector", 10: "AC contactor",
    11: "Electronic lock", 12: "Breaker", 13: "CC",
    14: "External meter communication", 15: "Metering chip",
    16: "Environment temperature", 17: "Access control",
}

ALARM_BITS: dict[int, str] = {0: "Card reader", 1: "Phase cutting box", 2: "Phase loss"}

INVALID_U16 = 0xFFFF
