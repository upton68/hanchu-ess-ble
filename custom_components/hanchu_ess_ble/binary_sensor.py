"""Binary sensor entities for the Hanchu ESS BLE integration.

Currently just the two battery FET flags (B107 / B108). Their mapping is
probable rather than confirmed: both read 1 on every pack seen, matching
Hanchu Cloud's stateFetCharging / stateFetDischarging, but neither has yet
been seen to change (they would be expected to drop only on a BMS
protection event). Hence "(probable)" in the names. See issue #38.
"""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HanchuBatteryCoordinator
from .entity import HanchuBatteryCoordinatorEntity

BATTERY_BINARY_SENSORS: tuple[BinarySensorEntityDescription, ...] = (
    BinarySensorEntityDescription(
        key="B107",
        name="Charge FET (probable)",
        icon="mdi:battery-arrow-up",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    BinarySensorEntityDescription(
        key="B108",
        name="Discharge FET (probable)",
        icon="mdi:battery-arrow-down",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hanchu battery binary sensors from a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    # Inverter entries and battery-only stations both expose their
    # batteries' coordinators the same way.
    battery_coordinators: list[HanchuBatteryCoordinator] = getattr(
        coordinator, "battery_coordinators", []
    )

    async_add_entities(
        HanchuBatteryBinarySensor(battery_coordinator, description)
        for battery_coordinator in battery_coordinators
        for description in BATTERY_BINARY_SENSORS
    )


class HanchuBatteryBinarySensor(HanchuBatteryCoordinatorEntity, BinarySensorEntity):
    """A battery flag register: 1 = on, 0 = off."""

    entity_description: BinarySensorEntityDescription

    def __init__(
        self,
        coordinator: HanchuBatteryCoordinator,
        description: BinarySensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{description.key.lower()}"

    @property
    def is_on(self) -> bool | None:
        values = self.coordinator.data.values if self.coordinator.data else None
        raw = (values or {}).get(self.entity_description.key)
        if raw is None:
            return None
        try:
            return int(float(raw)) == 1
        except (TypeError, ValueError):
            return None
