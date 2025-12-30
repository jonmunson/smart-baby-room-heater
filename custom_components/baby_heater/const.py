"""Constants for Smart Baby Room Heater."""
from __future__ import annotations

from datetime import timedelta

DOMAIN = "baby_heater"
PLATFORMS = ["switch", "number", "sensor", "binary_sensor"]

CONF_HEATER_SWITCH = "heater_switch"
CONF_TEMPERATURE_SENSOR = "temperature_sensor"
CONF_MOTION_SENSOR = "motion_sensor"
CONF_AWAY_MODE = "away_mode"
CONF_FORECAST_SENSOR = "forecast_sensor"
CONF_FORECAST_ATTRIBUTE = "forecast_attribute"

CONF_CHEAP_RATE_START = "cheap_rate_start"
CONF_CHEAP_RATE_END = "cheap_rate_end"
CONF_CHEAP_RATE_PRICE = "cheap_rate_price"
CONF_STANDARD_RATE_PRICE = "standard_rate_price"

CONF_PRE_WARM_TIME = "pre_warm_time"
CONF_BEDTIME = "bedtime"
CONF_WAKE_TIME = "wake_time"

CONF_TARGET_TEMP = "target_temperature"
CONF_MIN_TEMP = "minimum_temperature"
CONF_OVERHEAT_TEMP = "overheat_temperature"

CONF_NOTIFY_SERVICE = "notify_service"
CONF_HEATER_POWER_KW = "heater_power_kw"

DEFAULT_TARGET_TEMP = 17.0
DEFAULT_MIN_TEMP = 16.5
DEFAULT_OVERHEAT_TEMP = 18.0
DEFAULT_FORECAST_THRESHOLD = 12.0
DEFAULT_HEATER_POWER_KW = 1.0

DEFAULT_CHEAP_RATE_PRICE = 0.085
DEFAULT_STANDARD_RATE_PRICE = 0.2822

UPDATE_INTERVAL = timedelta(minutes=1)

MODE_FULL = "full"
MODE_CHEAP = "cheap"
MODE_OFF = "off"
MODE_AWAY = "away"

ATTR_MODE = "mode"
ATTR_DECISION_REASON = "decision_reason"
ATTR_RUNTIME_MINUTES = "runtime_minutes"
ATTR_COST_TONIGHT = "estimated_cost_tonight"
