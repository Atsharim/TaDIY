"""Constants for the TaDIY integration."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Final

DOMAIN: Final = "tadiy"


# Version from manifest.json
def _get_version() -> str:
    """Get version from manifest.json."""
    try:
        manifest_path = Path(__file__).parent / "manifest.json"
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)
            return manifest.get("version", "unknown")
    except Exception:
        return "unknown"


VERSION: Final = _get_version()

# Configuration
CONF_HUB: Final = "is_hub"
CONF_ROOM_NAME: Final = "room_name"
CONF_TRV_ENTITIES: Final = "trv_entities"
CONF_MAIN_TEMP_SENSOR: Final = "main_temp_sensor"
CONF_WINDOW_SENSORS: Final = "window_sensors"
CONF_OUTDOOR_SENSOR: Final = "outdoor_sensor"
CONF_HUMIDITY_SENSOR: Final = "humidity_sensor"  # Optional humidity sensor for room
CONF_WEATHER_ENTITY: Final = "weather_entity"  # Optional weather entity for hub (fallback outdoor temp + forecast)
CONF_BOILER_TEMP_SENSOR: Final = (
    "boiler_temp_sensor"  # Optional hot water / boiler supply flow temperature probe
)
CONF_DHW_TEMP_SENSOR: Final = (
    "dhw_temp_sensor"  # Optional domestic hot water / circulation temperature probe
)
CONF_BOILER_MIN_RUN_TIME: Final = (
    "boiler_min_run_time"  # Minimum boiler run time in seconds
)
CONF_CYCLE_LOCK_ON_SETPOINT_DROP: Final = (
    "cycle_lock_on_setpoint_drop"  # Cycle lock release on setpoint drop
)
CONF_PERSON_ENTITIES: Final = (
    "person_entities"  # Optional person entities for location-based control
)
CONF_LOCATION_MODE_ENABLED: Final = (
    "location_mode_enabled"  # Enable location-based control
)
CONF_CUSTOM_MODES: Final = "custom_modes"  # Additional custom modes for hub
CONF_SHOW_PANEL: Final = "show_panel"  # Show schedules panel in sidebar

# Debug Configuration
CONF_DEBUG_ROOMS: Final = "debug_rooms"
CONF_DEBUG_HUB: Final = "debug_hub"
CONF_DEBUG_PANEL: Final = "debug_panel"
CONF_DEBUG_UI: Final = "debug_ui"
CONF_DEBUG_CARDS: Final = "debug_cards"
CONF_DEBUG_TRV: Final = "debug_trv"
CONF_DEBUG_SENSORS: Final = "debug_sensors"
CONF_DEBUG_SCHEDULE: Final = "debug_schedule"
CONF_DEBUG_VERBOSE: Final = "debug_verbose"
CONF_DEBUG_HEATING: Final = "debug_heating"
CONF_DEBUG_CALIBRATION: Final = "debug_calibration"
CONF_DEBUG_EARLY_START: Final = "debug_early_start"

# Global defaults (Hub-level)
CONF_GLOBAL_WINDOW_OPEN_TIMEOUT: Final = "global_window_open_timeout"
CONF_GLOBAL_WINDOW_CLOSE_TIMEOUT: Final = "global_window_close_timeout"
CONF_GLOBAL_DONT_HEAT_BELOW: Final = "global_dont_heat_below"
CONF_GLOBAL_USE_EARLY_START: Final = "global_use_early_start"
CONF_GLOBAL_LEARN_HEATING_RATE: Final = "global_learn_heating_rate"
CONF_GLOBAL_EARLY_START_OFFSET: Final = "global_early_start_offset"
CONF_GLOBAL_EARLY_START_MAX: Final = "global_early_start_max"
CONF_FRIDAY_WEEKEND_START_HOUR: Final = "friday_weekend_start_hour"
CONF_HOMEOFFICE_END_HOUR: Final = "homeoffice_end_hour"
CONF_HOMEOFFICE_SINGLE_DAY: Final = "homeoffice_single_day"


# Room-specific overrides
CONF_WINDOW_OPEN_TIMEOUT: Final = "window_open_timeout"
CONF_WINDOW_CLOSE_TIMEOUT: Final = "window_close_timeout"
CONF_DONT_HEAT_BELOW: Final = "dont_heat_below_outdoor"
CONF_DONT_HEAT_BELOW_OUTDOOR: Final = "dont_heat_below_outdoor"
CONF_WINDOW_NEIGHBOR_SETBACK_ENABLED: Final = "window_neighbor_setback_enabled"
CONF_WINDOW_NEIGHBOR_SETBACK_DELTA: Final = "window_neighbor_setback_delta"
CONF_WINDOW_HOUSE_SETBACK_DELTA: Final = "window_house_setback_delta"
CONF_WINDOW_POST_CLOSE_SETBACK_MINUTES: Final = "window_post_close_setback_minutes"
CONF_GLOBAL_OFFSET_STEP: Final = "global_offset_step"
CONF_GLOBAL_OFFSET_MODE: Final = "global_offset_mode"
CONF_GLOBAL_OFFSET_DURATION_HOURS: Final = "global_offset_duration_hours"

DEFAULT_WINDOW_NEIGHBOR_SETBACK_ENABLED: Final = True
DEFAULT_WINDOW_NEIGHBOR_SETBACK_DELTA: Final = 1.5
DEFAULT_WINDOW_HOUSE_SETBACK_DELTA: Final = 1.0
DEFAULT_WINDOW_POST_CLOSE_SETBACK_MINUTES: Final = 15
DEFAULT_GLOBAL_OFFSET_STEP: Final = 1.5
DEFAULT_GLOBAL_OFFSET_MODE: Final = "next_block"
DEFAULT_GLOBAL_OFFSET_DURATION_HOURS: Final = 3.0
CONF_BOOST_TEMPERATURE: Final = "boost_temperature"
CONF_BOOST_DURATION: Final = "boost_duration"
CONF_USE_EARLY_START: Final = "use_early_start"
CONF_LEARN_HEATING_RATE: Final = "learn_heating_rate"
CONF_TARGET_TEMP_STEP: Final = "target_temp_step"
CONF_TOLERANCE: Final = "tolerance"
CONF_EARLY_START_OFFSET: Final = "early_start_offset"
CONF_EARLY_START_MAX: Final = "early_start_max"
CONF_MIN_HEATING_RATE: Final = "min_heating_rate"
CONF_MAX_HEATING_RATE: Final = "max_heating_rate"
CONF_FROST_PROTECTION_TEMP: Final = "frost_protection_temp"

# Override timeout settings (Hub + Room level)
CONF_GLOBAL_OVERRIDE_TIMEOUT: Final = "global_override_timeout"
CONF_OVERRIDE_TIMEOUT: Final = "override_timeout"

# Override timeout options (Hub: never, 1h, 2h, 3h, 4h, next_block, next_day)
# Room adds "always" option
OVERRIDE_TIMEOUT_NEVER: Final = "never"
OVERRIDE_TIMEOUT_1H: Final = "1h"
OVERRIDE_TIMEOUT_2H: Final = "2h"
OVERRIDE_TIMEOUT_3H: Final = "3h"
OVERRIDE_TIMEOUT_4H: Final = "4h"
OVERRIDE_TIMEOUT_NEXT_BLOCK: Final = "next_block"
OVERRIDE_TIMEOUT_NEXT_DAY: Final = "next_day"
OVERRIDE_TIMEOUT_ALWAYS: Final = "always"  # Room only

DEFAULT_GLOBAL_OVERRIDE_TIMEOUT: Final = OVERRIDE_TIMEOUT_NEXT_BLOCK
DEFAULT_OVERRIDE_TIMEOUT: Final = None  # None = use hub setting

# Override timeout durations in minutes
OVERRIDE_TIMEOUT_DURATIONS: Final = {
    OVERRIDE_TIMEOUT_1H: 60,
    OVERRIDE_TIMEOUT_2H: 120,
    OVERRIDE_TIMEOUT_3H: 180,
    OVERRIDE_TIMEOUT_4H: 240,
}

# Schedule configuration
CONF_SCHEDULES: Final = "schedules"
CONF_SCHEDULE_NAME: Final = "schedule_name"
CONF_SCHEDULE_ENTRIES: Final = "schedule_entries"
CONF_SCHEDULE_TIME: Final = "time"
CONF_SCHEDULE_TEMP: Final = "temperature"

# Default values
DEFAULT_NAME: Final = "TaDIY Hub"
DEFAULT_WINDOW_OPEN_TIMEOUT: Final = 60  # 1 minute grace period
DEFAULT_WINDOW_CLOSE_TIMEOUT: Final = 300  # 5 minutes cooldown
DEFAULT_DONT_HEAT_BELOW: Final = (
    0.0  # 0 = disabled (don't heat when outdoor temp >= this)
)
DEFAULT_USE_EARLY_START: Final = True
DEFAULT_LEARN_HEATING_RATE: Final = True
DEFAULT_TARGET_TEMP_STEP: Final = 0.5
DEFAULT_TOLERANCE: Final = 0.3
DEFAULT_EARLY_START_OFFSET: Final = 5  # minutes
DEFAULT_EARLY_START_MAX: Final = 45  # 45 minutes max pre-heat
DEFAULT_MIN_HEATING_RATE: Final = 0.5  # °C/h - für Options Flow
DEFAULT_MAX_HEATING_RATE: Final = 3.0  # °C/h - für Options Flow
DEFAULT_HEATING_RATE: Final = 1.0
DEFAULT_FROST_PROTECTION_TEMP: Final = 12.0
DEFAULT_AWAY_TEMPERATURE: Final = 17.0  # Per-room away mode temperature
DEFAULT_OFF_TEMPERATURE: Final = (
    17.0  # Temperature when hub mode is "off" (frost safe, no heating)
)
CONF_OFF_TEMPERATURE: Final = "off_temperature"  # Configurable off mode temperature
DEFAULT_FRIDAY_WEEKEND_START_HOUR: Final = 24  # 24 = disabled / midnight
DEFAULT_HOMEOFFICE_END_HOUR: Final = 17  # 17:00 Feierabend, 24 = disabled
DEFAULT_HOMEOFFICE_SINGLE_DAY: Final = "feierabend"  # "feierabend" | "midnight" | False
HOMEOFFICE_RESET_FEIERABEND: Final = "feierabend"
HOMEOFFICE_RESET_MIDNIGHT: Final = "midnight"
HOMEOFFICE_RESET_DISABLED: Final = "false"

# Valve Protection (Anti-Calcification Cycling) - Hub-level settings
CONF_VALVE_PROTECTION_DAY: Final = "valve_protection_day"  # 0=Mon .. 6=Sun
CONF_VALVE_PROTECTION_HOUR: Final = "valve_protection_hour"  # 0-23
CONF_VALVE_PROTECTION_INTERVAL_WEEKS: Final = "valve_protection_interval_weeks"

DEFAULT_VALVE_PROTECTION_DAY: Final = 0  # Monday
DEFAULT_VALVE_PROTECTION_HOUR: Final = 10  # 10:00
DEFAULT_VALVE_PROTECTION_INTERVAL_WEEKS: Final = 2  # every 2 weeks (battery-friendly)

# Room-level valve protection override
CONF_DISABLE_VALVE_PROTECTION: Final = "disable_valve_protection"


# Away temperature configuration (Room-level)
CONF_AWAY_TEMPERATURE: Final = "away_temperature"

# Heating rate limits (validation boundaries)
MIN_HEATING_RATE: Final = 0.05  # Absolute minimum (°C/h)
MAX_HEATING_RATE: Final = 10.0  # Absolute maximum (°C/h)

# Hysteresis settings (anti-cycling deadband)
CONF_HYSTERESIS: Final = "hysteresis"
DEFAULT_HYSTERESIS: Final = 0.5  # °C deadband to prevent rapid cycling
MIN_HYSTERESIS: Final = 0.1
MAX_HYSTERESIS: Final = 2.0

# Target temperature step (minimum change before sending TRV command)
MIN_TARGET_TEMP_STEP: Final = 0.1
MAX_TARGET_TEMP_STEP: Final = 1.0

# TRV Calibration (automatic by default as per user preference)
CONF_TRV_CALIBRATION_MODE: Final = "trv_calibration_mode"
DEFAULT_TRV_CALIBRATION_MODE: Final = "auto"  # auto | manual | disabled
DEFAULT_TRV_OFFSET: Final = 0.0
MIN_TRV_OFFSET: Final = -10.0
MAX_TRV_OFFSET: Final = 10.0

# PID Control settings
CONF_USE_PID_CONTROL: Final = "use_pid_control"
DEFAULT_USE_PID_CONTROL: Final = False  # Disabled by default, opt-in available
CONF_PID_KP: Final = "pid_kp"
CONF_PID_KI: Final = "pid_ki"
CONF_PID_KD: Final = "pid_kd"
DEFAULT_PID_KP: Final = 0.5
DEFAULT_PID_KI: Final = 0.01
DEFAULT_PID_KD: Final = 0.1

# Heating Curve settings
CONF_USE_HEATING_CURVE: Final = "use_heating_curve"
DEFAULT_USE_HEATING_CURVE: Final = False  # Disabled by default, opt-in available
CONF_HEATING_CURVE_SLOPE: Final = "heating_curve_slope"
DEFAULT_HEATING_CURVE_SLOPE: Final = 0.5
MIN_HEATING_CURVE_SLOPE: Final = 0.1

# TRV HVAC Mode Control
CONF_USE_HVAC_OFF_FOR_LOW_TEMP: Final = "use_hvac_off_for_low_temp"
DEFAULT_USE_HVAC_OFF_FOR_LOW_TEMP: Final = (
    False  # Disabled by default - temperature control only, user opts in for HVAC off
)
# Explicit HVAC mode specification (user can override auto-detection)
CONF_TRV_HVAC_MODES: Final = "trv_hvac_modes"
DEFAULT_TRV_HVAC_MODES: Final = None  # None = auto-detect from device state

# Weather Prediction (Phase 3.3)
CONF_USE_WEATHER_PREDICTION: Final = "use_weather_prediction"
DEFAULT_USE_WEATHER_PREDICTION: Final = False  # Disabled by default, opt-in

# Multi-Room Heat Coupling (Phase 3.2)
CONF_ADJACENT_ROOMS: Final = "adjacent_rooms"
CONF_USE_ROOM_COUPLING: Final = "use_room_coupling"
DEFAULT_USE_ROOM_COUPLING: Final = False  # Disabled by default, opt-in
CONF_COUPLING_STRENGTH: Final = "coupling_strength"
DEFAULT_COUPLING_STRENGTH: Final = 0.5  # Temperature adjustment factor (0.0-1.0)

# Thermal Mass Learning settings
CONF_LEARN_COOLING_RATE: Final = "learn_cooling_rate"
DEFAULT_LEARN_COOLING_RATE: Final = True  # Enabled by default, opt-out available
DEFAULT_COOLING_RATE: Final = 0.5  # °C/h conservative default
MIN_COOLING_RATE: Final = 0.1
MAX_COOLING_RATE: Final = 3.0
MAX_HEATING_CURVE_SLOPE: Final = 2.0

# Frost Protection limits
MIN_FROST_PROTECTION: Final = -5.0  # Minimum frost protection temperature
MAX_FROST_PROTECTION: Final = 15.0  # Maximum frost protection temperature

# Window timeout validation
MIN_WINDOW_TIMEOUT: Final = 10  # seconds
MAX_WINDOW_TIMEOUT: Final = 3600  # seconds (1 hour)

# Boost limits
MIN_BOOST_TEMP: Final = 15.0
MAX_BOOST_TEMP: Final = 35.0
MIN_BOOST_DURATION: Final = 5  # minutes
MAX_BOOST_DURATION: Final = 240  # minutes

# Device info
MANUFACTURER: Final = "TaDIY"
MODEL_NAME: Final = "Adaptive Climate Orchestrator"
MODEL_ROOM: Final = "Room Controller"

# Icons
ICON_FROST: Final = "mdi:snowflake"
ICON_BOOST: Final = "mdi:rocket-launch"
ICON_MODE: Final = "mdi:home-automation"
ICON_TEMPERATURE: Final = "mdi:thermometer"
ICON_WINDOW: Final = "mdi:window-open-variant"
ICON_LEARNING: Final = "mdi:brain"
ICON_COMFORT: Final = "mdi:home-thermometer-outline"
ICON_ENERGY: Final = "mdi:lightning-bolt"

# Services
SERVICE_FORCE_REFRESH: Final = "force_refresh"
SERVICE_RESET_LEARNING: Final = "reset_learning"
SERVICE_SET_HUB_MODE: Final = "set_hub_mode"
SERVICE_BOOST_ALL_ROOMS: Final = "boost_all_rooms"
SERVICE_SET_HEATING_CURVE: Final = "set_heating_curve"
SERVICE_GET_SCHEDULE: Final = "get_schedule"
SERVICE_SET_SCHEDULE: Final = "set_schedule"
SERVICE_SET_TRV_CALIBRATION: Final = "set_trv_calibration"
SERVICE_CLEAR_OVERRIDE: Final = "clear_override"
SERVICE_SET_LOCATION_OVERRIDE: Final = "set_location_override"
SERVICE_START_PID_AUTOTUNE: Final = "start_pid_autotune"
SERVICE_STOP_PID_AUTOTUNE: Final = "stop_pid_autotune"
SERVICE_APPLY_PID_AUTOTUNE: Final = "apply_pid_autotune"
SERVICE_REFRESH_WEATHER_FORECAST: Final = "refresh_weather_forecast"
SERVICE_SET_HUB_CONFIG: Final = "set_hub_config"
SERVICE_SET_ROOM_CONFIG: Final = "set_room_config"
SERVICE_SET_HOMEOFFICE_TOMORROW: Final = "set_homeoffice_tomorrow"
SERVICE_SET_HOLIDAY: Final = "set_holiday"
SERVICE_SET_GLOBAL_OFFSET: Final = "set_global_offset"

# Service attributes
ATTR_ROOM: Final = "room"
ATTR_MODE: Final = "mode"
ATTR_TEMPERATURE: Final = "temperature"
ATTR_DURATION_MINUTES: Final = "duration_minutes"
ATTR_HEATING_RATE: Final = "heating_rate"
ATTR_ENTITY_ID: Final = "entity_id"
ATTR_SCHEDULE_TYPE: Final = "schedule_type"
ATTR_BLOCKS: Final = "blocks"
ATTR_OFFSET: Final = "offset"
ATTR_MULTIPLIER: Final = "multiplier"
ATTR_LOCATION_OVERRIDE: Final = "location_override"

# Hub modes
HUB_MODE_NORMAL: Final = "normal"
HUB_MODE_HOMEOFFICE: Final = "homeoffice"
HUB_MODE_HOLIDAY: Final = "holiday"
HUB_MODE_DYNAMIC: Final = "dynamic"
MODE_MANUAL: Final = "manual"
MODE_OFF: Final = "off"

# Default modes (cannot be deleted)
DEFAULT_HUB_MODES: Final = [
    HUB_MODE_NORMAL,
    HUB_MODE_HOMEOFFICE,
    HUB_MODE_HOLIDAY,
    HUB_MODE_DYNAMIC,
    MODE_MANUAL,
    MODE_OFF,
]

# Dynamic mode & night-routine config keys
CONF_DYNAMIC_RULES: Final = "dynamic_rules"
CONF_DYNAMIC_TV_ENTITIES: Final = "dynamic_tv_entities"
CONF_DYNAMIC_OFFICE_ENTITIES: Final = "dynamic_office_entities"
CONF_DYNAMIC_MUSIC_ENTITIES: Final = "dynamic_music_entities"
CONF_DYNAMIC_GUEST_ENTITIES: Final = "dynamic_guest_entities"
CONF_DYNAMIC_BED_ENTITIES: Final = "dynamic_bed_entities"
CONF_DYNAMIC_ALARM_ENTITY: Final = "dynamic_alarm_entity"
CONF_DYNAMIC_NIGHT_START_HOUR: Final = "dynamic_night_start_hour"
CONF_DYNAMIC_NIGHT_END_HOUR: Final = "dynamic_night_end_hour"
CONF_DYNAMIC_NIGHT_TEMP: Final = "dynamic_night_temp"
CONF_DYNAMIC_ACTIVITY_ENTITIES: Final = "dynamic_activity_entities"
CONF_DYNAMIC_COMFORT_TEMP: Final = "dynamic_comfort_temp"
CONF_DYNAMIC_ECO_TEMP: Final = "dynamic_eco_temp"
CONF_DYNAMIC_IDLE_TIMEOUT: Final = "dynamic_idle_timeout"

# Mode limits
MAX_CUSTOM_MODES: Final = 10  # Maximum total number of modes (including defaults)

# Legacy mode names (kept for reference, user can create these if needed)
HUB_MODE_VACATION: Final = "vacation"
HUB_MODE_PARTY: Final = "party"

DEFAULT_HUB_MODE: Final = HUB_MODE_NORMAL

# Boost defaults
DEFAULT_BOOST_TEMPERATURE: Final = 24.0
DEFAULT_BOOST_DURATION: Final = 60

# Update intervals
UPDATE_INTERVAL: Final = 60
HUB_UPDATE_INTERVAL: Final = 60
ROOM_UPDATE_INTERVAL: Final = 5

# Storage keys
STORAGE_VERSION: Final = 1
STORAGE_VERSION_SCHEDULES: Final = 1
STORAGE_VERSION_LEARNING: Final = 1
STORAGE_KEY: Final = "tadiy"
STORAGE_KEY_LEARNING: Final = "learning_data"
STORAGE_KEY_SCHEDULES: Final = "schedules"
STORAGE_KEY_FEATURES: Final = "features"

# Window states
WINDOW_STATE_CLOSED: Final = "closed"
WINDOW_STATE_OPEN_GRACE: Final = "open_within_timeout"
WINDOW_STATE_OPEN_HEATING_STOPPED: Final = "open_heating_stopped"
WINDOW_STATE_CLOSED_COOLDOWN: Final = "closed_cooldown"

# Schedule types
SCHEDULE_NORMAL_WEEKDAY: Final = "normal_weekday"
SCHEDULE_NORMAL_WEEKEND: Final = "normal_weekend"
SCHEDULE_HOMEOFFICE: Final = "homeoffice"
SCHEDULE_VACATION: Final = "vacation"
SCHEDULE_PARTY: Final = "party"

# Schedule type constants (für models/schedule.py)
SCHEDULE_TYPE_DAILY: Final = "daily"
SCHEDULE_TYPE_WEEKDAY: Final = "weekday"
SCHEDULE_TYPE_WEEKEND: Final = "weekend"

# Schedule special temperatures
SCHEDULE_TEMP_FROST: Final = "frost"
SCHEDULE_TEMP_OFF: Final = "off"

DEFAULT_SCHEDULES: Final = {
    SCHEDULE_NORMAL_WEEKDAY: [
        {"time": "06:00", "temperature": 21.0},
        {"time": "08:00", "temperature": 18.0},
        {"time": "16:00", "temperature": 21.0},
        {"time": "22:00", "temperature": 18.0},
    ],
    SCHEDULE_NORMAL_WEEKEND: [
        {"time": "08:00", "temperature": 21.0},
        {"time": "23:00", "temperature": 18.0},
    ],
    SCHEDULE_HOMEOFFICE: [
        {"time": "06:00", "temperature": 21.0},
        {"time": "22:00", "temperature": 18.0},
    ],
    SCHEDULE_VACATION: [
        {"time": "00:00", "temperature": 16.0},
    ],
    SCHEDULE_PARTY: [
        {"time": "00:00", "temperature": 22.0},
    ],
}

# Temperature limits
MIN_TEMP: Final = 5.0
MAX_TEMP: Final = 30.0
DEFAULT_MIN_TEMP: Final = 5.0
DEFAULT_MAX_TEMP: Final = 30.0
MIN_TARGET_TEMP: Final = 5.0  # Verwendet in models
MAX_TARGET_TEMP: Final = 30.0  # Verwendet in models

# TRV temperature limits (user-configurable per room)
CONF_TRV_MIN_TEMP: Final = "trv_min_temp"
CONF_TRV_MAX_TEMP: Final = "trv_max_temp"
DEFAULT_TRV_MIN_TEMP: Final = 5.0
DEFAULT_TRV_MAX_TEMP: Final = 35.0
CONF_DEFAULT_TRV_MIN_TEMP: Final = "default_trv_min_temp"
CONF_DEFAULT_TRV_MAX_TEMP: Final = "default_trv_max_temp"
CONF_DEFAULT_DISABLE_VALVE_PROTECTION: Final = "default_disable_valve_protection"

# TRV control mode
CONF_TRV_MODE: Final = "trv_mode"
CONF_DEFAULT_TRV_MODE: Final = "default_trv_mode"
TRV_MODE_STANDARD: Final = "standard"
TRV_MODE_SONOFF_PID: Final = "sonoff_pid"
TRV_MODE_MOES_HVAC: Final = "moes_hvac"
DEFAULT_TRV_MODE: Final = "standard"

# HVAC modes
HVAC_MODE_OFF: Final = "off"
HVAC_MODE_HEAT: Final = "heat"
HVAC_MODE_AUTO: Final = "auto"

# Preset modes
PRESET_NONE: Final = "none"
PRESET_AWAY: Final = "away"
PRESET_COMFORT: Final = "comfort"
PRESET_ECO: Final = "eco"
PRESET_BOOST: Final = "boost"
PRESET_FROST_PROTECTION: Final = "frost_protection"

# Entity name templates
ENTITY_NAME_CLIMATE: Final = "{room_name}"
ENTITY_NAME_TEMP_SENSOR: Final = "{room_name} Temperature"
ENTITY_NAME_WINDOW_SENSOR: Final = "{room_name} Window State"
ENTITY_NAME_HEATING_RATE: Final = "{room_name} Heating Rate"
