#!/usr/bin/env python3
"""Generate strings.json, translations/en.json and translations/de.json from one source."""
import json
import pathlib

from_const = {
    "status": {
        "idle": ("Idle", "Bereit (kein Fahrzeug)"),
        "connected": ("Connected, waiting for start", "Verbunden, wartet auf Start"),
        "starting": ("Starting", "Startet"),
        "charging": ("Charging", "Lädt"),
        "paused": ("Paused by vehicle", "Pausiert (Fahrzeug)"),
        "finished": ("Finished", "Beendet"),
        "fault": ("Fault", "Störung"),
        "reserved": ("Reserved", "Reserviert"),
        "locked": ("Locked", "Gesperrt"),
        "unknown": ("Unknown", "Unbekannt"),
    },
    "work_mode": {
        "controlled": ("Controlled", "Controlled (Start per App/Karte)"),
        "plug_and_charge": ("Plug & Charge", "Plug & Charge"),
        "locked": ("Locked", "Gesperrt"),
        "unknown": ("Unknown", "Unbekannt"),
    },
    "cp_status": {
        "fault": ("CP fault", "CP-Fehler"),
        "12v": ("12 V – no vehicle", "12 V – kein Fahrzeug"),
        "9v": ("9 V – vehicle connected", "9 V – Fahrzeug verbunden"),
        "6v": ("6 V – vehicle ready", "6 V – Fahrzeug bereit"),
        "unknown": ("Unknown", "Unbekannt"),
    },
    "phase_sequence": {
        "three_phase": ("Three-phase", "Dreiphasig"),
        "l2": ("L2 only", "Nur L2"),
        "l3": ("L3 only", "Nur L3"),
        "reserved": ("Reserved", "Reserviert"),
        "unknown": ("Unknown", "Unbekannt"),
    },
    "stop_reason": {
        "none": ("None", "Keiner"),
        "command": ("Stopped by command", "Per Befehl gestoppt"),
        "time_completed": ("Timed charging completed", "Zeitladung beendet"),
        "s2_timeout": ("S2 timeout", "S2-Zeitüberschreitung"),
        "pause_timeout": ("Pause timeout", "Pausen-Zeitüberschreitung"),
        "emergency_stop": ("Emergency stop", "Not-Aus"),
        "cp_abnormal": ("Abnormal CP voltage", "CP-Spannung fehlerhaft"),
        "connector_abnormal": ("Connector pulled abnormally", "Stecker fehlerhaft gezogen"),
        "ac_contactor": ("AC contactor fault", "AC-Schütz fehlerhaft"),
        "electronic_lock": ("Electronic lock fault", "Verriegelung fehlerhaft"),
        "card_reader": ("Card reader fault", "Kartenleser fehlerhaft"),
        "overcurrent": ("Overcurrent", "Überstrom"),
        "overvoltage": ("Overvoltage", "Überspannung"),
        "undervoltage": ("Undervoltage", "Unterspannung"),
        "port_overtemperature": ("Charging port over-temperature", "Ladebuchse zu heiß"),
        "leakage_current": ("Leakage current", "Fehlerstrom"),
        "n_line_reversed": ("N line reversed", "N-Leiter vertauscht"),
        "frequency": ("Abnormal frequency", "Frequenz fehlerhaft"),
        "stop_button": ("Stop button pressed", "Stopp-Taste gedrückt"),
        "circuit_breaker": ("Circuit breaker fault", "Leitungsschutz fehlerhaft"),
        "phase_loss": ("Phase loss", "Phasenausfall"),
        "pe_abnormal": ("PE fault", "PE fehlerhaft"),
        "external_meter": ("External meter fault", "Externer Zähler fehlerhaft"),
        "ambient_overtemperature": ("Ambient over-temperature", "Umgebung zu heiß"),
        "metering_chip": ("Metering chip failure", "Messchip defekt"),
        "access_control": ("Access control failure", "Zugangskontrolle fehlerhaft"),
        "pbox_phase_switch": ("Phase switch box fault", "Phasenumschaltbox fehlerhaft"),
        "energy_reached": ("Energy limit reached", "Energiemenge erreicht"),
        "unknown": ("Unknown", "Unbekannt"),
    },
}

sensor_names = {
    "status": ("Status", "Status"),
    "work_mode": ("Work mode", "Betriebsart"),
    "stop_reason": ("Last stop reason", "Letzter Stoppgrund"),
    "cp_status": ("CP status", "CP-Status"),
    "phase_sequence": ("Phase sequence", "Phasenfolge"),
    "power": ("Charging power", "Ladeleistung"),
    "session_energy": ("Session energy", "Energie Ladevorgang"),
    "meter_energy": ("Meter energy", "Zählerstand"),
    "current_l1": ("Current L1", "Strom L1"),
    "current_l2": ("Current L2", "Strom L2"),
    "current_l3": ("Current L3", "Strom L3"),
    "voltage_l1": ("Voltage L1", "Spannung L1"),
    "voltage_l2": ("Voltage L2", "Spannung L2"),
    "voltage_l3": ("Voltage L3", "Spannung L3"),
    "ambient_temperature": ("Internal temperature", "Innentemperatur"),
    "port_temperature": ("Charging port temperature", "Temperatur Ladebuchse"),
    "max_current": ("Max supported current", "Max. Strom (Gerät)"),
    "max_power": ("Max supported power", "Max. Leistung (Gerät)"),
    "fault_code": ("Fault code", "Fehlercode"),
    "alarm_code": ("Alarm code", "Alarmcode"),
}

binary_names = {
    "plug_connected": ("Plug", "Stecker"),
    "charging": ("Charging", "Lädt"),
    "cable_lock": ("Cable lock", "Kabelverriegelung"),
    "fault": ("Fault", "Störung"),
}

ui = {
    "en": {
        "user_title": "FoxESS EV Charger",
        "user_desc": "Modbus TCP connection to the charger (port 502) or to an evcc Modbus proxy (e.g. port 1502). This integration only shows status and switches the work mode – it never starts, stops or limits charging.",
        "host": "Host", "port": "Port", "slave_id": "Modbus unit ID",
        "host_desc": "IP address of the charger or of the evcc Modbus proxy",
        "reconf_title": "Change connection",
        "cannot_connect": "Cannot connect or the device did not answer like a FoxESS charger.",
        "already_configured": "This charger is already configured.",
        "reconfigure_successful": "Connection updated.",
        "wrong_device": "That address answers with a different charger (serial number).",
        "opt_title": "Options", "scan_interval": "Polling interval",
        "select": "Work mode",
        "write_failed": "Could not write the work mode: {error}",
        "not_applied": "The charger did not apply work mode {requested} (register now reads {actual}).",
        "plug_connected": "The charger only changes the work mode while no vehicle is plugged in. Unplug the cable and try again.",
        "write_rejected": "The charger rejected the change. In the Fox app the control source must be set to \"ModbusTCP\" (not \"FoxCloud\").",
    },
    "de": {
        "user_title": "FoxESS Wallbox",
        "user_desc": "Modbus-TCP-Verbindung zur Wallbox (Port 502) oder zum evcc-Modbus-Proxy (z. B. Port 1502). Die Integration zeigt nur den Status und schaltet die Betriebsart – sie startet, stoppt oder begrenzt das Laden nie.",
        "host": "Host", "port": "Port", "slave_id": "Modbus-Geräteadresse",
        "host_desc": "IP-Adresse der Wallbox oder des evcc-Modbus-Proxys",
        "reconf_title": "Verbindung ändern",
        "cannot_connect": "Keine Verbindung oder das Gerät antwortet nicht wie eine FoxESS-Wallbox.",
        "already_configured": "Diese Wallbox ist bereits eingerichtet.",
        "reconfigure_successful": "Verbindung aktualisiert.",
        "wrong_device": "Unter dieser Adresse antwortet eine andere Wallbox (Seriennummer).",
        "opt_title": "Optionen", "scan_interval": "Abfrageintervall",
        "select": "Betriebsart",
        "write_failed": "Betriebsart konnte nicht geschrieben werden: {error}",
        "not_applied": "Die Wallbox hat die Betriebsart {requested} nicht übernommen (Register liest jetzt {actual}).",
        "plug_connected": "Die Wallbox ändert die Betriebsart nur, wenn kein Fahrzeug angesteckt ist. Bitte Kabel abziehen und erneut versuchen.",
        "write_rejected": "Die Wallbox hat die Änderung abgelehnt. In der Fox-App muss die Steuerung auf \"ModbusTCP\" stehen (nicht \"FoxCloud\").",
    },
}


def build(lang: str) -> dict:
    i = 0 if lang == "en" else 1
    t = ui[lang]
    data_fields = {"host": t["host"], "port": t["port"], "slave_id": t["slave_id"]}
    sensors = {}
    for key, names in sensor_names.items():
        entry = {"name": names[i]}
        if key in from_const:
            entry["state"] = {k: v[i] for k, v in from_const[key].items()}
        sensors[key] = entry
    return {
        "config": {
            "step": {
                "user": {"title": t["user_title"], "description": t["user_desc"], "data": data_fields,
                         "data_description": {"host": t["host_desc"]}},
                "reconfigure": {"title": t["reconf_title"], "data": data_fields},
            },
            "error": {"cannot_connect": t["cannot_connect"]},
            "abort": {"already_configured": t["already_configured"],
                      "reconfigure_successful": t["reconfigure_successful"],
                      "wrong_device": t["wrong_device"]},
        },
        "options": {"step": {"init": {"title": t["opt_title"], "data": {"scan_interval": t["scan_interval"]}}}},
        "entity": {
            "sensor": sensors,
            "binary_sensor": {k: {"name": v[i]} for k, v in binary_names.items()},
            "select": {"work_mode_select": {
                "name": t["select"],
                "state": {k: from_const["work_mode"][k][i] for k in ("controlled", "plug_and_charge")},
            }},
        },
        "exceptions": {"write_failed": {"message": t["write_failed"]},
                       "not_applied": {"message": t["not_applied"]},
                       "write_rejected": {"message": t["write_rejected"]},
                       "plug_connected": {"message": t["plug_connected"]}},
    }


base = pathlib.Path(__file__).resolve().parent.parent / "custom_components" / "foxess_charger"
(base / "translations").mkdir(exist_ok=True)
for path, lang in ((base / "strings.json", "en"), (base / "translations" / "en.json", "en"),
                   (base / "translations" / "de.json", "de")):
    path.write_text(json.dumps(build(lang), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", path)
