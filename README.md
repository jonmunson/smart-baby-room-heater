# Smart Baby Room Heater

Home Assistant custom integration that manages a baby room heater based on Octopus Go cheap-rate windows, room temperature, weather forecasts, and user preferences.

## Features
- UI configuration via config flow
- Master system switch, cheap-rate-only mode, and smart mode toggles
- Forecast threshold number entity for smart mode
- Mode, runtime, cost, and active sensors
- Notifications for decisions, motion checks, temperature alerts, and morning summary
- Services for manual overrides (`baby_heater.force_on`, `baby_heater.force_off`, `baby_heater.reset_tonight`)

## Installation (HACS)
1. Add this repository as a **custom repository** in HACS (Integration type).
2. Install **Smart Baby Room Heater**.
3. Restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration**.

## Configuration
All configuration is done in the UI. You will be asked for:
- Entities: heater switch, temperature sensor, motion sensor, away mode toggle, forecast sensor + attribute
- Schedule: pre-warm, bedtime, wake time, cheap rate window
- Temperatures: target, minimum, overheat
- Rates: cheap/standard price per kWh
- Notification service (e.g., `notify.mobile_app_jon_s_iphone`)
- Heater power (kW) for cost estimation

### Entities created
- Switches: `switch.baby_heater_system`, `switch.cheap_rate_only_mode`, `switch.smart_mode`
- Number: `number.forecast_temperature_threshold`
- Sensors: `sensor.baby_heater_mode`, `sensor.baby_heater_runtime_tonight`, `sensor.baby_heater_estimated_cost_tonight`
- Binary sensor: `binary_sensor.baby_heater_active`

## Notes
- Smart mode decides each night at the pre-warm time based on the forecast low.
- Away mode forces the heater off immediately.
- Manual shutoff is respected until the next cycle (wake time).
