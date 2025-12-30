"""Binary sensors for Smart Baby Room Heater."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BabyHeaterCoordinator


class BabyHeaterActiveBinarySensor(CoordinatorEntity, BinarySensorEntity):
    _attr_name = "Baby Heater Active"

    def __init__(self, coordinator: BabyHeaterCoordinator, unique_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = unique_id

    @property
    def is_on(self) -> bool:
        return self.coordinator.heater_active

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.entry.entry_id)},
            name="Smart Baby Room Heater",
        )


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        [BabyHeaterActiveBinarySensor(coordinator, f"{entry.entry_id}_active")]
    )
