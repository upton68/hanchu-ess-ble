"""Battery entities from the issue #38 register map: cell statistics,
lifetime counters, FET flags, logger firmware/uptime, renames and the
device card."""

from __future__ import annotations

import pytest

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.hanchu_ess_ble.const import DOMAIN
from custom_components.hanchu_ess_ble.models import battery_device_details
from custom_components.hanchu_ess_ble.sensor import BATTERY_REGISTER_SENSORS, _cell_values

from .integration_setup import BATTERY, INVERTER


def _battery_state(harness, platform, suffix):
    return harness.state(platform, suffix, BATTERY)


async def test_cell_voltage_statistics(harness):
    assert float(_battery_state(harness, "sensor", "cell_voltage_min").state) == 3.328
    assert float(_battery_state(harness, "sensor", "cell_voltage_max").state) == 3.341
    difference = _battery_state(harness, "sensor", "cell_voltage_difference")
    assert float(difference.state) == 13.0  # mV
    assert difference.attributes["unit_of_measurement"] == "mV"
    assert len(difference.attributes["cell_voltages"]) == 16
    assert difference.attributes["lowest_cell"] == 16
    assert difference.attributes["highest_cell"] == 14


async def test_cell_temperature_statistics(harness):
    assert float(_battery_state(harness, "sensor", "cell_temperature_max").state) == 14.8
    difference = _battery_state(harness, "sensor", "cell_temperature_difference")
    assert float(difference.state) == 0.5
    assert difference.attributes["cell_temperatures"] == [14.3, 14.8, 14.3, 14.5]
    # The minimum is B039 itself.
    assert float(_battery_state(harness, "sensor", "b039").state) == 14.3


async def test_lifetime_and_capacity_sensors(harness):
    energy = _battery_state(harness, "sensor", "b033")
    assert float(energy.state) == 4569.3
    assert energy.attributes["device_class"] == "energy"
    assert energy.attributes["state_class"] == "total_increasing"
    assert int(_battery_state(harness, "sensor", "b031").state) == 87885
    assert int(_battery_state(harness, "sensor", "b048").state) == 596
    assert int(_battery_state(harness, "sensor", "b045").state) == 98
    assert float(_battery_state(harness, "sensor", "b047").state) == 157.12


async def test_fet_binary_sensors(harness):
    assert _battery_state(harness, "binary_sensor", "b107").state == "on"
    assert _battery_state(harness, "binary_sensor", "b108").state == "off"


async def test_logger_firmware_shown_and_uptime_off_by_default(harness):
    assert _battery_state(harness, "sensor", "l023").state == "2.4.2"
    # The harness enables every entity, so check the defaults directly.
    assert BATTERY_REGISTER_SENSORS["L024"].entity_registry_enabled_default is False
    assert BATTERY_REGISTER_SENSORS["B111"].entity_registry_enabled_default is False
    assert BATTERY_REGISTER_SENSORS["L023"].entity_registry_enabled_default is True
    assert int(_battery_state(harness, "sensor", "l024").state) == 595290


async def test_renamed_entities_keep_their_unique_ids(harness):
    registry = er.async_get(harness.hass)
    names = {
        ("sensor", "b039", BATTERY): "Min Cell Temperature",
        ("sensor", "b148", BATTERY): "BMS Firmware Version",
        ("sensor", "b040", BATTERY): "MOS Temperature",
        ("sensor", "l023", INVERTER): "Logger Firmware Version",
    }
    for (platform, suffix, address), name in names.items():
        entry = registry.async_get(harness.entity_id(platform, suffix, address))
        assert entry.original_name == name


async def test_battery_device_card_shows_firmware_and_serial(harness):
    device = next(
        d
        for d in dr.async_entries_for_config_entry(dr.async_get(harness.hass), harness.entry.entry_id)
        if (DOMAIN, BATTERY) in d.identifiers
    )
    assert device.sw_version == "2.0.6 (250527)"
    assert device.hw_version == "T37"
    assert device.serial_number == "BATTERY-SERIAL"


async def test_device_card_follows_firmware_change(harness):
    harness.battery.registers["B148"] = "2.0.7"
    battery = harness.coordinator.battery_coordinators[0]
    battery._last_slow_read = None  # make the next cycle read the slow keys
    await battery.async_refresh()
    await harness.hass.async_block_till_done()
    device = next(
        d
        for d in dr.async_entries_for_config_entry(dr.async_get(harness.hass), harness.entry.entry_id)
        if (DOMAIN, BATTERY) in d.identifiers
    )
    assert device.sw_version == "2.0.7 (250527)"


@pytest.mark.parametrize(
    "raw",
    [None, "3.332", [], ["3.3", "bad"], 7],
)
def test_cell_values_ignore_unusable_replies(raw):
    assert _cell_values(raw) is None


def test_device_details_skip_unread_values():
    assert battery_device_details({"B148": "2.0.6"}) == {"sw_version": "2.0.6"}
    assert battery_device_details(None) == {}
