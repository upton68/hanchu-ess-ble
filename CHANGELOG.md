# Changelog

All notable changes to the Hanchu ESS BLE integration will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

## [1.11.0] - 2026-12-29

> Restart Home Assistant after updating: this release adds a new
> platform (binary sensors), which a reload doesn't pick up.

### Added
- **More battery pack sensors** (issue #38), from registers identified and
  cross-checked on real packs:
  - Cell voltages: **Min Cell Voltage**, **Max Cell Voltage** and **Cell
    Voltage Difference** (mV), with every cell's voltage and the lowest and
    highest cells as attributes of the difference sensor.
  - Cell temperatures: **Max Cell Temperature** and **Cell Temperature
    Difference**, with every reading as an attribute.
  - **Remaining Capacity** (Ah), **Lifetime Charge** and **Lifetime
    Discharge** (Ah), and **Lifetime Energy Discharged** (kWh, usable in
    the Energy dashboard).
  - Diagnostic: **Battery SOH**, **Full Charge Capacity**, **Cycle
    Count**, **Design Capacity**, **Cell Count**, **Temperature Sensor
    Count**, **Logger Firmware Version** (the pack's own logger, separate
    from the BMS), **Logger Uptime** and **Unknown B111** (both disabled by
    default).
  - Diagnostic binary sensors **Charge FET (probable)** and **Discharge FET
    (probable)**. Their meaning isn't confirmed yet.
- The battery's device card now shows its BMS firmware with build date
  (e.g. `2.0.6 (250527)`), hardware version and serial number, and follows
  firmware changes.

### Changed
- Renamed, display name only (entity IDs and history are unchanged unless
  you've renamed them yourself):
  - Battery **Battery Temperature** → **Min Cell Temperature**. It has
    always been the lowest of the pack's cell temperature sensors.
  - Battery **PCBA Temperature** → **MOS Temperature**, the name Hanchu
    Cloud uses for the same reading.
  - Battery **Firmware Version** → **BMS Firmware Version**, to tell it
    apart from the new Logger Firmware Version.
  - Inverter **DTU Firmware Version** → **Logger Firmware Version**, to
    match the batteries.
- Battery sensor names follow the [hanchu-ess-ha](https://github.com/upton68/hanchu-ess-ha)
  cloud integration where both have the same reading.
- Battery polling is now split in two: live values, cell readings and
  lifetime counters every poll as before, and fixed details plus the
  logger's firmware and uptime on the first poll and then hourly. A
  battery read now takes a few more seconds (three request batches instead
  of one).

### Documentation
- README: note in **Battery Heating** that Hanchu removed the battery
  preheating switch from their app and web console in December 2026, for
  reasons not yet known. The setting (L108) still works over Bluetooth;
  users are advised to leave it at its current value until Hanchu explain.

## [1.10.0] - 2026-12-05

### Added
- **Battery-only systems**: Hanchu batteries with a third-party inverter
  (e.g. LuxPower) can now be added on their own, as in the cloud
  integration's 2.6.0. When no Hanchu inverter is in range during setup,
  the Hanchu batteries that are (`HC:L101…`) are offered instead. Each
  battery is its own device with the full per-pack sensor set. No inverter
  sensors or controls in this mode. Batteries are polled one after another
  every 60 seconds by default, changeable under **Configure** (60–3600
  seconds).
- `read_registers` can read a battery on a battery-only system (set
  `battery_address`).
- Diagnostics say which mode the entry is in.

### Changed
- Adding the integration with no Hanchu inverter or battery in range now
  says so, instead of showing an empty inverter list.
- A battery already added to one entry is no longer offered in another
  entry's battery list.

### Documentation
- README: new **Setup time** section explaining why Hanchu ESS BLE often
  shows among the slowest integrations in Home Assistant 2026.12's setup
  times (setup waits for a first BLE read from the inverter and each
  battery), and **Reporting Problems** now asks for the integration's
  Health dialog on 2026.12 or newer.
  
## [1.9.3] - 2026-12-03

### Fixed
- Inverter reads stuck failing with "Bluetooth GATT Error ... error=1
  description=Invalid handle" while starting notifications. This means the
  cached GATT services no longer match the logger (for example after a
  logger firmware update), so retries could never succeed. The client now
  clears the services cache (Home Assistant's and, with an ESPHome proxy,
  the proxy's own) when it sees this error, and the retry rediscovers the
  logger's services. A new `cache_clears` count appears in diagnostics.

### Documentation
- README: new **Tested Bluetooth proxies** list. Adds the M5Stack AtomS3
  Lite (ESP32-S3), confirmed working by Paul Goffin (PaulDGAL), alongside
  the M5Stack Atom Lite, and asks users to report other boards that work.

## [1.9.2] - 2026-11-21

### Fixed
- **Inverter Power** now reports a failed on/off command: if the write
  doesn't reach the inverter or is rejected, the app shows an error and a
  calling automation step fails, like the preheating switches and the
  Battery Recovery buttons. Previously it was only logged, so it looked as
  if it had worked. The switch stays usable either way.
- **Confirm Write** failures show the reason (e.g. "BLE link dropped …")
  instead of "Unknown error", and say the changes are still staged.
- **Reconfigure** with a mistyped Bluetooth address now says "Enter a
  Bluetooth address like AA:BB:CC:DD:EE:FF." instead of "Select a
  discovered inverter.", and a successful reconfigure has a message.

### Development
- Tests now set up the whole integration with fake inverter and battery
  clients, covering the config, reconfigure and options flows, every
  control (Inverter Power, preheating switches, staged numbers/work
  mode/time slots, Confirm Write, Discard Changes, Battery Recovery, Sync
  Clock), the services, and unload/reload. 222 tests in total.
- Release workflow leaves an existing release alone instead of failing
  (e.g. when the release was created on the GitHub page).

## [1.9.1] - 2026-11-21

### Fixed
- Inverter readings occasionally failing ("exceeded 60s" warnings, roughly
  every 15–20 minutes and often on the first read after a restart). Debug
  logs showed the inverter's Bluetooth link sometimes drops part way through
  a read. Now:
  - A dropped link is noticed straight away instead of waiting 10 seconds
    for a reply that can't arrive.
  - A read that loses its link, or gets no reply, is retried once
    immediately in a fresh connection. That includes a link that drops just
    as a request is sent, which Bluetooth reports as a write error such as
    "Insufficient authorization (8)", "Characteristic … was not found" or
    GATT error 133. Writes are never retried; a failed
    Confirm Write keeps the changes staged as before.
  - Log messages say what actually happened (e.g. "BLE link dropped during
    read batch 4/5", "No reply to read batch 3/5 within 10s"). "Exceeded
    60s" now only appears for a genuine hang.
- Disconnecting after a failed operation is now time-limited, so a hung
  disconnect can't stall polling.

### Added
- Diagnostics include per-device BLE counters since startup: link drops,
  reply timeouts, operation timeouts, read retries and how many succeeded.

### Development
- Release workflow: pushing a `vX.Y.Z` tag publishes the GitHub release,
  with that version's section of this file as the notes.

## [1.9.0] - 2026-11-19

### Added
- **Download diagnostics** for the integration (Settings → Devices &
  services → Hanchu ESS BLE → ⋮). Includes BLE health for the inverter and
  each battery (presence, RSSI, consecutive failures, cycle time, last good
  read), the latest register values with their ages, and any staged writes.
  Bluetooth addresses, logger names and serial numbers are removed.

### Development
- Added an MIT `LICENSE`, matching hanchu-ess-ha.
- Test suite (`pytest`) covering the BLE protocol, the BLE client against a
  fake logger, staged writes and Confirm Write (including the races fixed in
  1.4.1), clock sync, coordinator failure handling and battery polling, and
  diagnostics. No Bluetooth hardware needed.
- CI: Tests and Hassfest workflows alongside the existing HACS validation;
  Dependabot for GitHub Actions and test dependencies.
- `CONTRIBUTING.md`, issue templates (bug report asks for Bluetooth setup
  details), and a pull request template.
- `tools/deploy-ha.sh`, `backup-ha.sh` and `restore-ha.sh` for deploying to
  a test Home Assistant over SFTP with automatic backup.
- `manifest.json` keys reordered as Hassfest requires (no content change).
- Removed `category` and `description` from `hacs.json`, which HACS
  validation rejects (HACS takes both from the repository itself), and the
  empty `country` list.

## [1.8.1] - 2026-11-02

### Fixed
- Removed use of the deprecated `DeviceRegistry.async_get_device` when
  setting the inverter and battery model on their device cards. Home
  Assistant logged a warning for this and it stops working in 2027.8.0.
  Devices are now looked up among this integration entry's own devices,
  which works on all supported Home Assistant versions.

## [1.8.0] - 2026-10-25

### Added
- **Experimental:** Sync Clock button and `hanchu_ess_ble.sync_clock`
  service (#24). Checks the inverter's clock (L094) and daylight-saving
  offset (L096) against Home Assistant and writes only what is wrong, then
  reads both back to confirm. L096 is written in minutes (60 during BST, 0
  during GMT). Refuses if the inverter's time zone (L020) doesn't match Home
  Assistant's, or while a Confirm Write is in progress. The button is
  disabled by default and the service defaults to a dry run. Not yet
  widely tested: a forced write has been confirmed on one system in GMT
  (L096 = 0); writing 60 during BST is untested. For use if the Hanchu
  cloud can't update the clock.

## [1.7.0] - 2026-10-22

### Added
- Battery model detection. Each configured battery pack now reads its cell
  configuration (B147, e.g. `16S184AH`), which is mapped to the pack model.
  - New per-pack **Battery Model** and **Cell Configuration** diagnostic
    sensors; the model is also shown on the battery's device card.
  - Only `16S184AH` (Home-ESS-LV-9.4K) is mapped so far, confirmed on a heated
    and an unheated pack. Other layouts show as `Unknown (<layout>)`.
  - Heated and unheated packs report the same values over Bluetooth, so the
    model doesn't say which one you have. B183 (Heating Control) reads 1 on
    both, so it doesn't indicate heating hardware either.

### Changed
- The inverter model register (P003) is now read in its own small request
  after a successful poll, instead of being added to the main poll batch. This
  is a precaution: P003 has only been confirmed on single-phase inverters, and
  if another model's firmware doesn't answer it, only that request is affected
  (it times out after 20 seconds and is tried at most three times). Normal
  readings and startup carry on regardless.
- The battery **Model** sensor (B146) is renamed **BMS Code** and is now
  disabled by default for new installs. It reads "HC05" on both heated and
  unheated 9.4K packs, so it isn't the pack model; that's the new Battery
  Model sensor. Existing installs keep it enabled with the same entity ID.

### Fixed
- A register holding raw bytes instead of text no longer makes the whole read
  fail. Older battery packs return unprogrammed memory (0xFF bytes) for B001,
  which caused a `UnicodeDecodeError` and lost every other value in the same
  reply. Such bytes are now dropped, and a value made only of them reads as
  empty.

## [1.6.0] - 2026-10-21

### Added
- Inverter model detection. The model name reported by the inverter (P003, e.g.
  "HESS-HY-S-5.0K") is looked up in a table of all 32 Hanchu inverter models,
  shared with the hanchu-ess-ha cloud integration.
  - The device card shows the real model name.
  - New diagnostic sensors: **Inverter Model**, **Rated AC Power** and
    **Battery Power Maximum** (Predbat's `inverter_limit` and `battery_rate_max`).
  - P003 is read on the first poll cycles instead of waiting for the slow-poll
    rotation, and the integration stops asking after five cycles if the
    inverter doesn't report it.

### Changed
- The upper limit of Charge and Discharge Power Limit now comes from the model
  table when the model is recognised, falling back to P005 otherwise. P005 is
  only confirmed on a 5 kW unit; if it reports the AC rating elsewhere, it would
  be wrong for single-phase 3.0K–6.0K units, whose battery maximum is 5000 W.
- All inverter entities now report the same device model. Previously some
  used "ESS Device (Local BLE)" and others "ESS Inverter (BLE)".

## [1.5.0] - 2026-10-17

### Added

- Battery heating, disabled by default because it only applies to heated battery packs:
  - **Intelligent Battery Preheating** (L108) and **Battery Preheating Manual** (L114) switches on the inverter. They write immediately and show the commanded state until a poll confirms it, for up to 90 seconds. If the device disagrees after that, they revert and log a warning. Battery Preheating Manual won't trust an early read-back for 30 seconds, because the inverter only allows manual preheat below 5°C.
  - **Heating Control** sensor on each configured battery pack (B183), read-only. The battery acknowledges Bluetooth writes to B183 but doesn't apply them.
- **Battery Recovery Start / Stop** buttons (P511, writes 10 / 5), disabled by default. These are buttons rather than a switch because P511 reads null when idle.
- Raw diagnostic sensors for L108, L114 and P511, disabled by default.
- `hanchu_ess_ble.read_registers` service: a read-only diagnostic that reads any register keys from the inverter or a battery pack and returns the raw values.

## [1.4.2] - 2026-10-10

### Fixed

- Removed the config entry update listener, which Home Assistant reports as "has an update listener and should use it for scheduling a reload" and which stops working in Home Assistant 2026.12. The options flow now uses `OptionsFlowWithReload` and the reconfigure flow already reloaded the entry itself, so the listener only caused a second, redundant reload.

### Changed

- Minimum Home Assistant version is now 2025.8.0 (required for `OptionsFlowWithReload`).

## [1.4.1] - 2026-10-07

### Fixed

- confirm_write could report success without writing anything. A call arriving while another flush was still in progress returned early, so the service answered "Confirmed" for values that never reached the inverter. Concurrent confirms are now serialised: a later caller waits for the running flush, then writes whatever is still staged.
- Values staged while a flush was in progress were silently discarded. After a successful write the whole buffer was cleared, including anything staged during the (multi-second) BLE write. Only the keys that were actually written, with the values that were written, are now removed; anything newer stays staged for the next confirm.

Together these let an unrelated automation's confirm_write wipe a Predbat charge slot staged a few seconds later, leaving the battery idle while Predbat reported "Charging".

## [1.4.0] - 2026-09-21

### Added

New hanchu_ess_ble.confirm_write service, flushing all currently staged changes to the device in a single BLE connection and returning proper success/failure feedback (success/message). This is the automation-facing equivalent of pressing the Confirm Write button, and exists specifically so automations — such as a Predbat bridge script — can detect a failed write and retry, rather than firing a button press with no way to know whether it actually succeeded.

Built to support driving Predbat's charge/discharge scheduling via this integration instead of the cloud one: a bridge script stages the relevant charge/discharge slot 1 time entities from Predbat's own sensors, then calls confirm_write to apply them together in one BLE connection, mirroring the cloud integration's write_settings-based bridge pattern. See the README's Predbat Integration section for details.

Confirmed working in isolation and validated against a full live overnight charge/discharge cycle driven entirely by Predbat via this service, following several days of stable BLE signal strength.

## [1.3.0] - 2026-09-17

### Added

Inverter Power switch (P500), providing full on/off control of the inverter — including solar production, battery charge/discharge, and EPS/backup output. Unlike the number/select/time entities, this writes immediately and is not part of the staged Confirm Write/Discard Changes flow, since batching a power-cycle command alongside unrelated staged settings would be confusing and risky.

The switch shows as unavailable with a "transitioning" icon while a command is in progress, since the inverter takes roughly 50 seconds and several relay clicks to complete the change, during which the physical panel goes completely blank with no partial indication. Repeated presses during this window are ignored, and a 90-second safety timeout clears the transitioning state even if the device never reports the expected value, so the switch cannot become permanently stuck unavailable.

Real-hardware testing found P500 reports the commanded value almost as soon as it's accepted, well before the inverter has actually finished physically completing the change — particularly when turning on, where the register read back as "on" roughly 20 seconds in despite the inverter still visibly restarting for another ~30 seconds. To prevent the switch clearing its transitioning state misleadingly early, it now enforces a minimum floor per direction (10s off, 45s on) before trusting a polled value match, independent of the 90-second hard timeout.

A Lovelace dashboard confirmation example is documented in the README — strongly recommended given this switch has no equivalent of the Confirm Write safety step used elsewhere in this integration.

Register verification, and hands-on testing of the full transition behaviour and timing on real hardware, by PaulDGAL. Real-hardware verification and testing of the transitioning-state timing, including identifying the early-confirmation issue, by Upton68.

## [1.2.0] - 2026-09-15

### Added 

Staged writes with explicit confirmation. Changes to numeric limits, work mode, and time slot entities are now staged locally rather than written to the device immediately. A new Confirm Write button applies all currently staged changes in a single BLE connection; a new Discard Changes button cancels staged changes without writing them. Unconfirmed changes are automatically discarded after 5 minutes. Grouping related changes (e.g. a charge start and end time) into one BLE session reduces connection overhead compared to the previous per-field immediate-write behaviour.

A confirm-in-progress guard prevents overlapping write attempts: both buttons become unavailable while a Confirm Write is running, so a second press cannot start a duplicate write while one is still in flight.

### Changed 

Manual edits to number, select, and time entities no longer write to the device immediately. Automations relying on the previous immediate-write behaviour for these entities must now trigger the Confirm Write button (or equivalent service call) after making a change.

### Fixed 

An earlier internal implementation of batched writes (a single multi-key BLE request covering several registers at once) was bench-tested and found to report false success — the device echoed back a success status and matching values on read-back without actually committing the change. This approach was abandoned before release in favour of the current design, which opens one BLE connection but sends each staged register as its own write in sequence, using the same single-key write path already proven reliable elsewhere in this integration.

## [1.1.2] - 2026-09-04

### Fixed

**Battery pack coordinators (HanchuBatteryCoordinator) would perform their first refresh successfully at startup, then never update again automatically.** Entities showed increasingly stale data — sometimes for hours — with no error logged and Consecutive BLE Failures stuck at 0, since the coordinator's own scheduled refresh was never actually re-arming itself after the first cycle.
**Root cause:** DataUpdateCoordinator's built-in automatic rescheduling was not reliably reactivating for these sub-coordinators, which are created dynamically inside the parent inverter coordinator's own async_setup() rather than through the normal top-level config-entry setup flow. A manual refresh (e.g. via homeassistant.update_entity) always worked correctly, confirming the read pipeline itself was healthy — only the automatic scheduling was affected.
**Fixed** by having HanchuBatteryCoordinator drive its own periodic refresh explicitly via async_track_time_interval, with the base class's own scheduling disabled (update_interval=None) to avoid the two mechanisms conflicting.

## [1.1.1] - 2026-08-08

### Added
PV3 Voltage and Current sensors (P028, P029) for inverters with a third MPPT string, following the same register offset pattern as PV1 (P024/P025) and PV2 (P026/P027). Confirmed against real 3-MPPT hardware and contributed by @techjlb.

## [1.1.0] - 2026-08-01

### Added
Battery pack support. Individual battery packs can now be configured and polled independently of the inverter, each showing up as its own separate device in Home Assistant with its own sensors:
Battery SoC, Pack Voltage, Battery Temperature, Environmental Temperature, PCBA Temperature, Battery Current
Serial Number, Hardware Version, Model, and Firmware Version (diagnostic category)
The same BLE polling health diagnostics (Last Successful Read, Consecutive Failures, Cycle Duration) already available for the inverter
Battery packs are configured via a new Options flow (Settings → Devices & Services → the integration → Configure), where any discovered battery loggers (device names beginning HC:L101) can be selected. None are polled by default — this is fully opt-in.
Battery polling runs on its own 300-second interval, independently of the inverter's fast poll cycle, with the same consecutive-failure tolerance pattern used for the inverter — a battery BLE issue cannot affect inverter sensor availability, and issues with one battery cannot affect another.
### Changed
Added explicit display precision to the new battery voltage/current/temperature/SoC sensors, since Home Assistant's automatic precision detection can lock in at 0 decimal places if an entity's earliest readings happen to look like whole numbers.
### Notes
Battery packs must be visible to the same Bluetooth proxy already polling your inverter. As with the inverter itself, an M5Stack Atom Lite running ESPHome's Bluetooth proxy firmware is the only setup verified reliable for this integration — other Bluetooth sources may not connect to the battery packs reliably even if they can see the inverter.
Confirmed working against real hardware: two battery packs polled successfully in parallel with the inverter, with live SoC/voltage/current/temperature tracking correctly against the official app's own readings.

## [1.0.11] - 2026-07-07

### Changed

RTC Register L094 no longer uses SensorDeviceClass.TIMESTAMP. Previously this caused Home Assistant to show a relative "X ago" value on the entity row, requiring a tap into the detail view to see the actual date/time. It now displays the absolute date/time directly.
The underlying value is unchanged — still a proper, timezone-aware datetime derived from the raw epoch register — so this is a display-only change with no impact on the accuracy of the sensor.

## [1.0.10] - 2026-07-07

### Added

Firmware version sensors (Main, Safety, ARM) moved to the Diagnostics category, with clearer naming.
RTC/timezone diagnostic sensors: Timezone (L020), RTC Register L094 (Unix epoch timestamp, exposed as a proper Home Assistant timestamp entity), and RTC Daylight Saving Offset (L096) — useful for confirming the inverter's onboard clock hasn't drifted.

### Changed

Slow-poll rotation now covers 10 keys (up from 7), so each individual slow-tier sensor refreshes roughly every 5 minutes rather than 3.5. See README for details.

## [1.0.9] - 2026-07-06

### Fixed
Sensors no longer go unavailable on a single failed BLE read (#8). Previously, any read failure — even an isolated one-off — would cause the coordinator to raise UpdateFailed, which marked every sensor unavailable regardless of whether its underlying data was still valid.
The coordinator now tolerates transient failures, retaining last-known values and only escalating to UpdateFailed after MAX_CONSECUTIVE_FAILURES (default: 3) consecutive misses in a row.
Validation
Fix has been soak-tested overnight (~9 hours) in a live environment: 20 isolated single-cycle read failures occurred, none compounded past 1/3, and sensors remained available throughout the entire test window.
Technical details
Added MAX_CONSECUTIVE_FAILURES constant (const.py).
coordinator.py: _async_update_data now carries forward last-known values via the existing _build_data merge path on failures below threshold, instead of raising immediately on the first failure.
Thanks
Thanks to @PaulDGAL for the detailed original bug report that made this straightforward to diagnose and fix.

## [1.0.8] - 2026-07-03

### Fixed
- Load Power sensor now correctly nets off PV generation on non-AC-coupled
  (DC-coupled/hybrid) systems. Previously the calculation only read AC
  Coupled PV Power (P237), which stays at 0 on non-AC-coupled hardware,
  causing Load Power to be overstated by the full PV generation amount
  during daylight hours on those systems. Now sums P060 (PV Total Power)
  and P237, which are mutually exclusive by hardware type — one is always
  0 depending on coupling configuration — so the fix works correctly on
  both AC-coupled and non-AC-coupled systems without needing to know
  which type is connected.
- Corrected the battery sign convention used in the Load Power
  calculation. An interim version of this fix incorrectly applied the
  same -1.0 sign flip used by the displayed "Battery Power" sensor,
  which caused Load Power to be significantly overstated while charging
  (a 1700W charge was being added to Load instead of subtracted). The
  raw P069 register already uses the correct sign convention for this
  formula as-is; the -1.0 flip is specific to the separate, inverted
  user-facing "Battery Power" sensor and should not be reapplied here.

Thanks to a community contributor for identifying the original
non-AC-coupled gap and confirming register behaviour across both
hardware types.

## [1.0.7] - 2026-07-03

### Fixed

- Load Power sensor now correctly nets off PV generation on non-AC-coupled
  (DC-coupled/hybrid) systems. Previously the calculation only read AC
  Coupled PV Power (P237), which stays at 0 on non-AC-coupled hardware,
  causing Load Power to be overstated by the full PV generation amount
  during daylight hours on those systems. Now sums P060 (PV Total Power)
  and P237, which are mutually exclusive by hardware type — one is always
  0 depending on coupling configuration — so the fix works correctly on
  both AC-coupled and non-AC-coupled systems without needing to know
  which type is connected. Thanks to a community contributor for
  identifying the gap and confirming the register behaviour on their
  non-AC-coupled setup.

## [1.0.6] - 2026-07-02

### Fixed
- Time slot entities (`time.py`) no longer get stuck showing a requested
  value indefinitely after a failed write. Previously, if a BLE write
  timed out or the device didn't confirm success, `_pending_value` was
  never cleared, so the entity kept displaying the target time even though
  the device never actually accepted it. On failure, the entity now
  reverts to whatever the coordinator last actually read from the device.

## [1.0.5] - 2026-06-26

### Added
- Diagnostic sensors: Last BLE Read, Consecutive Failures, Cycle Duration
- Contributions from PaulDGAL

## [1.0.4] - 2026-06-26

### Changed
- Replaced flat 30-second polling with a two-tier fast/slow poll system

## [1.0.3] - 2026-06-26

### Fixed
- Load Power sign convention corrected using `abs(P237)`

## [1.0.2] - 2026-06-26

### Changed
- General reliability and polling improvements following initial release

## [1.0.1] - 2026-06-19

### Fixed
- Minor fixes following initial release

## [1.0.0] - 2026-06-19

### Added
- Initial release: local Bluetooth control for Hanchu iESS battery systems
- P/L-code protocol mapping including Grid Power, Battery Power, Battery
  Capacity, AC Coupled PV Power, and charge/discharge SOC limits
- `asyncio.Lock` to serialise BLE reads/writes
- CoordinatorEntity-based entities for charge/discharge time slots and
  sensors


[Unreleased]: https://github.com/upton68/hanchu-ess-ble/compare/v1.11.0...HEAD
[1.11.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.10.0...v1.11.0
[1.10.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.9.3...v1.10.0
[1.9.3]: https://github.com/upton68/hanchu-ess-ble/compare/v1.9.2...v1.9.3
[1.9.2]: https://github.com/upton68/hanchu-ess-ble/compare/v1.9.1...v1.9.2
[1.9.1]: https://github.com/upton68/hanchu-ess-ble/compare/v1.9.0...v1.9.1
[1.9.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.8.1...v1.9.0
[1.8.1]: https://github.com/upton68/hanchu-ess-ble/compare/v1.8.0...v1.8.1
[1.8.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.7.0...v1.8.0
[1.7.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.4.2...v1.5.0
[1.4.2]: https://github.com/upton68/hanchu-ess-ble/compare/v1.4.1...v1.4.2
[1.4.1]: https://github.com/upton68/hanchu-ess-ble/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.1.2...v1.2.0
[1.1.2]: https://github.com/upton68/hanchu-ess-ble/compare/v1.1.1...v1.1.2
[1.1.1]: https://github.com/upton68/hanchu-ess-ble/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.11...v1.1.0
[1.0.11]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.10...v1.0.11
[1.0.10]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.9...v1.0.10
[1.0.9]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.8...v1.0.9  
[1.0.8]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.7...v1.0.8
[1.0.7]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.6...v1.0.7  
[1.0.6]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.5...v1.0.6
[1.0.5]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.4...v1.0.5
[1.0.4]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.3...v1.0.4
[1.0.3]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.2...v1.0.3
[1.0.2]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/upton68/hanchu-ess-ble/compare/v1.0.0
