"""Sensors for Smart Baby Room Heater."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BabyHeaterCoordinator


class BabyHeaterModeSensor(CoordinatorEntity, SensorEntity):
    _attr_name = "Baby Heater Mode"

    def __init__(self, coordinator: BabyHeaterCoordinator, unique_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = unique_id

    @property
    def native_value(self) -> str:
        return self.coordinator.current_mode

    @property
    def extra_state_attributes(self) -> dict:
        return {
            "decision_reason": self.coordinator.decision_reason,
        }

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.entry.entry_id)},
            name="Smart Baby Room Heater",
        )


class BabyHeaterRuntimeSensor(CoordinatorEntity, SensorEntity):
    _attr_name = "Baby Heater Runtime Tonight"
    _attr_native_unit_of_measurement = "min"

    def __init__(self, coordinator: BabyHeaterCoordinator, unique_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = unique_id

    @property
    def native_value(self) -> float:
        return self.coordinator.runtime_minutes

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.entry.entry_id)},
            name="Smart Baby Room Heater",
        )


class BabyHeaterCostSensor(CoordinatorEntity, SensorEntity):
    _attr_name = "Baby Heater Estimated Cost Tonight"

    def __init__(self, coordinator: BabyHeaterCoordinator, unique_id: str, currency: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = unique_id
        self._attr_native_unit_of_measurement = currency

    @property
    def native_value(self) -> float:
        return self.coordinator.estimated_cost

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.entry.entry_id)},
            name="Smart Baby Room Heater",
        )


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    currency = hass.config.currency or "GBP"
    async_add_entities(
        [
            BabyHeaterModeSensor(coordinator, f"{entry.entry_id}_mode"),
            BabyHeaterRuntimeSensor(coordinator, f"{entry.entry_id}_runtime"),
            BabyHeaterCostSensor(coordinator, f"{entry.entry_id}_cost", currency),
        ]
    )
