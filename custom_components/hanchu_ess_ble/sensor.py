"""Sensor entities for the Hanchu ESS BLE integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EntityCategory,
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .models import (
    MODEL_KEY,
    battery_layout,
    battery_model_from_values,
    model_from_values,
)
from .const import FAST_POLL_KEYS, SLOW_POLL_KEYS, DOMAIN
from .coordinator import (
    HanchuBatteryCoordinator,
    HanchuBatteryStation,
    HanchuBleCoordinator,
)
from .entity import HanchuBatteryCoordinatorEntity, HanchuCoordinatorEntity

UNIT_VAR = "var"
UNIT_AMP_HOURS = "Ah"

REGISTER_SCALE_FACTORS: dict[str, float] = {
    "P071": 100.0,
    "P069": -1.0,
    "P088": 0.0512,
}

DISABLED_BY_DEFAULT_KEYS: set[str] = {
    "P055",
    "P056",
    "P057",
    "P067",
    "P068",
    "P075",
    "P076",
    "P638",
    "P639",
    "P651",
    "L005", "L006", "L007", "L008", "L009", "L010",
    "L011", "L012", "L013", "L014", "L015", "L016",
    "L017", "L018", "L074", "P647", "P648",
    # Raw mirrors of the heating/recovery controls — the switches and
    # buttons are the primary entities; these are for diagnostics only.
    "L108", "L114", "P511",
}

SENSORS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="rssi",
        translation_key="rssi",
        icon="mdi:bluetooth",
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


def _register_description(
    key: str,
    name: str,
    *,
    enabled_default: bool = True,
    **kwargs,
) -> SensorEntityDescription:
    """Build a register sensor description with a default enabled state."""

    return SensorEntityDescription(
        key=key,
        name=name,
        entity_registry_enabled_default=enabled_default,
        **kwargs,
    )


REGISTER_SENSORS: dict[str, SensorEntityDescription] = {
    "L108": _register_description(
        key="L108",
        name="Intelligent Battery Preheating Status",
        entity_category=EntityCategory.DIAGNOSTIC,
        enabled_default=False,
    ),
    "L114": _register_description(
        key="L114",
        name="Battery Preheating Manual Status",
        entity_category=EntityCategory.DIAGNOSTIC,
        enabled_default=False,
    ),
    "P511": _register_description(
        key="P511",
        name="Battery Recovery Status",
        entity_category=EntityCategory.DIAGNOSTIC,
        enabled_default=False,
    ),
    "P005": _register_description(
        key="P005",
        name="Inverter Power Limit",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        enabled_default=False,
    ),
    "P006": _register_description(
        key="P006",
        name="Main Firmware Version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "P007": _register_description(
        key="P007",
        name="Safety Firmware Version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "P024": _register_description(
        key="P024",
        name="PV1 Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P025": _register_description(
        key="P025",
        name="PV1 Current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P026": _register_description(
        key="P026",
        name="PV2 Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P027": _register_description(
        key="P027",
        name="PV2 Current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P028": _register_description(
        key="P028",
        name="PV3 Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P029": _register_description(
        key="P029",
        name="PV3 Current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P044": _register_description(
        key="P044",
        name="L1 Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P045": _register_description(
        key="P045",
        name="L1 Current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P053": _register_description(
        key="P053",
        name="Grid Frequency",
        device_class=SensorDeviceClass.FREQUENCY,
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P055": _register_description(
        key="P055",
        name="Active Power",
        enabled_default=False,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P056": _register_description(
        key="P056",
        name="Reactive Power",
        enabled_default=False,
        native_unit_of_measurement=UNIT_VAR,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P057": _register_description(
        key="P057",
        name="Power Factor",
        enabled_default=False,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P060": _register_description(
        key="P060",
        name="PV Total Power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P061": _register_description(
        key="P061",
        name="PV Energy Today",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    "P062": _register_description(
        key="P062",
        name="PV Energy Total",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    "P067": _register_description(
        key="P067",
        name="Battery Voltage",
        enabled_default=False,
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P068": _register_description(
        key="P068",
        name="Battery Current",
        enabled_default=False,
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P069": _register_description(
        key="P069",
        name="Battery Power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P070": _register_description(
        key="P070",
        name="Battery Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P071": _register_description(
        key="P071",
        name="Battery SoC",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P075": _register_description(
        key="P075",
        name="Battery Charge Today",
        enabled_default=False,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    "P076": _register_description(
        key="P076",
        name="Battery Discharge Today",
        enabled_default=False,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    "P079": _register_description(
        key="P079",
        name="EPS Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P080": _register_description(
        key="P080",
        name="EPS Current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P081": _register_description(
        key="P081",
        name="EPS Frequency",
        device_class=SensorDeviceClass.FREQUENCY,
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P082": _register_description(
        key="P082",
        name="EPS Active Power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P083": _register_description(
        key="P083",
        name="EPS Reactive Power",
        native_unit_of_measurement=UNIT_VAR,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P084": _register_description(
        key="P084",
        name="EPS Energy Today",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    "P085": _register_description(
        key="P085",
        name="EPS Energy Total",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    "P088": _register_description(
        key="P088",
        name="Battery Capacity",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P139": _register_description(
        key="P139",
        name="ARM Firmware Version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "P237": _register_description(
        key="P237",
        name="AC Coupled PV Power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "P644": _register_description(
        key="P644",
        name="Grid Power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "L020": _register_description(
        key="L020",
        name="Timezone",
        icon="mdi:map-clock",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "L023": _register_description(
        key="L023",
        name="Logger Firmware Version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "L096": _register_description(
        key="L096",
        name="RTC Daylight Saving Offset",
        icon="mdi:clock-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
}

# ---------------------------------------------------------------------------
# Battery register sensors
# ---------------------------------------------------------------------------

BATTERY_REGISTER_SENSORS: dict[str, SensorEntityDescription] = {
    "B002": _register_description(
        key="B002",
        name="Serial Number",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "B034": _register_description(
        key="B034",
        name="Battery SoC",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    ),
    "B035": _register_description(
        key="B035",
        name="Pack Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    ),
    "B038": _register_description(
        key="B038",
        name="Environmental Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    # Named "Battery Temperature" before 1.11.0; it's the lowest of the
    # B042 cell temperatures. Same unique_id, so history carries over.
    "B039": _register_description(
        key="B039",
        name="Min Cell Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    # The MOS (power switch) temperature, matching Hanchu Cloud's figure;
    # named "PCBA Temperature" before 1.11.0. Same unique_id.
    "B040": _register_description(
        key="B040",
        name="MOS Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    "B043": _register_description(
        key="B043",
        name="Battery Current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    ),
    "B145": _register_description(
        key="B145",
        name="Hardware Version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Read-only: the battery acknowledges BLE writes to B183 but doesn't
    # apply them (Oct 2026), and even Hanchu's app/cloud change it
    # unreliably, so it's exposed as a status sensor rather than a switch.
    "B183": _register_description(
        key="B183",
        name="Heating Control",
        entity_category=EntityCategory.DIAGNOSTIC,
        enabled_default=False,
    ),
    # Not the pack model (that's Battery Model, from B147). B146 reads "HC05"
    # on both heated and unheated 9.4K packs; its meaning isn't known yet.
    "B146": _register_description(
        key="B146",
        name="BMS Code",
        entity_category=EntityCategory.DIAGNOSTIC,
        enabled_default=False,
    ),
    # The BMS firmware; named "Firmware Version" before 1.11.0. The battery
    # logger runs separate firmware, shown as Logger Firmware Version (L023).
    "B148": _register_description(
        key="B148",
        name="BMS Firmware Version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "B147": _register_description(
        key="B147",
        name="Cell Configuration",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Lifetime counters. The BMS counts one cycle (B048) per 80% of design
    # capacity discharged: B031 / B048 = 0.8 x B029 on every pack tested.
    "B030": _register_description(
        key="B030",
        name="Lifetime Charge",
        icon="mdi:battery-arrow-up",
        native_unit_of_measurement=UNIT_AMP_HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    "B031": _register_description(
        key="B031",
        name="Lifetime Discharge",
        icon="mdi:battery-arrow-down",
        native_unit_of_measurement=UNIT_AMP_HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    "B033": _register_description(
        key="B033",
        name="Lifetime Energy Discharged",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
    ),
    "B045": _register_description(
        key="B045",
        name="Battery SOH",
        icon="mdi:battery-heart-variant",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "B046": _register_description(
        key="B046",
        name="Full Charge Capacity",
        icon="mdi:battery",
        native_unit_of_measurement=UNIT_AMP_HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
    ),
    "B047": _register_description(
        key="B047",
        name="Remaining Capacity",
        icon="mdi:battery-50",
        native_unit_of_measurement=UNIT_AMP_HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    "B048": _register_description(
        key="B048",
        name="Cycle Count",
        icon="mdi:battery-sync",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "B029": _register_description(
        key="B029",
        name="Design Capacity",
        icon="mdi:battery",
        native_unit_of_measurement=UNIT_AMP_HOURS,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=0,
    ),
    "B036": _register_description(
        key="B036",
        name="Cell Count",
        icon="mdi:numeric",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "B041": _register_description(
        key="B041",
        name="Temperature Sensor Count",
        icon="mdi:numeric",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Meaning unknown (reads 2 on every pack seen, including a three-pack
    # system), so off by default until it's identified. See issue #38.
    "B111": _register_description(
        key="B111",
        name="Unknown B111",
        icon="mdi:help-circle-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        enabled_default=False,
    ),
    # The battery's own logger (the Bluetooth/WiFi module the integration
    # talks to) runs separate firmware from the BMS (B148).
    "L023": _register_description(
        key="L023",
        name="Logger Firmware Version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "L024": _register_description(
        key="L024",
        name="Logger Uptime",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        enabled_default=False,
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hanchu sensors from a config entry."""
    coordinator: HanchuBleCoordinator | HanchuBatteryStation = hass.data[DOMAIN][
        entry.entry_id
    ]

    if isinstance(coordinator, HanchuBatteryStation):
        # Battery-only entry (third-party inverter): no inverter sensors.
        async_add_entities(_battery_entities(coordinator.battery_coordinators))
        return

    # Combine fast and slow poll keys, deduplicated, preserving order.
    all_register_keys: tuple[str, ...] = FAST_POLL_KEYS + tuple(
        k for k in SLOW_POLL_KEYS if k not in FAST_POLL_KEYS
    )

    # L094 gets its own dedicated timestamp sensor (see HanchuRtcTimestampSensor)
    # rather than going through the generic register sensor path, since it
    # needs conversion from raw epoch int to a proper datetime object.
    generic_register_keys = tuple(k for k in all_register_keys if k != "L094")

    entities: list[SensorEntity] = [
        *(HanchuDiagnosticSensor(coordinator, description) for description in SENSORS),
        *(HanchuBleDiagnosticSensor(coordinator, description) for description in DIAGNOSTIC_BLE_SENSORS),
        HanchuLoadPowerSensor(coordinator),
        HanchuRtcTimestampSensor(coordinator),
        *(
            HanchuRegisterSensor(
                coordinator,
                register_key,
                REGISTER_SENSORS.get(
                    register_key,
                    _register_description(
                        key=register_key,
                        name=register_key,
                        enabled_default=not register_key.startswith("P"),
                    ),
                ),
            )
            for register_key in generic_register_keys
        ),
    ]

    entities.extend(
        HanchuModelSensor(coordinator, key) for key in MODEL_SENSORS
    )

    entities.extend(_battery_entities(coordinator.battery_coordinators))

    async_add_entities(entities)


def _battery_entities(
    battery_coordinators: list[HanchuBatteryCoordinator],
) -> list[SensorEntity]:
    """One set of battery entities per configured battery coordinator."""
    entities: list[SensorEntity] = []
    for battery_coordinator in battery_coordinators:
        entities.extend(
            HanchuBatteryRegisterSensor(battery_coordinator, register_key, description)
            for register_key, description in BATTERY_REGISTER_SENSORS.items()
        )
        entities.extend(
            HanchuBatteryCellSensor(battery_coordinator, description)
            for description in BATTERY_CELL_SENSORS
        )
        entities.extend(
            HanchuBatteryDiagnosticSensor(battery_coordinator, description)
            for description in DIAGNOSTIC_BLE_SENSORS
        )
        entities.append(HanchuBatteryModelSensor(battery_coordinator))
    return entities


class HanchuDiagnosticSensor(HanchuCoordinatorEntity, SensorEntity):
    """Diagnostic BLE sensor."""

    entity_description: SensorEntityDescription

    def __init__(
        self,
        coordinator: HanchuBleCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{description.key}"

    @property
    def native_value(self):
        """Return the sensor's value."""
        if self.entity_description.key == "rssi":
            return self.coordinator.data.rssi
        return None


class HanchuRegisterSensor(HanchuCoordinatorEntity, SensorEntity):
    """Raw inverter register sensor."""

    _attr_entity_registry_enabled_default = True

    entity_description: SensorEntityDescription

    def __init__(
        self,
        coordinator: HanchuBleCoordinator,
        register_key: str,
        description: SensorEntityDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self._register_key = register_key
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{register_key.lower()}"
        self._attr_entity_registry_enabled_default = (
            register_key not in DISABLED_BY_DEFAULT_KEYS
            and not (
                register_key.startswith("P")
                and description.name == register_key
            )
        )

    @property
    def native_value(self):
        """Return the raw register value."""
        values = self.coordinator.data.values or {}
        value = values.get(self._register_key)
        if value is None:
            return None

        scale_factor = REGISTER_SCALE_FACTORS.get(self._register_key)
        if scale_factor is not None:
            if isinstance(value, (int, float)):
                return value * scale_factor
            if isinstance(value, str):
                try:
                    return float(value) * scale_factor
                except ValueError:
                    return value

        return value


class HanchuLoadPowerSensor(HanchuCoordinatorEntity, SensorEntity):
    """Derived house load power sensor — Grid + Total PV + Battery."""

    _attr_name = "Load Power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:home-lightning-bolt"

    def __init__(self, coordinator: HanchuBleCoordinator) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_load_power"

    @property
    def native_value(self) -> float | None:
        """Return house load = Grid Power + Total PV + Battery Power.

        Sign conventions:
        - P644 (Grid): positive = importing (adds to load), negative =
          exporting.
        - P060 (PV Total Power) and P237 (AC Coupled PV Power) are
          mutually exclusive depending on hardware configuration — only
          one is ever populated on a given system, the other reads 0.
          Summing both covers AC-coupled and non-AC-coupled/hybrid setups
          without needing to know which type is connected. abs() is used
          defensively since PV can only ever be a source, never a load,
          and sign convention has been observed to vary by
          hardware/firmware version.
        - P069 (Battery): the raw register value already uses the correct
          sign convention for this formula as-is — positive = discharging
          (adds to load), negative = charging (subtracts). Do NOT apply
          the REGISTER_SCALE_FACTORS["P069"] = -1.0 flip here; that flip
          exists only for the displayed "Battery Power" sensor's separate,
          inverted user-facing convention, and applying it here produces
          an incorrect (inflated) Load Power figure.
        """
        values = self.coordinator.data.values or {}
        try:
            grid = float(values.get("P644") or 0)
            pv = abs(float(values.get("P060") or 0)) + abs(float(values.get("P237") or 0))
            battery = float(values.get("P069") or 0)
            return round(grid + pv + battery, 1)
        except (ValueError, TypeError):
            return None


class HanchuRtcTimestampSensor(HanchuCoordinatorEntity, SensorEntity):
    """RTC Unix epoch register (L094) exposed as a proper HA timestamp.

    The raw register is a Unix epoch integer. The generic HanchuRegisterSensor
    has no concept of converting that to a datetime, so this key is handled by
    a dedicated sensor class instead of going through REGISTER_SENSORS.
    """

    _attr_name = "RTC Register L094"
    _attr_device_class = None
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:clock-outline"

    def __init__(self, coordinator: HanchuBleCoordinator) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_l094_rtc_timestamp"

    @property
    def native_value(self) -> datetime | None:
        """Return the RTC epoch value as a timezone-aware datetime."""
        values = self.coordinator.data.values or {}
        raw = values.get("L094")
        if raw is None:
            return None
        try:
            return datetime.fromtimestamp(int(raw), tz=timezone.utc)
        except (ValueError, TypeError, OSError):
            return None

# ---------------------------------------------------------------------------
# Diagnostic sensors — BLE polling health
# ---------------------------------------------------------------------------

DIAGNOSTIC_BLE_SENSORS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="last_successful_read",
        name="Last Successful BLE Read",
        icon="mdi:bluetooth-connect",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="consecutive_failures",
        name="Consecutive BLE Failures",
        icon="mdi:bluetooth-off",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="last_cycle_duration",
        name="Last BLE Cycle Duration",
        icon="mdi:timer-outline",
        native_unit_of_measurement="s",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


class HanchuBleDiagnosticSensor(HanchuCoordinatorEntity, SensorEntity):
    """BLE polling health diagnostic sensor."""

    entity_description: SensorEntityDescription

    def __init__(
        self,
        coordinator: HanchuBleCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{description.key}"

    @property
    def native_value(self):
        """Return the diagnostic value from coordinator data."""
        return getattr(self.coordinator.data, self.entity_description.key, None)


# ---------------------------------------------------------------------------
# Battery entities
# ---------------------------------------------------------------------------


class HanchuBatteryRegisterSensor(HanchuBatteryCoordinatorEntity, SensorEntity):
    """Raw battery register sensor — same pattern as HanchuRegisterSensor."""

    entity_description: SensorEntityDescription

    def __init__(
        self,
        coordinator: HanchuBatteryCoordinator,
        register_key: str,
        description: SensorEntityDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self._register_key = register_key
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{register_key.lower()}"

    @property
    def native_value(self):
        """Return the raw register value."""
        values = self.coordinator.data.values or {}
        return values.get(self._register_key)


class HanchuBatteryDiagnosticSensor(HanchuBatteryCoordinatorEntity, SensorEntity):
    """BLE polling health diagnostic sensor for a battery."""

    entity_description: SensorEntityDescription

    def __init__(
        self,
        coordinator: HanchuBatteryCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{description.key}"

    @property
    def native_value(self):
        """Return the diagnostic value from coordinator data."""
        return getattr(self.coordinator.data, self.entity_description.key, None)


MODEL_SENSORS: dict[str, dict] = {
    "inverter_model": {"name": "Inverter Model", "icon": "mdi:information-outline"},
    "rated_ac_power": {"name": "Rated AC Power", "icon": "mdi:flash", "attr": "ac_rating_w"},
    "battery_power_max": {
        "name": "Battery Power Maximum",
        "icon": "mdi:battery-arrow-up-outline",
        "attr": "battery_max_w",
    },
}


class HanchuModelSensor(HanchuCoordinatorEntity, SensorEntity):
    """Inverter model and ratings, resolved from P003 via models.py.

    Inverter Model shows P003 as reported, even if it isn't in the table.
    Rated AC Power is Predbat's inverter_limit and Battery Power Maximum is
    its battery_rate_max; they differ on single-phase 3.0K-6.0K units, whose
    battery stage is capped at 5000 W. Both read unknown for models not in
    the table (or with no documented battery maximum).
    """

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: HanchuBleCoordinator, sensor_key: str) -> None:
        super().__init__(coordinator)
        config = MODEL_SENSORS[sensor_key]
        self._attr_name = config["name"]
        self._attr_icon = config["icon"]
        self._value_attr = config.get("attr")
        self._attr_unique_id = f"{coordinator.address}_{sensor_key}"
        if self._value_attr:
            self._attr_device_class = SensorDeviceClass.POWER
            self._attr_native_unit_of_measurement = UnitOfPower.WATT

    @property
    def native_value(self):
        values = self.coordinator.data.values if self.coordinator.data else None
        if self._value_attr is None:
            raw = (values or {}).get(MODEL_KEY)
            return raw.strip() if isinstance(raw, str) and raw.strip() else None
        model = model_from_values(values)
        return getattr(model, self._value_attr) if model is not None else None


class HanchuBatteryModelSensor(HanchuBatteryCoordinatorEntity, SensorEntity):
    """Battery pack model, resolved from its cell configuration (B147).

    Shows the model name when the layout is known, or "Unknown (<layout>)"
    so new layouts can be reported and added. Can't distinguish heated from
    unheated packs; see models.py.
    """

    _attr_name = "Battery Model"
    _attr_icon = "mdi:information-outline"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: HanchuBatteryCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_battery_model"

    @property
    def native_value(self):
        values = self.coordinator.data.values if self.coordinator.data else None
        model = battery_model_from_values(values)
        if model is not None:
            return model
        layout = battery_layout(values)
        return f"Unknown ({layout})" if layout else None


# ---------------------------------------------------------------------------
# Per-cell battery sensors, derived from the B037 / B042 lists
# ---------------------------------------------------------------------------


def _cell_values(raw) -> list[float] | None:
    """Parse a per-cell register (a list of numeric strings) into floats.

    Returns None if the register hasn't been read or isn't a usable list,
    so a bad reply leaves the sensors unknown rather than raising.
    """
    if not isinstance(raw, (list, tuple)) or not raw:
        return None
    try:
        return [float(value) for value in raw]
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True, kw_only=True)
class HanchuCellSensorDescription(SensorEntityDescription):
    """A statistic over one battery's per-cell list register."""

    register: str
    statistic: str  # "min", "max" or "difference"
    scale: float = 1.0
    # Difference sensors carry the full list, and which cells are lowest and
    # highest, as attributes; the list is too long for 16 separate entities.
    list_attribute: str | None = None


BATTERY_CELL_SENSORS: tuple[HanchuCellSensorDescription, ...] = (
    HanchuCellSensorDescription(
        key="cell_voltage_min",
        name="Min Cell Voltage",
        register="B037",
        statistic="min",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
    ),
    HanchuCellSensorDescription(
        key="cell_voltage_max",
        name="Max Cell Voltage",
        register="B037",
        statistic="max",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
    ),
    HanchuCellSensorDescription(
        key="cell_voltage_difference",
        name="Cell Voltage Difference",
        register="B037",
        statistic="difference",
        scale=1000.0,  # V -> mV, the usual unit for cell imbalance
        icon="mdi:scale-unbalanced",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        list_attribute="cell_voltages",
    ),
    # The minimum cell temperature is B039 itself (Min Cell Temperature).
    HanchuCellSensorDescription(
        key="cell_temperature_max",
        name="Max Cell Temperature",
        register="B042",
        statistic="max",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    HanchuCellSensorDescription(
        key="cell_temperature_difference",
        name="Cell Temperature Difference",
        register="B042",
        statistic="difference",
        icon="mdi:thermometer-lines",
        device_class=SensorDeviceClass.TEMPERATURE_DELTA,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        list_attribute="cell_temperatures",
    ),
)


class HanchuBatteryCellSensor(HanchuBatteryCoordinatorEntity, SensorEntity):
    """Min, max or difference of a battery's per-cell readings."""

    entity_description: HanchuCellSensorDescription

    def __init__(
        self,
        coordinator: HanchuBatteryCoordinator,
        description: HanchuCellSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{description.key}"

    def _cells(self) -> list[float] | None:
        values = self.coordinator.data.values if self.coordinator.data else None
        return _cell_values((values or {}).get(self.entity_description.register))

    @property
    def native_value(self) -> float | None:
        cells = self._cells()
        if cells is None:
            return None
        statistic = self.entity_description.statistic
        if statistic == "min":
            value = min(cells)
        elif statistic == "max":
            value = max(cells)
        else:
            value = max(cells) - min(cells)
        # Round away float noise (3.332 - 3.331 = 0.00099999...).
        return round(value * self.entity_description.scale, 4)

    @property
    def extra_state_attributes(self) -> dict | None:
        attribute = self.entity_description.list_attribute
        cells = self._cells()
        if attribute is None or cells is None:
            return None
        return {
            attribute: cells,
            # 1-based, matching how cells are numbered on the pack.
            "lowest_cell": cells.index(min(cells)) + 1,
            "highest_cell": cells.index(max(cells)) + 1,
        }
