"""Constants for the Hanchu ESS BLE integration."""

from datetime import timedelta

from homeassistant.const import Platform

DOMAIN = "hanchu_ess_ble"

CONF_ADDRESS = "address"
CONF_DEVICE_NAME = "device_name"
CONF_DISCOVERED_ADDRESS = "discovered_address"

DEFAULT_NAME = "Hanchu ESS"
DEFAULT_SCAN_INTERVAL_SECONDS = 30
MAX_CONSECUTIVE_FAILURES = 3

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.SELECT,
    Platform.NUMBER,
    Platform.TIME,
    Platform.SWITCH,
]
SCAN_INTERVAL = timedelta(seconds=DEFAULT_SCAN_INTERVAL_SECONDS)

# Safety ceiling for the inverter power switch's "transitioning" state.
# Paul's real-hardware testing showed the full off/on cycle (relay clicks,
# EPS drop, panel going blank, then restoring) takes roughly 50 seconds.
# This is set comfortably above that observed figure so the switch clears
# its transitioning flag and stops blocking further presses even if the
# coordinator never sees the expected P500 value change — same "don't get
# stuck forever" principle as the pending-write timeout in pending_writes.py.
SWITCH_TRANSITION_TIMEOUT_SECONDS = 90

# Minimum time to treat the transitioning state as still in progress,
# regardless of what the polled P500 value shows, before each direction.
#
# Real-hardware testing (Dean, Sept 2026) found P500 reports the commanded
# value almost as soon as it's accepted — not once the inverter has actually
# finished physically completing the change. Turning Off is genuinely fast
# (observed ~7-9s total), so a short floor is enough. Turning On is not —
# Paul's testing showed ~50s and several relay clicks before the inverter
# is actually back, but P500 itself was observed reading back as "on" only
# ~20s in, well before the inverter had visibly finished restarting. Without
# this floor, the transitioning state (and its unavailable/timer-sand UI)
# would clear misleadingly early, showing "On" while the inverter is still
# mid-restart.
SWITCH_MIN_TRANSITION_SECONDS = {
    0: 10,  # Off — confirmed fast in practice
    1: 45,  # On — stay just under the ~50s observed full restart time
}

# Register switches (L108 / L114): how long to keep showing the
# commanded state after a successful write while waiting for a poll to
# confirm it. If the device still reports something else when this
# expires, the switch falls back to the real value and logs a warning
# (expected for L114 above 5°C, where the inverter refuses manual preheat).
REGISTER_SWITCH_CONFIRM_TIMEOUT_SECONDS = 90

# Battery Recovery (P511) write values. Unlike the 1/0 switches, the
# inverter uses 10/5 for this register, and reports null when idle.
BATTERY_RECOVERY_KEY = "P511"
BATTERY_RECOVERY_ON = 10
BATTERY_RECOVERY_OFF = 5

MANUFACTURER = "Hanchu"
MODEL = "ESS Inverter (BLE)"

BLE_SERVICE_UUIDS: tuple[str, ...] = (
    "0000ff00-0000-1000-8000-00805f9b34fb",
    "0000ffff-0000-1000-8000-00805f9b34fb",
)
BLE_NOTIFY_CHARACTERISTIC_UUID = "0000ff01-0000-1000-8000-00805f9b34fb"
BLE_WRITE_CHARACTERISTIC_UUID = "0000ff02-0000-1000-8000-00805f9b34fb"

# ---------------------------------------------------------------------------
# Tiered polling keys
#
# FAST_POLL_KEYS are requested every scan cycle — these are real-time values
# that change frequently and drive automations or dashboards.
#
# SLOW_POLL_KEYS are static or rarely-changing values. Rather than requesting
# all of them every cycle, the coordinator works through this list one key per
# cycle (rotating via a counter), so each slow key is refreshed approximately
# every (SCAN_INTERVAL * len(SLOW_POLL_KEYS)) seconds.
#
# Inspired by rate-scheduled polling, as used in real-time simulation systems,
# where only values that need frequent update are polled at the fast rate.
# Thanks to community contributor [name] for suggesting this approach and the
# related improvement to sensor unavailability handling.
# ---------------------------------------------------------------------------

FAST_POLL_KEYS: tuple[str, ...] = (
    # PV input
    "P024",  # PV1 Voltage
    "P025",  # PV1 Current
    "P026",  # PV2 Voltage
    "P027",  # PV2 Current
    "P028",  # PV3 Voltage
    "P029",  # PV3 Current
    "P060",  # PV Total Power
    "P061",  # PV Energy Today
    "P062",  # PV Energy Total
    "P237",  # AC Coupled PV Power
    # Grid
    "P044",  # Grid Voltage L1
    "P045",  # Grid Current L1
    "P053",  # Grid Frequency
    "P055",  # Active Power
    "P056",  # Reactive Power
    "P057",  # Power Factor
    "P644",  # Grid Power
    # Battery
    "P067",  # Battery Voltage
    "P068",  # Battery Current
    "P069",  # Battery Power
    "P070",  # Battery Temperature
    "P071",  # Battery SOC
    "P075",  # Battery Charge Today
    "P076",  # Battery Discharge Today
    # System state
    "P000",  # Phase Mode
    "P500",  # Grid Relay / Inverter Power State — polled fast so the
             # power switch's transitioning UI can confirm the real
             # device state as soon as possible after a command, rather
             # than waiting on the slow-poll rotation.
    "P651",  # Work Mode
    # Charge/discharge control — polled fast as automations depend on these
    "L017",  # Charge Power Limit
    "L018",  # Discharge Power Limit
    "P647",  # Maximum Charge SOC
    "P648",  # On-Grid Battery Discharge Minimum
    "L074",  # Max SOC Limit (grid-to-battery charge)
    # Battery heating / recovery — polled fast so the switches and the
    # recovery status reflect a command within one cycle of it being sent.
    "L108",  # Intelligent Battery Preheating (1 = on, 0 = off)
    "L114",  # Battery Preheating Manual Toggle (1 = on, 0 = off)
    "P511",  # Battery Recovery (10 = on, 5 = off; reads null when idle)
    # Charge slots
    "L005",  # Charge Slot 1 Start
    "L006",  # Charge Slot 1 End
    "L007",  # Charge Slot 2 Start
    "L008",  # Charge Slot 2 End
    "L009",  # Charge Slot 3 Start
    "L010",  # Charge Slot 3 End
    # Discharge slots
    "L011",  # Discharge Slot 1 Start
    "L012",  # Discharge Slot 1 End
    "L013",  # Discharge Slot 2 Start
    "L014",  # Discharge Slot 2 End
    "L015",  # Discharge Slot 3 Start
    "L016",  # Discharge Slot 3 End
    # EPS output
    "P079",  # EPS Voltage
    "P080",  # EPS Current
    "P081",  # EPS Frequency
    "P082",  # EPS Active Power
    "P083",  # EPS Reactive Power
    "P084",  # EPS Energy Today
    "P085",  # EPS Energy Total
)

SLOW_POLL_KEYS: tuple[str, ...] = (
    # Firmware versions — effectively static, only change on inverter update
    "P006",  # Main Firmware Version
    "P007",  # Safety Firmware Version
    "P139",  # ARM Firmware Version
    "L023",  # Logger Firmware Version
    # Hardware/configuration — set at install time, rarely changes
    "P005",  # Inverter Power Limit
    "P088",  # Battery Capacity (Ah)
    "L034",  # Meter Type
    # RTC / clock diagnostics — for verifying the inverter's onboard clock
    "L020",  # Timezone
    "L094",  # RTC Unix Epoch Timestamp
    "L096",  # RTC Daylight Saving Offset (minutes)
)

# The coordinator advances through SLOW_POLL_KEYS one entry per scan cycle,
# so each slow key is refreshed approximately every:
#   DEFAULT_SCAN_INTERVAL_SECONDS * len(SLOW_POLL_KEYS) seconds
# At 30s interval with 10 slow keys that is ~5 minutes per slow key.
# Adjust DEFAULT_SCAN_INTERVAL_SECONDS if a shorter or longer slow refresh
# period is needed.

INVERTER_NAME_PREFIXES: tuple[str, ...] = (
    "HC:L110",
    "HC:L112",
    "HC:L113",
    "HC:L114",
    "HC:L115",
    "HC:L120",
    "HC:L122",
)

# ---------------------------------------------------------------------------
# Human-readable register metadata
# ---------------------------------------------------------------------------

REGISTER_INFO: dict[str, str] = {
    "P000": "Phase Mode",
    "P002": "Inverter Serial Number",
    "P003": "Inverter Model",
    "P005": "Inverter Power Limit",
    "P006": "Main Firmware Version",
    "P007": "Safety Firmware Version",
    "P008": "Inverter Brand",
    "P011": "Reference Frequency",
    "P024": "PV1 Voltage",
    "P025": "PV1 Current",
    "P026": "PV2 Voltage",
    "P027": "PV2 Current",
    "P044": "Grid Voltage L1",
    "P045": "Grid Current L1",
    "P053": "Grid Frequency",
    "P055": "Active Power",
    "P056": "Reactive Power",
    "P057": "Power Factor",
    "P060": "PV Total Power",
    "P061": "PV Energy Today",
    "P062": "PV Energy Total",
    "P063": "Battery Comms Status",
    "P064": "Battery State",
    "P067": "Battery Voltage",
    "P068": "Battery Current",
    "P069": "Battery Power",
    "P070": "Battery Temperature",
    "P071": "Battery SOC",
    "P075": "Battery Charge Today",
    "P076": "Battery Discharge Today",
    "P079": "EPS Voltage",
    "P080": "EPS Current",
    "P081": "EPS Frequency",
    "P082": "EPS Active Power",
    "P083": "EPS Reactive Power",
    "P084": "EPS Energy Today",
    "P085": "EPS Energy Total",
    "P088": "Battery Capacity",
    "P139": "ARM Firmware Version",
    "P237": "AC Coupled PV Power",
    "P240": "Calibration Value 1",
    "P241": "Calibration Value 2",
    "P498": "Measurement (Unmapped)",
    "P499": "Voltage (Unmapped)",
    "P500": "Grid Relay / Inverter Power State",
    "P640": "Energy Counter 1",
    "P641": "Energy Counter 2",
    "P642": "Energy Counter 3",
    "P643": "Energy Counter 4",
    "P644": "Grid Power",
    "P647": "Maximum Charge SOC",
    "P648": "On-Grid Battery Discharge Minimum",
    "P651": "Work Mode",
    # Charge slots
    "L005": "Charge Slot 1 Start",
    "L006": "Charge Slot 1 End",
    "L007": "Charge Slot 2 Start",
    "L008": "Charge Slot 2 End",
    "L009": "Charge Slot 3 Start",
    "L010": "Charge Slot 3 End",
    # Discharge slots
    "L011": "Discharge Slot 1 Start",
    "L012": "Discharge Slot 1 End",
    "L013": "Discharge Slot 2 Start",
    "L014": "Discharge Slot 2 End",
    "L015": "Discharge Slot 3 Start",
    "L016": "Discharge Slot 3 End",
    "L017": "Charge Power Limit",
    "L018": "Discharge Power Limit",
    "L020": "Timezone",
    "L023": "Logger Firmware Version",
    "L034": "Meter Type",
    "L074": "Max SOC Limit (Grid Charge)",
    "L108": "Intelligent Battery Preheating",
    "L114": "Battery Preheating Manual Toggle",
    "P511": "Battery Recovery",
    "L094": "RTC Unix Epoch Timestamp",
    "L096": "RTC Daylight Saving Offset",
}

# ---------------------------------------------------------------------------
# Battery (per-pack) support — appended for battery BLE polling
# ---------------------------------------------------------------------------

CONF_BATTERY_ADDRESSES = "battery_addresses"

BATTERY_NAME_PREFIXES: tuple[str, ...] = (
    "HC:L101",
)

DEFAULT_BATTERY_SCAN_INTERVAL_SECONDS = 300
BATTERY_SCAN_INTERVAL = timedelta(seconds=DEFAULT_BATTERY_SCAN_INTERVAL_SECONDS)

# ---------------------------------------------------------------------------
# Battery-only mode: Hanchu batteries with a third-party inverter (e.g.
# LuxPower), so there is no Hanchu inverter logger to connect to. The entry
# holds just the batteries (CONF_BATTERY_ADDRESSES in its options), polled
# one after another by HanchuBatteryStation. Matches the cloud integration's
# battery-only stations (hanchu-ess-ha 2.6.0).
# ---------------------------------------------------------------------------

CONF_MODE = "mode"
MODE_BATTERY_ONLY = "battery_only"
CONF_BATTERY_SCAN_INTERVAL = "battery_scan_interval"

DEFAULT_BATTERY_ONLY_NAME = "Hanchu Batteries"
# The batteries are the only data in this mode, so poll faster than the
# 300s used alongside an inverter (same default and minimum as the cloud
# integration's battery-only stations).
DEFAULT_BATTERY_ONLY_SCAN_INTERVAL_SECONDS = 60
MIN_BATTERY_ONLY_SCAN_INTERVAL_SECONDS = 60
MAX_BATTERY_ONLY_SCAN_INTERVAL_SECONDS = 3600

# No inverter, so no controls: just the battery sensors and binary sensors.
BATTERY_ONLY_PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]

MODEL_BATTERY = "ESS Battery (BLE)"

# Battery registers are read in two tiers over the same connection (the
# client splits a request into batches of 12 keys).
#
# BATTERY_POLL_KEYS: read every cycle (300s alongside an inverter, 60s+ in
# battery-only mode): live values, lifetime counters, per-cell lists and
# status flags. Register map and evidence: issue #38.
BATTERY_POLL_KEYS: tuple[str, ...] = (
    "B034",  # BMS State of Charge
    "B035",  # Battery Pack Voltage
    "B038",  # Environmental Temperature
    "B039",  # Minimum cell temperature (always the lowest of B042)
    "B040",  # MOS Temperature (named PCBA Temperature before 1.11.0)
    "B043",  # Battery Current
    "B183",  # Heating Control Switch (1 = on, 0 = off) — heated packs only, read-only
    "B030",  # Lifetime Ah charged
    "B031",  # Lifetime Ah discharged
    "B033",  # Lifetime energy discharged (kWh)
    "B037",  # Cell voltages (list of strings, one per cell)
    "B042",  # Cell temperatures (list of strings, one per sensor)
    "B045",  # State of health (%)
    "B046",  # Full-charge capacity (Ah)
    "B047",  # Remaining capacity (Ah)
    "B048",  # Cycle count
    "B107",  # Probably charge FET state (1 = on) — unconfirmed
    "B108",  # Probably discharge FET state (1 = on) — unconfirmed
    "B111",  # Unknown (reads 2; not the pack count)
)

# BATTERY_SLOW_POLL_KEYS: static or slow-changing values, read on the first
# cycle and then once every BATTERY_SLOW_POLL_INTERVAL. Includes the battery
# logger's own L-registers: its firmware (L023) only changes when Hanchu push
# an update, and its uptime (L024) shows logger restarts.
BATTERY_SLOW_POLL_KEYS: tuple[str, ...] = (
    "B002",  # Battery Serial Number
    "B004",  # BMS firmware build date (YYMMDD)
    "B029",  # Design capacity (Ah)
    "B036",  # Cell count
    "B041",  # Temperature sensor count
    "B145",  # Hardware Version
    "B146",  # BMS Code, e.g. "HC05" (meaning unknown; not the pack model)
    "B147",  # Cell configuration, e.g. "16S184AH" — identifies the pack model
    "B148",  # BMS Firmware Version
    "L023",  # Battery logger firmware version
    "L024",  # Battery logger uptime (s)
)

BATTERY_SLOW_POLL_INTERVAL = timedelta(hours=1)

BATTERY_REGISTER_INFO: dict[str, str] = {
    "B002": "Battery Serial Number",
    "B004": "BMS Firmware Build Date",
    "B029": "Design Capacity",
    "B030": "Lifetime Charge",
    "B031": "Lifetime Discharge",
    "B033": "Lifetime Energy Discharged",
    "B034": "Battery SoC",
    "B035": "Battery Pack Voltage",
    "B036": "Cell Count",
    "B037": "Cell Voltages",
    "B038": "Environmental Temperature",
    "B039": "Minimum Cell Temperature",
    "B040": "MOS Temperature",
    "B041": "Temperature Sensor Count",
    "B042": "Cell Temperatures",
    "B043": "Battery Current",
    "B045": "State of Health",
    "B046": "Full Charge Capacity",
    "B047": "Remaining Capacity",
    "B048": "Cycle Count",
    "B107": "Charge FET (probable)",
    "B108": "Discharge FET (probable)",
    "B111": "Unknown B111",
    "B145": "Hardware Version",
    "B146": "BMS Code",
    "B147": "Cell Configuration",
    "B148": "BMS Firmware Version",
    "B183": "Heating Control Switch",
    "L023": "Logger Firmware Version",
    "L024": "Logger Uptime",
}
