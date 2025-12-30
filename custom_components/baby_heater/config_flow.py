"""Config flow for Smart Baby Room Heater."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_AWAY_MODE,
    CONF_BEDTIME,
    CONF_CHEAP_RATE_END,
    CONF_CHEAP_RATE_PRICE,
    CONF_CHEAP_RATE_START,
    CONF_FORECAST_ATTRIBUTE,
    CONF_FORECAST_SENSOR,
    CONF_HEATER_POWER_KW,
    CONF_HEATER_SWITCH,
    CONF_MIN_TEMP,
    CONF_MOTION_SENSOR,
    CONF_NOTIFY_SERVICE,
    CONF_OVERHEAT_TEMP,
    CONF_PRE_WARM_TIME,
    CONF_STANDARD_RATE_PRICE,
    CONF_TARGET_TEMP,
    CONF_TEMPERATURE_SENSOR,
    CONF_WAKE_TIME,
    DEFAULT_CHEAP_RATE_PRICE,
    DEFAULT_HEATER_POWER_KW,
    DEFAULT_MIN_TEMP,
    DEFAULT_OVERHEAT_TEMP,
    DEFAULT_STANDARD_RATE_PRICE,
    DEFAULT_TARGET_TEMP,
    DOMAIN,
)


def _time_selector(default: str) -> selector.TimeSelector:
    return selector.TimeSelector(selector.TimeSelectorConfig(default=default))


class BabyHeaterConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Smart Baby Room Heater."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            data = _serialize_times(user_input)
            return self.async_create_entry(title="Smart Baby Room Heater", data=data)

        data_schema = vol.Schema(
            {
                vol.Required(CONF_HEATER_SWITCH): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="switch")
                ),
                vol.Required(CONF_TEMPERATURE_SENSOR): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor")
                ),
                vol.Required(CONF_MOTION_SENSOR): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="binary_sensor")
                ),
                vol.Required(CONF_AWAY_MODE): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="input_boolean")
                ),
                vol.Required(CONF_FORECAST_SENSOR): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor")
                ),
                vol.Required(CONF_FORECAST_ATTRIBUTE, default="tonight_low"): str,
                vol.Required(CONF_NOTIFY_SERVICE): selector.TextSelector(
                    selector.TextSelectorConfig(placeholder="notify.mobile_app_your_phone")
                ),
                vol.Required(CONF_CHEAP_RATE_START, default="00:30:00"): _time_selector(
                    "00:30:00"
                ),
                vol.Required(CONF_CHEAP_RATE_END, default="05:30:00"): _time_selector(
                    "05:30:00"
                ),
                vol.Required(CONF_BEDTIME, default="19:00:00"): _time_selector(
                    "19:00:00"
                ),
                vol.Required(CONF_PRE_WARM_TIME, default="18:30:00"): _time_selector(
                    "18:30:00"
                ),
                vol.Required(CONF_WAKE_TIME, default="06:00:00"): _time_selector(
                    "06:00:00"
                ),
                vol.Required(CONF_TARGET_TEMP, default=DEFAULT_TARGET_TEMP): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=10, max=25, step=0.5)
                ),
                vol.Required(CONF_MIN_TEMP, default=DEFAULT_MIN_TEMP): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=10, max=25, step=0.5)
                ),
                vol.Required(CONF_OVERHEAT_TEMP, default=DEFAULT_OVERHEAT_TEMP): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=10, max=30, step=0.5)
                ),
                vol.Required(CONF_CHEAP_RATE_PRICE, default=DEFAULT_CHEAP_RATE_PRICE): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=1, step=0.001)
                ),
                vol.Required(CONF_STANDARD_RATE_PRICE, default=DEFAULT_STANDARD_RATE_PRICE): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=1, step=0.001)
                ),
                vol.Optional(CONF_HEATER_POWER_KW, default=DEFAULT_HEATER_POWER_KW): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0.5, max=3, step=0.1)
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=data_schema, errors=errors)

    async def async_get_options_flow(self, config_entry):
        return BabyHeaterOptionsFlow(config_entry)


class BabyHeaterOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            data = _serialize_times(user_input)
            return self.async_create_entry(title="", data=data)

        data = {**self.config_entry.data, **self.config_entry.options}
        data_schema = vol.Schema(
            {
                vol.Required(
                    CONF_CHEAP_RATE_START, default=data[CONF_CHEAP_RATE_START]
                ): _time_selector(data[CONF_CHEAP_RATE_START]),
                vol.Required(
                    CONF_CHEAP_RATE_END, default=data[CONF_CHEAP_RATE_END]
                ): _time_selector(data[CONF_CHEAP_RATE_END]),
                vol.Required(CONF_BEDTIME, default=data[CONF_BEDTIME]): _time_selector(
                    data[CONF_BEDTIME]
                ),
                vol.Required(
                    CONF_PRE_WARM_TIME, default=data[CONF_PRE_WARM_TIME]
                ): _time_selector(data[CONF_PRE_WARM_TIME]),
                vol.Required(CONF_WAKE_TIME, default=data[CONF_WAKE_TIME]): _time_selector(
                    data[CONF_WAKE_TIME]
                ),
                vol.Required(
                    CONF_TARGET_TEMP, default=data.get(CONF_TARGET_TEMP, DEFAULT_TARGET_TEMP)
                ): selector.NumberSelector(selector.NumberSelectorConfig(min=10, max=25, step=0.5)),
                vol.Required(
                    CONF_MIN_TEMP, default=data.get(CONF_MIN_TEMP, DEFAULT_MIN_TEMP)
                ): selector.NumberSelector(selector.NumberSelectorConfig(min=10, max=25, step=0.5)),
                vol.Required(
                    CONF_OVERHEAT_TEMP,
                    default=data.get(CONF_OVERHEAT_TEMP, DEFAULT_OVERHEAT_TEMP),
                ): selector.NumberSelector(selector.NumberSelectorConfig(min=10, max=30, step=0.5)),
                vol.Required(
                    CONF_CHEAP_RATE_PRICE,
                    default=data.get(CONF_CHEAP_RATE_PRICE, DEFAULT_CHEAP_RATE_PRICE),
                ): selector.NumberSelector(selector.NumberSelectorConfig(min=0, max=1, step=0.001)),
                vol.Required(
                    CONF_STANDARD_RATE_PRICE,
                    default=data.get(CONF_STANDARD_RATE_PRICE, DEFAULT_STANDARD_RATE_PRICE),
                ): selector.NumberSelector(selector.NumberSelectorConfig(min=0, max=1, step=0.001)),
                vol.Required(
                    CONF_NOTIFY_SERVICE,
                    default=data.get(CONF_NOTIFY_SERVICE),
                ): selector.TextSelector(
                    selector.TextSelectorConfig(placeholder="notify.mobile_app_your_phone")
                ),
                vol.Optional(
                    CONF_HEATER_POWER_KW,
                    default=data.get(CONF_HEATER_POWER_KW, DEFAULT_HEATER_POWER_KW),
                ): selector.NumberSelector(selector.NumberSelectorConfig(min=0.5, max=3, step=0.1)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=data_schema)


def _serialize_times(data: dict) -> dict:
    serialized = dict(data)
    for key in (CONF_CHEAP_RATE_START, CONF_CHEAP_RATE_END, CONF_PRE_WARM_TIME, CONF_BEDTIME, CONF_WAKE_TIME):
        if key in serialized:
            value = serialized[key]
            if hasattr(value, "isoformat"):
                serialized[key] = value.isoformat()
    return serialized
