# Hanchu ESS BLE — Home Assistant Integration

A local Bluetooth (BLE) integration for Hanchu iESS battery storage systems, providing real-time sensor data and full write control of work mode, charge/discharge limits, SOC targets, and time slots — entirely over BLE, with no dependency on the Hanchu cloud.

> ⚠️ **This integration is not supported by Hanchu.** Use at your own risk. Incorrect settings may affect your inverter's operation. Always verify critical changes via the official Hanchu app.

---

## Background

This integration is a fork of [Blustery7752's hanchu-ess-ble](https://github.com/Blustery7752/hanchu-ess-ble), which provided the original BLE read-only foundation. Write control was developed by reverse-engineering the local BLE protocol with significant reference to [1ulk's Hanchu BLE Controller](https://1ulk.github.io/hanchu-controller) — a browser-based Web Bluetooth control panel whose `hanchu-params.js` parameter registry and `hanchu-controller.js` write implementation were invaluable in confirming the protocol structure and P/L-code mappings.

---

## Features

- **Real-time sensors**: Battery SOC, Battery Power, Battery Temperature, Battery Capacity, Grid Power, AC Coupled PV Power, Load Power (derived), Grid Frequency, L1 Voltage/Current, EPS sensors, and more
- **Individual battery pack monitoring**: optionally poll each battery pack's own BLE logger directly for per-pack SoC, voltage, current, and temperature — each pack shown as its own device, independent of the inverter's aggregate battery readings
- **Battery-only systems**: Hanchu batteries paired with another brand of inverter (e.g. LuxPower) can be added on their own, with the same per-pack sensors (see [Battery-only systems](#battery-only-systems))
- **Work Mode control**: switch between Self-consumption, Backup, User-defined, and Off-grid modes
- **Charge/Discharge Power Limits**: set maximum charge and discharge power in Watts
- **SOC controls**: Maximum Charge SOC, Minimum Discharge SOC (on-grid), Grid to Battery Charge Maximum
- **Time slot scheduling**: full control of all six charge and discharge time periods (User-defined mode)
- **Tiered polling**: real-time sensors update every 30 seconds; static values (firmware versions, hardware config) rotate through on a slower schedule, reducing BLE load
- **Fully local**: no cloud dependency — works even if the Hanchu cloud is unavailable
- **Staged writes with explicit confirmation**: changes to numeric limits, work mode, and time slots are staged locally and only sent to the device when you press **Confirm Write** — multiple changes can be queued and applied together in a single BLE connection, and **Discard Changes** cancels any staged edits without writing them

---

## Requirements

- A Hanchu iESS battery storage system with a compatible inverter, or Hanchu batteries with a third-party inverter (battery sensors only, see [Battery-only systems](#battery-only-systems))
- Home Assistant with Bluetooth support, or a Bluetooth proxy
- Home Assistant 2026.11 or newer uses the built-in **Marketplace** (Settings → Marketplace) to install community integrations; 2026.10 or older needs HACS installed
- A Bluetooth proxy is **strongly recommended** for reliable connectivity — onboard Bluetooth on HA hardware has been reported as unreliable with this integration across multiple setups. Use an ESP32 board running ESPHome's Bluetooth proxy firmware, placed within range of the inverter (see [Tested Bluetooth proxies](#tested-bluetooth-proxies) below). If you plan to use individual battery pack monitoring, the same proxy needs to be within range of the battery packs too — other Bluetooth sources have not been verified reliable for this integration, including for the inverter itself.

### Tested Bluetooth proxies

These boards have been confirmed working with this integration when running ESPHome's Bluetooth proxy firmware:

| Board | Chip | Confirmed by |
|---|---|---|
| M5Stack Atom Lite | ESP32 (PICO-D4) | Maintainer and community users — the reference setup (around £10 from The Pi Hut) |
| M5Stack AtomS3 Lite | ESP32-S3 | Paul Goffin (PaulDGAL), November 2026 |

Got the integration working reliably on a different board? Please [open an issue](https://github.com/upton68/hanchu-ess-ble/issues) with the board, ESPHome version and roughly how long you've run it, and it'll be added here.

---

## Installation

### Home Assistant 2026.11 or newer — via the Marketplace (recommended)

From 2026.11, HACS is built into Home Assistant as the **Marketplace**. You must be logged in as an administrator.

1. Go to **Settings → Marketplace**
2. In the upper-right corner, select **Add from link**
3. Under **GitHub link**, enter `upton68/hanchu-ess-ble` (or the full URL `https://github.com/upton68/hanchu-ess-ble`) and select **Add**
4. If asked for a **Type**, choose **Integration** and select **Add** again
5. Select **Hanchu ESS BLE** in the list, then select **Install**, check the version and select **Install** again
6. If the Marketplace asks you to restart, restart Home Assistant via **Settings → System → Repairs**, then continue with [Configuration](#configuration)

> **Upgrading an existing HACS install to 2026.11?** You don't need to do anything. On first start after the upgrade, Home Assistant moves everything from HACS (including this custom repository) into the Marketplace, and Hanchu ESS BLE keeps getting updates there. After installing an update, restart Home Assistant to apply it.

### Home Assistant 2026.10 or older — via HACS

1. In HACS, go to **Integrations → Custom repositories**
2. Add `https://github.com/upton68/hanchu-ess-ble` as an **Integration**
3. Search for "Hanchu ESS BLE" and install
4. Restart Home Assistant

### Manual

1. Copy the `custom_components/hanchu_ess_ble` folder into your HA `config/custom_components/` directory
2. Restart Home Assistant

---

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**
2. Search for **Hanchu ESS BLE**
3. Select your inverter from the discovered Bluetooth devices (device name begins with `HC:`)
4. The integration will connect and populate all entities automatically

### Adding individual battery packs (optional)

Battery pack monitoring is off by default — the inverter's own aggregate battery sensors (Battery SoC, Battery Power, Battery Temperature) work without any extra setup.

To monitor individual battery packs directly:

1. Go to **Settings → Devices & Services**, find the Hanchu ESS BLE integration
2. Click **Configure**
3. Select any discovered battery packs from the list (device names begin `HC:L101`)
4. Save — each selected battery will appear as its own device with its own sensors

Battery packs poll on a 300-second interval, independently of the inverter's faster poll cycle. To add or remove batteries later, revisit **Configure** at any time.

### Battery-only systems

If your Hanchu batteries are paired with **another brand of inverter** (for example LuxPower), the integration can add just the batteries. When you add the integration and no Hanchu inverter (`HC:L110…` and similar) is in range, it looks for Hanchu batteries (`HC:L101…`) instead and offers to add those:

1. Go to **Settings → Devices & Services → Add Integration** and search for **Hanchu ESS BLE**
2. Give the system a name and tick the batteries to add (all those in range are ticked by default)
3. Submit — each battery appears as its own device

You get the same per-pack sensors as above (SoC, pack voltage, current, temperatures, model, firmware and the BLE health diagnostics). There are no inverter sensors, controls, Confirm Write or Sync Clock in this mode, since the inverter isn't Hanchu's. Batteries aren't discovered automatically, so start from **Add Integration**.

Batteries are polled every **60 seconds** by default, one after another rather than all at once, so a single Bluetooth proxy isn't asked for more connections than it has. Change the interval (60–3600 seconds) or add and remove batteries under **Configure**. With many batteries, allow a few seconds per battery: if a cycle is still running when the next is due, that next one is skipped rather than overlapped.

A battery can only belong to one entry, so batteries already added (to a battery-only entry or under an inverter) aren't offered again.

---

## Entities

### Controls

| Entity | Description |
|---|---|
| Work Mode | Select: Self-consumption, Backup, User-defined, Off-grid |
| Charge Power Limit | Maximum battery charge power (W). Its upper limit comes from your inverter model, see below |
| Discharge Power Limit | Maximum battery discharge power (W). Its upper limit comes from your inverter model, see below |
| Maximum Charge SOC | Upper SOC limit — battery charges to this level then stops (%) |
| Minimum Discharge SOC | On-grid hard floor — battery will not discharge below this level (%) |
| Grid to Battery Charge Maximum | Upper SOC limit for grid-to-battery charging (%) |
| Charge Slot 1–3 Start/End | Charge time periods for User-defined mode |
| Discharge Slot 1–3 Start/End | Discharge time periods for User-defined mode |
| Confirm Write | Applies all currently staged changes to the device in a single BLE connection |
| Discard Changes | Cancels all currently staged changes without writing them to the device |
| Inverter Power | Full power on/off for the inverter (grid relay + solar + battery + EPS) — see warning below |
| Intelligent Battery Preheating | Switch (L108), disabled by default — heated batteries only, see below |
| Battery Preheating Manual | Switch (L114), disabled by default — heated batteries only, see below |
| Battery Recovery Start / Stop | Buttons (P511), disabled by default — deep-discharge rescue only, see below |

### New in v1.2.0: Staged Writes & Confirmation

Previously, changing a number, select, or time entity wrote to the device immediately — each change triggered its own BLE connection. As of this release, changes are **staged** locally instead:

- Change any control (a limit, work mode, or a time slot) and the new value shows immediately in Home Assistant, but nothing is sent to the device yet.
- The **Confirm Write** button becomes available whenever there's at least one staged change. Pressing it opens a single BLE connection and writes every staged change in sequence, then disconnects.
- The **Discard Changes** button clears all staged changes and reverts the affected entities to their last known device values, without writing anything.
- If changes are left unconfirmed for 5 minutes, they're automatically discarded and the entities revert on their own.
- While a Confirm Write is in progress, both buttons become unavailable until it completes, to prevent overlapping write attempts.

This groups related changes (e.g. a charge start and end time) into one BLE session instead of one per field, and gives an explicit review-and-apply step before anything reaches the device. **If you have automations that relied on the previous immediate-write behaviour for these entities, they will need to call the Confirm Write button (or the equivalent service) after making changes.**

### Inverter Power Switch (P500)

> ⚠️ **Read this before using the Inverter Power switch.** Turning this Off does not just disconnect from the grid — it stops **solar production, battery charge/discharge, and EPS/backup output** all together, the same as flicking the physical AC isolator switch. If there's a grid outage while the inverter is off, there is **no backup power** for the house during that window.

Switching either direction takes roughly 50 seconds and several audible relay clicks to fully complete, during which the inverter's own front panel goes completely blank with no partial or intermediate indication — this is expected behaviour of the hardware itself (confirmed to match both the physical isolator switch and the official Hanchu app), not a fault in this integration.

While a command is in progress, the switch shows as **unavailable** with a "transitioning" icon, and will not accept another press until the change is confirmed or a 90-second safety timeout elapses — this prevents repeated presses from piling up during the transition.

**Asymmetric confirmation timing**: real-hardware testing found that P500 reports the commanded value almost as soon as it's accepted by the device — not once the change has actually finished physically completing. Turning Off is genuinely fast (a few seconds), but turning On was observed reading back as "on" roughly 20 seconds in, well before the inverter had visibly finished its ~50-second restart sequence. To avoid the switch misleadingly showing "On" while the inverter is still restarting, it deliberately holds the transitioning state for a minimum floor per direction (10s for Off, 45s for On) before trusting a polled value match, regardless of how quickly the register itself updates. These floors were tuned against one specific inverter/firmware combination and may need adjusting for others.

**Strongly recommended**: this switch writes immediately, unlike the staged number/select/time entities above — there is no Confirm Write step to catch an accidental tap. Add a `confirmation` prompt to its dashboard card so a tap can't trigger this by mistake:

```yaml
type: tile
entity: switch.inverter_power
name: Inverter Power
icon: mdi:power
tap_action:
  action: toggle
  confirmation:
    text: >-
      This will fully power cycle the inverter — solar, battery, and EPS
      backup will all stop for up to a minute. Are you sure?
```

Note that this confirmation prompt is a Lovelace-level safeguard only — it protects against an accidental tap on the dashboard, but does not stop an automation or script from calling the underlying service directly. Treat this switch with the same care you'd give the physical isolator.

### Battery Heating (L108 / L114 / B183)

> ℹ️ **Only for systems with heated battery packs.** These entities are created for everyone but **disabled by default**. If your batteries don't have built-in heating, leave them disabled, because they won't do anything useful. In Hanchu's own configuration, the battery heating setting is offered for these battery models: HOME-ESS-LV-5.12K-M, HOME-ESS-LV-9.4K-H, POLA-16L-P-4G and POLA-16L-P.

> ⚠️ **Removed from Hanchu's app (December 2026).** Hanchu have removed the battery preheating switch from their app and web console. Their reason isn't known yet. The setting (L108) can still be read and written over Bluetooth, so this integration still offers it. Until Hanchu explain, we suggest leaving it at its current value rather than changing it. Removing a switch from the app doesn't turn the heating off: whatever L108 is set to stays in effect. This note will be updated once the reason is known.

Battery heating is controlled in two places, and both need to be on for heating to work:

| Entity | Device | Register | What it does |
|---|---|---|---|
| Heating Control | Each battery pack | B183 | **Read-only sensor.** Shows the battery's own master switch for its heating hardware (1 = on, 0 = off). Requires the pack to be configured under **Adding individual battery packs**. Note that unheated packs also read 1, so this shows the setting, not whether the pack has a heater. |
| Intelligent Battery Preheating | Inverter | L108 | Switch. Lets the inverter warm the batteries automatically when they're cold. |
| Battery Preheating Manual | Inverter | L114 | Switch. Turns preheating on manually. Hanchu's own menu notes this **only works below 5°C with no battery fault**. |

**Why Heating Control is read-only:** the battery acknowledges a write to B183 over Bluetooth but doesn't apply it, so the value stays the same. Changing it through Hanchu's own app and cloud was also unreliable in testing. Rather than offer a switch that doesn't work, the integration shows the value so you can check heating is enabled. If it reads 0, change it with the Hanchu app or your installer.

The two inverter switches write immediately when toggled (there's no Confirm Write step). After a write, the switch shows the new state until a poll confirms it, for up to 90 seconds. If the device still reports something different after that, the switch reverts to the real value and a warning is logged. Expect this for **Battery Preheating Manual** in mild weather, because the inverter refuses manual preheat above 5°C (the Hanchu app reports "Setting Failed" in the same situation).

Each inverter register also has a raw diagnostic sensor (disabled by default) showing the value the device reports.

### Battery Recovery (P511)

> ⚠️ **Rescue tool only.** Battery Recovery is for a battery whose BMS has shut itself down after deep over-discharge and won't wake up on its own. Don't use it during normal operation. Hanchu's own menu notes it needs **at least 500W of PV input** to operate.

This is exposed as two buttons, **Battery Recovery Start** (writes 10) and **Battery Recovery Stop** (writes 5), rather than a switch. That's because P511 reads back as empty (null) when no recovery is in progress, so a switch would sit at "unknown". Both buttons are disabled by default and write immediately. The **Battery Recovery Status** diagnostic sensor (disabled by default) shows the raw value P511 reports.

### Sensors (enabled by default)

| Entity | Description |
|---|---|
| Battery SoC | State of charge (%) |
| Battery Power | Charge/discharge power — positive = charging, negative = discharging (W) |
| Battery Temperature | Battery temperature (°C) |
| Battery Capacity | Rated battery capacity (kWh) |
| Grid Power | Grid import/export — positive = importing, negative = exporting (W) |
| AC Coupled PV Power | AC-coupled solar generation (W) |
| Load Power | Derived house load — Grid + AC PV + Battery (W) |
| Grid Frequency | AC grid frequency (Hz) |
| L1 Voltage | Grid line voltage (V) |
| L1 Current | Grid line current (A) |
| EPS Voltage/Current/Frequency/Power | Emergency power supply readings |
| Inverter Model, Rated AC Power, Battery Power Maximum | Diagnostic. See below |

### Inverter model detection

The inverter reports its model name over Bluetooth (register P003, e.g. `HESS-HY-S-5.0K`). The integration looks it up in a table of Hanchu models, the same table the [hanchu-ess-ha](https://github.com/upton68/hanchu-ess-ha) cloud integration uses, and:

- **Shows the real model name** on the device card.
- **Sets the upper limit of Charge and Discharge Power Limit** to the model's battery maximum.
- **Provides three diagnostic sensors:** Inverter Model, Rated AC Power and Battery Power Maximum.

Battery power and AC rating aren't always the same:

| Inverter | Battery Power Maximum | Rated AC Power |
|---|---|---|
| Single-phase HESS-HY-S-3.0K / 3.68K / 4.0K / 5.0K / 6.0K | 5000 W | 3000 / 3680 / 4000 / 5000 / 6000 W |
| Single-phase HESS-HY-S-7.0K / 8.0K / 10.0K | Same as AC | 7000 / 8000 / 10000 W |
| Three-phase HESS-HY-T and commercial CESS-HY models | Same as AC | Model rating |

For Predbat, **Battery Power Maximum** is the value for `battery_rate_max`, and **Rated AC Power** is the value for `inverter_limit`.

If the model isn't in the table, the power limits fall back to the inverter's own Inverter Power Limit (P005), as before, and the two power sensors show as unknown. The Inverter Model sensor still shows whatever the inverter reports. If yours isn't recognised, please open an issue with that value.

### Sensors (disabled by default)

Battery Voltage, Battery Current, Active Power, Reactive Power, Power Factor, Battery Charge Today, Battery Discharge Today, PV Energy Today/Total, EPS Energy Today/Total.

### Battery pack sensors (per pack, opt-in via Configure)

Each configured battery pack appears as its own device with the following sensors:

| Entity | Description |
|---|---|
| Battery SoC | State of charge, as reported directly by that pack (%) |
| Pack Voltage | Total voltage of that pack (V) |
| Battery Current | Charge/discharge current for that pack (A) |
| Remaining Capacity | Charge left in the pack (Ah) |
| Min Cell Temperature | The lowest of the pack's cell temperature sensors (°C). Called **Battery Temperature** before 1.11.0 |
| Max Cell Temperature, Cell Temperature Difference | Highest cell temperature, and the gap between highest and lowest (°C). The difference sensor lists every reading as an attribute |
| Min Cell Voltage, Max Cell Voltage | Lowest and highest of the pack's 16 cell voltages (V) |
| Cell Voltage Difference | Gap between the highest and lowest cell (mV), a measure of cell balance. Lists every cell voltage, and which cells are lowest and highest, as attributes |
| Environmental Temperature | Ambient temperature at the pack (°C) |
| MOS Temperature | Temperature of the pack's MOS power switches (°C), as Hanchu Cloud reports it. Called **PCBA Temperature** before 1.11.0 |
| Lifetime Charge, Lifetime Discharge | Total charge in and out of the pack over its life (Ah) |
| Lifetime Energy Discharged | Total energy out of the pack over its life (kWh). Can be used in the Energy dashboard |
| Battery SOH, Full Charge Capacity, Cycle Count | Diagnostic. State of health as estimated by the BMS (%), capacity at full charge (Ah), and charge cycles. The BMS counts one cycle per 80% of design capacity discharged |
| Design Capacity, Cell Count, Temperature Sensor Count | Diagnostic. Fixed details of the pack |
| Charge FET (probable), Discharge FET (probable) | Diagnostic binary sensors. Probably whether the BMS is allowing charge and discharge; on in normal use. Their meaning hasn't been confirmed yet, hence "(probable)" |
| Serial Number, Hardware Version, BMS Firmware Version | Diagnostic identification fields. **BMS Firmware Version** was called **Firmware Version** before 1.11.0. Also shown on the battery's device card, with the firmware's build date |
| Logger Firmware Version | Diagnostic. Firmware of the pack's own Bluetooth/WiFi logger, separate from the BMS firmware |
| Logger Uptime | Diagnostic, disabled by default. Seconds since the pack's logger last restarted |
| BMS Code | Diagnostic, disabled by default. Code reported by the pack (B146), e.g. `HC05`. Its meaning isn't known yet, and it isn't the pack model |
| Unknown B111 | Diagnostic, disabled by default. A register whose meaning isn't known yet (reads 2 on every pack seen) |
| Battery Model | Diagnostic. The pack model, worked out from its cell configuration, e.g. Home-ESS-LV-9.4K. Also shown on the battery's device card |
| Cell Configuration | Diagnostic. Cells in series and capacity as reported by the pack (B147), e.g. `16S184AH` |

**Individual cell readings** aren't separate entities (that would be 16 voltages and 4 temperatures per pack). They're attributes of the two difference sensors instead. To see them, open the sensor and expand **Attributes**:

| Sensor | Attributes |
|---|---|
| Cell Voltage Difference | `cell_voltages` (one per cell, V), `lowest_cell`, `highest_cell` |
| Cell Temperature Difference | `cell_temperatures` (one per sensor, °C), `lowest_cell`, `highest_cell` |

Cells are numbered from 1, so `lowest_cell: 16` means the last cell. To use one reading in a template or card, take it from the list, counting from 0. For example, cell 4 on pack F726:

```jinja
{{ state_attr('sensor.hanchu_battery_f726_cell_voltage_difference', 'cell_voltages')[3] }}
```

Live values, cell readings and lifetime counters are read every poll. The fixed details and the logger's firmware and uptime are read on the first poll and then once an hour.

Renamed sensors keep their entity IDs and history, so automations and dashboards using them keep working. Only the displayed name changes (unless you've renamed them yourself).

**Battery Model** is worked out from the Cell Configuration. So far only `16S184AH` (Home-ESS-LV-9.4K) has been confirmed. Any other layout shows as `Unknown (<layout>)`; please open an issue with that value and your pack's model so it can be added. Over Bluetooth there's no way to tell a heated pack from an unheated one (both report the same values, and the Heating Control register reads 1 on both), so the model never shows a heated suffix. The [hanchu-ess-ha](https://github.com/upton68/hanchu-ess-ha) cloud integration can tell them apart.

These are independent per-pack readings, distinct from the inverter's aggregate Battery SoC/Power/Temperature sensors — useful for spotting imbalance between packs on multi-battery systems.

### New in v1.0.10: Firmware & RTC Diagnostics

Firmware version sensors (Main, Safety, ARM) are now categorised under
Diagnostics. Three new diagnostic sensors have also been added to help
verify the inverter's onboard clock:

- **Timezone** (`L020`) — IANA timezone string reported by the DTU (e.g. `Europe/London`)
- **RTC Register L094** — the DTU's current Unix epoch time, exposed as a proper Home Assistant timestamp
- **RTC Daylight Saving Offset** (`L096`) — DST offset in minutes (e.g. `60` during BST, `0` during GMT)

These are most useful for troubleshooting: if `RTC Register L094` reads
noticeably different from actual current time, it indicates the inverter's
onboard clock has drifted, which could affect any scheduling that relies on
the inverter's own internal clock rather than commands sent live from Home
Assistant.

### Experimental: Sync Clock

Normally the Hanchu cloud keeps the inverter's clock and daylight-saving
offset correct. If it can't (for example the logger is offline or cloud
access is lost), the **Sync Clock** button can correct them locally.

> ⚠️ This writes to the inverter's clock, which every User-Defined schedule
> depends on. It hasn't been widely tested yet. The button is disabled by
> default; run the service with `dry_run: true` first.

It reads the current values, then writes only what's wrong:

- **L096** in minutes, from Home Assistant's time zone (60 in BST, 0 in GMT)
- **L094** as UTC epoch seconds, if it's more than 60 seconds out

It reads both back afterwards and reports an error if they don't match. It
won't run if the inverter's time zone (L020) differs from Home Assistant's,
or while a Confirm Write is in progress.

---

## Services

In addition to the automatable entities above, this integration exposes services for advanced use.

### `hanchu_ess_ble.sync_clock` (experimental)

Same check as the Sync Clock button, but returns the values before and after
so you can see exactly what happened. Defaults to a dry run.

```yaml
action: hanchu_ess_ble.sync_clock
data:
  dry_run: true   # set to false to actually write
  force: false    # true writes both registers even if they look correct
response_variable: result
```

### `hanchu_ess_ble.confirm_write`

Flush all currently staged changes to the device in a single BLE connection, returning proper success/failure feedback. This is the automation-facing equivalent of pressing the **Confirm Write** button — useful when an automation (e.g. a Predbat bridge script) needs to know definitively whether a batch of staged changes was actually written, rather than relying on a button press with no response.

This service takes no fields — it flushes whatever is currently staged for the configured device. If multiple Hanchu BLE devices are configured, it acts on whichever is found first.

Returns:

| Field | Description |
|---|---|
| `success` | `true` if the confirm succeeded, or if there was nothing staged to confirm; `false` if the write failed |
| `message` | Human-readable detail — e.g. `"Confirmed"`, `"Nothing staged to confirm"`, or the error if it failed |

Example automation action:

```yaml
- action: time.set_value
  target:
    entity_id: time.hc_yourdevice_charge_slot_1_start
  data:
    time: "06:00:00"
- action: hanchu_ess_ble.confirm_write
  response_variable: result
- if:
    - condition: template
      value_template: "{{ not result.success }}"
  then:
    - action: notify.mobile_app_yourphone
      data:
        message: "Hanchu BLE write failed: {{ result.message }}"
```

### `hanchu_ess_ble.read_registers`

Read-only diagnostic. Reads any register keys once, from the inverter or from a configured battery pack, and returns the raw values. It doesn't create entities or write anything, and it uses the same BLE connection lock as normal polling, so it never overlaps a poll. Useful for checking whether a register is supported on your hardware before asking for it to be added.

| Field | Description |
|---|---|
| `keys` | List of register keys, e.g. `["L108", "L114", "P511"]` |
| `battery_address` | Optional. Bluetooth address of a configured battery pack. Leave empty to read from the inverter. Required on a battery-only system. |

Returns `success`, `device`, `values` (key → raw value) and `missing` (keys the device didn't answer). Run it from **Developer Tools → Actions** with "Return response" ticked:

```yaml
action: hanchu_ess_ble.read_registers
data:
  keys: ["B183"]
  battery_address: "84:1F:E8:44:00:9E"
```

---

## Predbat Integration

The Hanchu iESS also works with [Predbat](https://github.com/springfall2008/batpred) using this local BLE integration instead of the cloud one — useful if you'd rather not depend on cloud connectivity for live battery control, or if you're already using this integration for local monitoring and want the same connection driving Predbat too.

Predbat integrates with the BLE version the same way it does the cloud version — via Predbat's generic Service API — but the write side works differently, since BLE has no single-call equivalent to the cloud's `iotSet`/`write_settings`. Instead, a bridge script stages the affected charge/discharge slot 1 time entities (via `time.set_value`, the same entities documented above) and then calls `hanchu_ess_ble.confirm_write` to flush them together in one BLE connection.

At a high level, the pattern is:

1. Predbat's `charge_start_service`/`discharge_start_service`/`_stop_service` hooks (in `apps.yaml`) point at a small bridge script.
2. The script sets the relevant slot 1 time entities directly from Predbat's own time sensors, always zeroing the unused pair (charge or discharge) so slot 1 only ever reflects the one action Predbat currently intends.
3. The script calls `hanchu_ess_ble.confirm_write`, retrying once on failure and notifying if both attempts fail.
4. A separate automation watches Predbat's charge/discharge end-time sensors and re-stages+confirms the affected slot if the window changes mid-session (e.g. Predbat recalculating).

This mirrors the cloud integration's `write_settings`-based bridge pattern, adapted for BLE's per-register write model rather than a single batched API call. Full setup instructions — the helpers, the bridge script, the mid-window end-time automation, the daily-energy helpers and an `apps.yaml` template — are in **[docs/predbat-bridge.md](docs/predbat-bridge.md)**. This is a community setup and is not part of the official Predbat documentation.

**Note**: unlike the cloud integration, the BLE integration writes directly to raw Hanchu register codes (`L005`/`L006`/`L011`/`L012` for charge/discharge slot 1) rather than the cloud API's `TCT_START_1`/`TDT_START_1`-style field names — anyone adapting their own cloud-based Predbat automations should map by register/entity, not by cloud field name.

---

## Polling

Registers are split into two tiers to reduce BLE load on the inverter:

**Fast poll (every 30 seconds)** — real-time values: power flows, battery SOC, voltage, current, temperature, grid readings, work mode, charge/discharge slots and limits.

### Slow-Poll Rotation

Static or rarely-changing values (firmware versions, hardware configuration,
RTC/timezone diagnostics) are polled one key per cycle on a rotating basis,
rather than every cycle. With the default 30-second scan interval and 10
slow-poll keys, each individual slow-tier sensor refreshes approximately
every 5 minutes.
Slow poll values persist their last known reading between updates — sensors will not show as unavailable simply because a slow register was not included in the current cycle.

**Startup behaviour** — after a restart, slow-tier sensors will show as unavailable for the first few minutes while the rotation works through all seven slow keys for the first time (~3.5 minutes at the default interval). This is expected and not a sign of a problem.

**Cycle duration variation** — BLE read times can vary between cycles (typically 6–17 seconds has been observed). This is believed to be partly caused by the inverter handling cloud polling requests simultaneously, which occasionally delays its BLE response. Value persistence means this variation does not cause sensors to go unavailable.

### Battery Pack Polling

Individual battery packs (if configured alongside an inverter) poll on a separate, much slower 300-second interval, since SoC/voltage/temperature change gradually and don't need the inverter's faster cadence. Each battery reads all of its sensor values in a single BLE connection per cycle, rather than the tiered fast/slow approach used for the inverter. Battery polling failures follow the same consecutive-failure tolerance as the inverter, and are tracked independently per pack — one battery's BLE issues cannot affect another battery or the inverter.

On a [battery-only system](#battery-only-systems) the batteries are the only data, so they poll every 60 seconds by default (configurable, 60–3600), one after another.

### Setup time

Setting up the integration waits for a first BLE read from each device before the entry finishes loading: the inverter, then each configured battery pack in turn (on a battery-only system, just the packs in turn). On a healthy system this takes about 10–30 seconds. It can take over a minute if the Bluetooth proxy is busy or out of range, or a device isn't responding, because each BLE operation is allowed up to 60 seconds before it's abandoned.

On Home Assistant 2026.12 or newer, the startup details and the integration's **Health** dialog show how long each integration took to set up. Hanchu ESS BLE will often appear among the slowest for this reason. That's expected and not a fault on its own.

---

## Known Limitations

- **Daily grid import/export energy** — not available over the local BLE protocol on tested hardware/firmware. The official app shows these figures, but the corresponding BLE keys were not found to return data despite exhaustive testing.
- **AC Coupled PV Power** — the sign convention of P237 varies between hardware and firmware versions. Some systems return a positive value when generating, others return negative. The raw sensor reflects whatever the inverter reports. The derived Load Power sensor uses the absolute value of P237 so it calculates correctly regardless of which convention your system uses.
- **Fast charge/discharge** — not available locally. This feature appears to be cloud-only on tested hardware.
- **DC-coupled PV sensors** (PV1/PV2 Voltage/Current, PV Total Power) — will read zero on AC-coupled systems where solar is connected via a separate inverter rather than directly into the Hanchu's DC inputs.
- **This integration is not supported by Hanchu.** It was developed independently by reverse-engineering the local BLE protocol.
- **Battery pack visibility** — battery packs must be within range of, and previously discovered by, your Bluetooth proxy before they'll appear as selectable options in Configure. If a battery isn't listed, check it's showing as a discovered device under Settings → Devices & Services → Bluetooth before trying again.
- **Staged writes are not device-level atomic** — when Confirm Write applies multiple staged changes, each is still sent as its own write within the single BLE connection, one after another. There's a brief window where an earlier change has been applied and a later one hasn't yet. If a write in the middle of a batch fails, the changes already applied are not rolled back, and the remaining staged changes stay pending for retry.
- **Inverter Power switch is not staged** — unlike the number/select/time entities, it writes immediately and is not part of the Confirm Write/Discard Changes flow. A dashboard confirmation prompt is strongly recommended (see above) since there is no other safeguard against an accidental tap.
- **Confirm Write is global per device, not per-edit** — if an automation triggers Confirm Write (or calls the underlying service) while you have an unrelated change staged on the dashboard but haven't pressed Confirm yourself, your staged change will be applied too, and the buttons will show as unavailable immediately afterward. This is expected given the buffer is shared per device rather than scoped per user or session. In practice this requires a manual edit and an automation-triggered confirm to overlap within the same short window, which is unlikely in typical single-user home use, but worth being aware of if you have automations that call Confirm Write directly.

---

## Protocol Notes

The Hanchu iESS communicates over BLE using AES-128-CFB8 encryption with a per-session key derived from a handshake token. Reads use `act: "1"` and writes use `act: "3"` in a JSON payload sent to the write characteristic (`0000ff02-...`), with responses arriving via notifications on the read characteristic (`0000ff01-...`).

For a comprehensive mapping of all known P/L-codes, see the [protocol mapping reference](docs/hanchu-ble-local-protocol-mapping.md) included in this repository.

---

## Reporting Problems & Contributing

Please raise bugs and feature requests as [GitHub issues](https://github.com/upton68/hanchu-ess-ble/issues) using the templates. For bugs, attach a **Download diagnostics** export (Settings → Devices & services → Hanchu ESS BLE → ⋮ → Download diagnostics). It shows BLE health and the latest register values, with Bluetooth addresses, logger names and serial numbers removed.

On Home Assistant 2026.12 or newer, please also include what the integration's **Health** dialog shows (Settings → Devices & services → Hanchu ESS BLE → ⋮ on the entry → **Health**): entity availability, recent errors and warnings, and setup time.

To work on the integration, see [CONTRIBUTING.md](CONTRIBUTING.md) for setup, the test suite (no Bluetooth hardware needed), deploy tools, and the extra requirements for changes that write to the inverter or batteries.

---

## Credits

- **[Blustery7752](https://github.com/Blustery7752/hanchu-ess-ble)** — original `hanchu-ess-ble` Home Assistant integration, which provided the BLE connection, encryption, and read foundation this fork builds on
- **[1ulk](https://github.com/1ulk/1ulk.github.io)** — browser-based Hanchu BLE Controller, whose `hanchu-params.js` parameter registry and `hanchu-controller.js` write implementation were essential references for the write protocol and P/L-code mappings
- **PaulDGAL** — real-world testing and community feedback that identified BLE load as the root cause of sensor unavailability issues, and proposed the tiered polling approach and the sensor value persistence improvement that became v1.0.2. Also carried out the initial investigation and hands-on hardware testing of the inverter power switch (P500) — including confirming its behaviour and full transition timing on real hardware — which the Inverter Power Switch feature is built on.

---

## Disclaimer

This is an independent community project with no affiliation with or support from Hanchu. Use at your own risk. The authors accept no liability for any damage to equipment or loss of functionality resulting from use of this integration.
