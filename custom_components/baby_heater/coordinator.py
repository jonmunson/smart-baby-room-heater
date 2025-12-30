"""Coordinator for Smart Baby Room Heater."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import Any, Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers.event import async_track_state_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_COST_TONIGHT,
    ATTR_DECISION_REASON,
    ATTR_MODE,
    ATTR_RUNTIME_MINUTES,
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
    DEFAULT_FORECAST_THRESHOLD,
    DEFAULT_HEATER_POWER_KW,
    DEFAULT_MIN_TEMP,
    DEFAULT_OVERHEAT_TEMP,
    DEFAULT_TARGET_TEMP,
    DOMAIN,
    MODE_AWAY,
    MODE_CHEAP,
    MODE_FULL,
    MODE_OFF,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class HeaterDecision:
    mode: str
    reason: str
    decided_by_smart: bool


class BabyHeaterCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator handling Smart Baby Room Heater logic."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="Smart Baby Room Heater",
            update_interval=UPDATE_INTERVAL,
        )
        self.entry = entry
        self._unsub_listeners: list[Callable[[], None]] = []
        self._unsub_entry_update: Callable[[], None] | None = None
        self._services_registered = False

        self._mode_for_tonight: HeaterDecision | None = None
        self._mode_date: datetime.date | None = None
        self._manual_off = False
        self._overheat_block = False

        self._runtime_seconds = 0.0
        self._runtime_seconds_cheap = 0.0
        self._runtime_seconds_standard = 0.0
        self._last_on_time: datetime | None = None
        self._last_update: datetime | None = None

        self._last_pre_warm_notice: datetime.date | None = None
        self._last_bedtime_check: datetime.date | None = None
        self._last_cold_alert: datetime.date | None = None
        self._last_overheat_alert: datetime.date | None = None
        self._last_summary_date: datetime.date | None = None
        self._last_reset_date: datetime.date | None = None

        self._master_enabled = True
        self._cheap_rate_only = False
        self._smart_mode = False
        self._forecast_threshold = DEFAULT_FORECAST_THRESHOLD

        self._load_config()

    async def async_initialize(self) -> None:
        """Initialize coordinator data."""
        self.data = {}

    async def async_start(self) -> None:
        """Start listeners and periodic updates."""
        self._setup_listeners()
        if self._unsub_entry_update is None:
            self._unsub_entry_update = self.entry.add_update_listener(
                self._handle_entry_update
            )
        await self.async_config_entry_first_refresh()

    async def async_stop(self) -> None:
        """Stop listeners."""
        for unsub in self._unsub_listeners:
            unsub()
        self._unsub_listeners = []
        if self._unsub_entry_update is not None:
            self._unsub_entry_update()
            self._unsub_entry_update = None

    def _handle_entry_update(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Handle updated config entry."""
        self.entry = entry
        self._load_config()
        self.async_request_refresh()

    def _load_config(self) -> None:
        data = {**self.entry.data, **self.entry.options}
        self._heater_switch = data[CONF_HEATER_SWITCH]
        self._temperature_sensor = data[CONF_TEMPERATURE_SENSOR]
        self._motion_sensor = data[CONF_MOTION_SENSOR]
        self._away_mode = data[CONF_AWAY_MODE]
        self._forecast_sensor = data[CONF_FORECAST_SENSOR]
        self._forecast_attribute = data[CONF_FORECAST_ATTRIBUTE]
        self._notify_service = data.get(CONF_NOTIFY_SERVICE)

        self._cheap_rate_start = _parse_time(data[CONF_CHEAP_RATE_START])
        self._cheap_rate_end = _parse_time(data[CONF_CHEAP_RATE_END])
        self._cheap_rate_price = float(data.get(CONF_CHEAP_RATE_PRICE, 0))
        self._standard_rate_price = float(data.get(CONF_STANDARD_RATE_PRICE, 0))

        self._pre_warm_time = _parse_time(data[CONF_PRE_WARM_TIME])
        self._bedtime = _parse_time(data[CONF_BEDTIME])
        self._wake_time = _parse_time(data[CONF_WAKE_TIME])

        self._target_temp = float(data.get(CONF_TARGET_TEMP, DEFAULT_TARGET_TEMP))
        self._min_temp = float(data.get(CONF_MIN_TEMP, DEFAULT_MIN_TEMP))
        self._overheat_temp = float(data.get(CONF_OVERHEAT_TEMP, DEFAULT_OVERHEAT_TEMP))

        self._heater_power_kw = float(
            data.get(CONF_HEATER_POWER_KW, DEFAULT_HEATER_POWER_KW)
        )

    def _setup_listeners(self) -> None:
        entity_ids = [
            self._heater_switch,
            self._temperature_sensor,
            self._motion_sensor,
            self._away_mode,
            self._forecast_sensor,
        ]
        self._unsub_listeners.append(
            async_track_state_change(
                self.hass, entity_ids, self._handle_state_change
            )
        )

    def _handle_state_change(
        self, entity_id: str, old_state: State | None, new_state: State | None
    ) -> None:
        if entity_id == self._heater_switch:
            self._handle_heater_state_change(old_state, new_state)
        self.async_request_refresh()

    def _handle_heater_state_change(
        self, old_state: State | None, new_state: State | None
    ) -> None:
        if new_state is None:
            return
        now = dt_util.now()
        if new_state.state == "on":
            if self._last_on_time is None:
                self._last_on_time = now
                self._last_update = now
            self._manual_off = False
            return

        if new_state.state == "off":
            if self._last_on_time is not None and self._last_update is not None:
                self._add_runtime_delta(now - self._last_update, now)
            self._last_on_time = None
            self._last_update = now

            if old_state is not None and old_state.state == "on":
                if not self._expecting_off(now):
                    self._manual_off = True

    def _expecting_off(self, now: datetime) -> bool:
        if not self._master_enabled:
            return True
        if self._get_away_state() == "on":
            return True
        if self._overheat_block:
            return True
        if not self._is_night_window(now):
            return True
        if self._mode_for_tonight is None:
            return True
        if self._mode_for_tonight.mode == MODE_CHEAP and not _time_in_range(
            self._cheap_rate_start, self._cheap_rate_end, now.time()
        ):
            return True
        return False

    def register_services(self) -> None:
        if self._services_registered:
            return
        self.hass.services.async_register(DOMAIN, "force_on", self._service_force_on)
        self.hass.services.async_register(DOMAIN, "force_off", self._service_force_off)
        self.hass.services.async_register(
            DOMAIN, "reset_tonight", self._service_reset_tonight
        )
        self._services_registered = True

    def unregister_services(self) -> None:
        if not self._services_registered:
            return
        self.hass.services.async_remove(DOMAIN, "force_on")
        self.hass.services.async_remove(DOMAIN, "force_off")
        self.hass.services.async_remove(DOMAIN, "reset_tonight")
        self._services_registered = False

    async def _service_force_on(self, call: Any) -> None:
        self._manual_off = False
        await self._set_heater(True)

    async def _service_force_off(self, call: Any) -> None:
        self._manual_off = True
        await self._set_heater(False)

    async def _service_reset_tonight(self, call: Any) -> None:
        self._reset_night(dt_util.now())
        await self.async_request_refresh()

    def set_control(self, name: str, value: Any) -> None:
        if name == "master_enabled":
            self._master_enabled = bool(value)
        elif name == "cheap_rate_only":
            self._cheap_rate_only = bool(value)
        elif name == "smart_mode":
            self._smart_mode = bool(value)
        elif name == "forecast_threshold":
            self._forecast_threshold = float(value)
        self.async_request_refresh()

    @property
    def current_mode(self) -> str:
        if not self._master_enabled:
            return MODE_OFF
        if self._get_away_state() == "on":
            return MODE_AWAY
        if self._mode_for_tonight is None:
            return MODE_OFF
        if self._manual_off:
            return f"{self._mode_for_tonight.mode}_manual_off"
        return self._mode_for_tonight.mode

    @property
    def runtime_minutes(self) -> float:
        runtime_seconds = self._runtime_seconds
        if self._last_on_time is not None and self._last_update is not None:
            runtime_seconds += (dt_util.now() - self._last_update).total_seconds()
        return round(runtime_seconds / 60.0, 1)

    @property
    def estimated_cost(self) -> float:
        runtime_seconds_cheap = self._runtime_seconds_cheap
        runtime_seconds_standard = self._runtime_seconds_standard
        if self._last_on_time is not None and self._last_update is not None:
            if _time_in_range(
                self._cheap_rate_start, self._cheap_rate_end, dt_util.now().time()
            ):
                runtime_seconds_cheap += (
                    dt_util.now() - self._last_update
                ).total_seconds()
            else:
                runtime_seconds_standard += (
                    dt_util.now() - self._last_update
                ).total_seconds()
        cheap_cost = (
            runtime_seconds_cheap / 3600.0
        ) * self._heater_power_kw * self._cheap_rate_price
        standard_cost = (
            runtime_seconds_standard / 3600.0
        ) * self._heater_power_kw * self._standard_rate_price
        return round(cheap_cost + standard_cost, 4)

    @property
    def heater_active(self) -> bool:
        state = self.hass.states.get(self._heater_switch)
        return state is not None and state.state == "on"

    @property
    def decision_reason(self) -> str:
        if self._mode_for_tonight is None:
            return ""
        return self._mode_for_tonight.reason

    async def _async_update_data(self) -> dict[str, Any]:
        now = dt_util.now()
        self._update_runtime(now)

        if self._should_reset_night(now):
            self._reset_night(now)

        if self._master_enabled and self._get_away_state() != "on":
            await self._ensure_mode_for_tonight(now)
            await self._handle_bedtime(now)

        await self._apply_control_logic(now)

        self.data = {
            ATTR_MODE: self.current_mode,
            ATTR_DECISION_REASON: self.decision_reason,
            ATTR_RUNTIME_MINUTES: self.runtime_minutes,
            ATTR_COST_TONIGHT: self.estimated_cost,
        }
        return self.data

    def _update_runtime(self, now: datetime) -> None:
        if self._last_update is None:
            self._last_update = now
            return
        if self._last_on_time is None:
            self._last_update = now
            return
        delta = (now - self._last_update).total_seconds()
        if delta <= 0:
            self._last_update = now
            return
        if _time_in_range(self._cheap_rate_start, self._cheap_rate_end, now.time()):
            self._runtime_seconds_cheap += delta
        else:
            self._runtime_seconds_standard += delta
        self._runtime_seconds += delta
        self._last_update = now

    async def _apply_control_logic(self, now: datetime) -> None:
        if not self._master_enabled:
            await self._set_heater(False)
            return

        if self._get_away_state() == "on":
            await self._set_heater(False)
            return

        if not self._is_night_window(now):
            await self._set_heater(False)
            return

        if self._mode_for_tonight is None:
            await self._set_heater(False)
            return

        temp = self._get_temperature()
        if temp is None:
            await self._set_heater(False)
            return

        if temp >= self._overheat_temp:
            self._overheat_block = True
            await self._set_heater(False)
            await self._maybe_notify_overheat(now, temp)
            return

        if temp < self._target_temp:
            self._overheat_block = False

        if self._manual_off:
            await self._set_heater(False)
            return

        if self._mode_for_tonight.mode == MODE_FULL:
            await self._set_heater(temp < self._target_temp)
            return

        if self._mode_for_tonight.mode == MODE_CHEAP:
            if _time_in_range(self._cheap_rate_start, self._cheap_rate_end, now.time()):
                await self._set_heater(temp < self._min_temp)
            else:
                await self._set_heater(False)
                await self._maybe_notify_cold(now, temp)
            return

    async def _set_heater(self, turn_on: bool) -> None:
        state = self.hass.states.get(self._heater_switch)
        if state is None:
            return
        if turn_on and state.state != "on":
            await self.hass.services.async_call(
                "switch",
                "turn_on",
                {"entity_id": self._heater_switch},
                blocking=True,
            )
        if not turn_on and state.state != "off":
            await self.hass.services.async_call(
                "switch",
                "turn_off",
                {"entity_id": self._heater_switch},
                blocking=True,
            )

    async def _ensure_mode_for_tonight(self, now: datetime) -> None:
        night_date = _night_date(now, self._wake_time)
        if self._mode_date == night_date:
            return
        if not self._is_night_window(now):
            return
        decision = self._decide_mode(now)
        self._mode_for_tonight = decision
        self._mode_date = night_date
        self._manual_off = False
        self._overheat_block = False
        await self._maybe_notify_pre_warm(now, decision)

    def _decide_mode(self, now: datetime) -> HeaterDecision:
        if self._smart_mode:
            forecast = self._get_forecast_low()
            if forecast is None:
                return HeaterDecision(
                    MODE_CHEAP,
                    "Smart mode enabled but forecast missing; using cheap rate only.",
                    True,
                )
            if forecast < self._forecast_threshold:
                return HeaterDecision(
                    MODE_FULL,
                    f"Forecast low {forecast:.1f}°C below {self._forecast_threshold:.1f}°C.",
                    True,
                )
            return HeaterDecision(
                MODE_CHEAP,
                f"Forecast low {forecast:.1f}°C at or above {self._forecast_threshold:.1f}°C.",
                True,
            )

        if self._cheap_rate_only:
            return HeaterDecision(
                MODE_CHEAP, "Cheap rate only mode enabled.", False
            )
        return HeaterDecision(MODE_FULL, "Full heating mode enabled.", False)

    def _should_reset_night(self, now: datetime) -> bool:
        return now.time() >= self._wake_time and self._last_reset_date != now.date()

    def _reset_night(self, now: datetime) -> None:
        self._mode_for_tonight = None
        self._mode_date = None
        self._manual_off = False
        self._overheat_block = False
        self._runtime_seconds = 0.0
        self._runtime_seconds_cheap = 0.0
        self._runtime_seconds_standard = 0.0
        self._last_on_time = None
        self._last_update = now
        self._last_pre_warm_notice = None
        self._last_bedtime_check = None
        self._last_cold_alert = None
        self._last_overheat_alert = None
        self._last_summary_date = None
        self._last_reset_date = now.date()

        self.hass.async_create_task(self._set_heater(False))
        self.hass.async_create_task(self._send_summary(now))

    def _is_night_window(self, now: datetime) -> bool:
        return _time_in_range(self._pre_warm_time, self._wake_time, now.time())

    def _get_temperature(self) -> float | None:
        state = self.hass.states.get(self._temperature_sensor)
        return _get_float_state(state)

    def _get_forecast_low(self) -> float | None:
        state = self.hass.states.get(self._forecast_sensor)
        if state is None:
            return None
        value = state.attributes.get(self._forecast_attribute)
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _get_away_state(self) -> str:
        state = self.hass.states.get(self._away_mode)
        return state.state if state is not None else "off"

    def _get_motion_state(self) -> State | None:
        return self.hass.states.get(self._motion_sensor)

    async def _maybe_notify_pre_warm(self, now: datetime, decision: HeaterDecision) -> None:
        if self._last_pre_warm_notice == now.date():
            return
        if self._notify_service is None:
            return
        message = f"Tonight: {decision.mode} heating. {decision.reason}"
        await self._send_notification("Heater Mode Decision", message)
        self._last_pre_warm_notice = now.date()

    async def _handle_bedtime(self, now: datetime) -> None:
        if not _time_in_range(self._bedtime, self._wake_time, now.time()):
            return
        night_date = _night_date(now, self._wake_time)
        if self._last_bedtime_check == night_date:
            return
        self._last_bedtime_check = night_date
        if not self._notify_service:
            return
        motion_state = self._get_motion_state()
        if motion_state is not None and motion_state.state == "off":
            if motion_state.last_changed is not None:
                last_motion = dt_util.as_local(motion_state.last_changed)
                if now - last_motion >= timedelta(minutes=30):
                    await self._send_notification(
                        "Bedtime Motion Check",
                        "No motion detected in the last 30 minutes. Confirm baby is settled.",
                    )
        if self._mode_for_tonight is not None and self._mode_for_tonight.mode == MODE_CHEAP:
            await self._send_notification(
                "Cheap Rate Mode",
                "Cheap rate only active tonight. Use GCH for pre-warm if needed.",
            )

    async def _maybe_notify_cold(self, now: datetime, temp: float) -> None:
        if self._last_cold_alert == now.date():
            return
        if not self._notify_service:
            return
        if temp >= self._min_temp:
            return
        if not self._is_night_window(now):
            return
        if self._mode_for_tonight is None or self._mode_for_tonight.mode != MODE_CHEAP:
            return
        message = (
            f"Temperature {temp:.1f}°C is below minimum {self._min_temp:.1f}°C "
            "outside cheap rate window. Heater will stay off until cheap rate."
        )
        await self._send_notification("Cold Alert", message)
        self._last_cold_alert = now.date()

    async def _maybe_notify_overheat(self, now: datetime, temp: float) -> None:
        if self._last_overheat_alert == now.date():
            return
        if not self._notify_service:
            return
        message = (
            f"Temperature reached {temp:.1f}°C (overheat limit "
            f"{self._overheat_temp:.1f}°C). Heater switched off."
        )
        await self._send_notification("Overheat Protection", message)
        self._last_overheat_alert = now.date()

    async def _send_summary(self, now: datetime) -> None:
        if self._last_summary_date == now.date():
            return
        if not self._notify_service:
            return
        summary = (
            f"Runtime: {self.runtime_minutes:.1f} min. "
            f"Estimated cost: {self.estimated_cost:.2f}. "
            f"Mode: {self.current_mode}."
        )
        await self._send_notification("Night Summary", summary)
        self._last_summary_date = now.date()

    async def _send_notification(self, title: str, message: str) -> None:
        if not self._notify_service:
            return
        domain, service = _split_notify_service(self._notify_service)
        await self.hass.services.async_call(
            domain,
            service,
            {"title": title, "message": message},
            blocking=False,
        )

    def _add_runtime_delta(self, delta: timedelta, now: datetime) -> None:
        seconds = delta.total_seconds()
        if seconds <= 0:
            return
        self._runtime_seconds += seconds
        if _time_in_range(self._cheap_rate_start, self._cheap_rate_end, now.time()):
            self._runtime_seconds_cheap += seconds
        else:
            self._runtime_seconds_standard += seconds


def _split_notify_service(service: str) -> tuple[str, str]:
    if "." in service:
        domain, name = service.split(".", 1)
        return domain, name
    return "notify", service


def _parse_time(value: Any) -> datetime.time:
    if isinstance(value, datetime):
        return value.time()
    if hasattr(value, "hour") and hasattr(value, "minute"):
        return value
    if isinstance(value, str):
        parsed = dt_util.parse_time(value)
        if parsed is not None:
            return parsed
    raise ValueError(f"Invalid time value: {value}")


def _time_in_range(start: datetime.time, end: datetime.time, now: datetime.time) -> bool:
    if start <= end:
        return start <= now < end
    return now >= start or now < end


def _night_date(now: datetime, wake_time: datetime.time) -> datetime.date:
    if now.time() < wake_time:
        return (now - timedelta(days=1)).date()
    return now.date()


def _get_float_state(state: State | None) -> float | None:
    if state is None:
        return None
    try:
        return float(state.state)
    except (ValueError, TypeError):
        return None
