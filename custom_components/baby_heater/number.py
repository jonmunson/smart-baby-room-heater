"""Number entities for Smart Baby Room Heater."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEFAULT_FORECAST_THRESHOLD, DOMAIN
from .coordinator import BabyHeaterCoordinator


class ForecastThresholdNumber(CoordinatorEntity, NumberEntity, RestoreEntity):
    """Number entity for forecast threshold."""

    _attr_name = "Forecast Temperature Threshold"
    _attr_native_min_value = 5.0
    _attr_native_max_value = 20.0
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = "°C"

    def __init__(self, coordinator: BabyHeaterCoordinator, unique_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = unique_id
        self._attr_native_value = DEFAULT_FORECAST_THRESHOLD

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.entry.entry_id)},
            name="Smart Baby Room Heater",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state not in ("unknown", "unavailable"):
            try:
                self._attr_native_value = float(last_state.state)
            except ValueError:
                self._attr_native_value = DEFAULT_FORECAST_THRESHOLD
        self.coordinator.set_control("forecast_threshold", self._attr_native_value)

    async def async_set_native_value(self, value: float) -> None:
        self._attr_native_value = value
        self.coordinator.set_control("forecast_threshold", value)
        self.async_write_ha_state()


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities([ForecastThresholdNumber(coordinator, f"{entry.entry_id}_forecast")])
