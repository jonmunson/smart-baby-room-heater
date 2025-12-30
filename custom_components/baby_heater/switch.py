"""Switch entities for Smart Baby Room Heater."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BabyHeaterCoordinator


class BabyHeaterControlSwitch(CoordinatorEntity, SwitchEntity, RestoreEntity):
    """Base switch for internal control toggles."""

    def __init__(
        self,
        coordinator: BabyHeaterCoordinator,
        name: str,
        unique_id: str,
        control_name: str,
        default_state: bool,
    ) -> None:
        super().__init__(coordinator)
        self._attr_name = name
        self._attr_unique_id = unique_id
        self._attr_is_on = default_state
        self._control_name = control_name

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.entry.entry_id)},
            name="Smart Baby Room Heater",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None:
            self._attr_is_on = last_state.state == "on"
        self.coordinator.set_control(self._control_name, self._attr_is_on)

    async def async_turn_on(self, **kwargs) -> None:
        self._attr_is_on = True
        self.coordinator.set_control(self._control_name, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        self._attr_is_on = False
        self.coordinator.set_control(self._control_name, False)
        self.async_write_ha_state()


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        [
            BabyHeaterControlSwitch(
                coordinator,
                "Baby Heater System",
                f"{entry.entry_id}_master",
                "master_enabled",
                True,
            ),
            BabyHeaterControlSwitch(
                coordinator,
                "Cheap Rate Only Mode",
                f"{entry.entry_id}_cheap_only",
                "cheap_rate_only",
                False,
            ),
            BabyHeaterControlSwitch(
                coordinator,
                "Smart Mode",
                f"{entry.entry_id}_smart_mode",
                "smart_mode",
                False,
            ),
        ]
    )
