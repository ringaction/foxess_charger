# FoxESS EV Charger – Home Assistant

Custom integration for FoxESS EV chargers (A011 / A022 / A7300 series) via **Modbus TCP** (FoxESS EV Charger Modbus TCP Protocol V1.6).

**Scope (deliberately small):**

- shows status and measurements of the charger
- switches the **work mode** between *Controlled* and *Plug & Charge*
- **no charging control** – it never starts/stops charging, never sets current or power limits, never switches phases, never locks the charger. That is left to the energy manager (e.g. evcc).

## Requirements

1. **Fox app → control source = `ModbusTCP`.**
   While the charger is set to *FoxCloud*, it answers *every* Modbus write with exception `0x03` (illegal data value). Reading works in both modes.
   Even with ModbusTCP the **work mode can only be changed while no vehicle is plugged in** (same restriction as in the Fox app; also exception `0x03`).
2. **Only one Modbus client.** The charger accepts a single Modbus TCP connection. If evcc already talks to the charger, enable evcc's Modbus proxy and point this integration at the proxy instead of the charger:

   ```yaml
   # evcc.yaml
   modbusproxy:
     - port: 1502
       uri: <charger-ip>:502
       readonly: false   # must be false, otherwise work mode changes are blocked
   ```

   Integration settings: host = evcc host, port = `1502`, unit ID = `1`.

Tested with A011KP1, firmware 1.9 (the protocol document names 1.14 as minimum; reading and the work mode register work on 1.9 nonetheless).

## Installation

Marketplace (HACS): *Marketplace → ⋮ → Custom repositories* → `https://github.com/ringaction/foxess_charger`, category *Integration* → install → restart Home Assistant → *Settings → Devices & services → Add integration → FoxESS EV Charger*.

Manual: copy `custom_components/foxess_charger` to `<config>/custom_components/` and restart.

## Entities

| Entity | Notes |
|---|---|
| Select *Work mode* | `controlled` / `plug_and_charge`. The value is read back after writing; an error is raised if the charger did not apply it. |
| Sensor *Status* | idle, connected, starting, charging, paused, finished, fault, locked |
| Sensor *Work mode* | also shows `locked` (not selectable) |
| Sensors | charging power, session energy, meter energy, current L1–L3, last stop reason |
| Binary sensors | plug, charging, cable lock, fault |
| Diagnostic | voltage L1–L3, internal temperature, CP status, fault/alarm code (decoded in attributes); disabled by default: phase sequence, port temperature, max current/power |

Polling interval: 10 s (options).

## Notes

- Registers `0x3007–0x3009` (OTA) reject reads. The config area is therefore read register by register block, never as `0x3000` + 12 (this was the bug in v2: the work mode was never available).
- Work mode semantics (protocol 2.29): *Controlled* = charging starts only via Fox app or RFID card; *Plug & Charge* = charging starts on plug-in (required for evcc); *Lock* = no operation possible.
- After switching the control source to ModbusTCP, alarm bit 1 (*phase cutting box*) may be reported even without a phase switch box.

## Changelog

- **3.0.0** – rewrite: async persistent Modbus connection, read bug fixed, charging controls removed, work mode select with read-back verification, unique ID from serial number, reconfigure/options flow, German/English translations, HACS layout.
