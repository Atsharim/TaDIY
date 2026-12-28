"""Coordinators for TaDIY integration."""

from __future__ import annotations

import asyncio
import logging
import math
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ADJACENT_ROOMS,
    CONF_AWAY_TEMPERATURE,
    CONF_BOILER_TEMP_SENSOR,
    CONF_COUPLING_STRENGTH,
    CONF_CUSTOM_MODES,
    CONF_DHW_TEMP_SENSOR,
    CONF_DEFAULT_DISABLE_VALVE_PROTECTION,
    CONF_DEFAULT_TRV_MAX_TEMP,
    CONF_DEFAULT_TRV_MIN_TEMP,
    CONF_DEFAULT_TRV_MODE,
    CONF_DISABLE_VALVE_PROTECTION,
    CONF_DONT_HEAT_BELOW_OUTDOOR,
    CONF_DYNAMIC_ACTIVITY_ENTITIES,
    CONF_DYNAMIC_ALARM_ENTITY,
    CONF_DYNAMIC_BED_ENTITIES,
    CONF_DYNAMIC_COMFORT_TEMP,
    CONF_DYNAMIC_ECO_TEMP,
    CONF_DYNAMIC_GUEST_ENTITIES,
    CONF_DYNAMIC_IDLE_TIMEOUT,
    CONF_DYNAMIC_MUSIC_ENTITIES,
    CONF_DYNAMIC_NIGHT_END_HOUR,
    CONF_DYNAMIC_NIGHT_START_HOUR,
    CONF_DYNAMIC_NIGHT_TEMP,
    CONF_DYNAMIC_OFFICE_ENTITIES,
    CONF_DYNAMIC_RULES,
    CONF_DYNAMIC_TV_ENTITIES,
    CONF_EARLY_START_MAX,
    CONF_EARLY_START_OFFSET,
    CONF_FRIDAY_WEEKEND_START_HOUR,
    CONF_GLOBAL_DONT_HEAT_BELOW,
    CONF_GLOBAL_EARLY_START_MAX,
    CONF_GLOBAL_EARLY_START_OFFSET,
    CONF_GLOBAL_LEARN_HEATING_RATE,
    CONF_GLOBAL_OFFSET_DURATION_HOURS,
    CONF_GLOBAL_OFFSET_MODE,
    CONF_GLOBAL_OFFSET_STEP,
    CONF_GLOBAL_OVERRIDE_TIMEOUT,
    CONF_GLOBAL_USE_EARLY_START,
    CONF_GLOBAL_WINDOW_CLOSE_TIMEOUT,
    CONF_GLOBAL_WINDOW_OPEN_TIMEOUT,
    CONF_HEATING_CURVE_SLOPE,
    CONF_HOMEOFFICE_END_HOUR,
    CONF_HOMEOFFICE_SINGLE_DAY,
    CONF_HUMIDITY_SENSOR,
    CONF_HYSTERESIS,
    CONF_LOCATION_MODE_ENABLED,
    CONF_MAIN_TEMP_SENSOR,
    CONF_OUTDOOR_SENSOR,
    CONF_PERSON_ENTITIES,
    CONF_PID_KD,
    CONF_PID_KI,
    CONF_PID_KP,
    CONF_ROOM_NAME,
    CONF_TARGET_TEMP_STEP,
    CONF_TRV_ENTITIES,
    CONF_TRV_HVAC_MODES,
    CONF_TRV_MAX_TEMP,
    CONF_TRV_MIN_TEMP,
    CONF_USE_HEATING_CURVE,
    CONF_USE_HVAC_OFF_FOR_LOW_TEMP,
    CONF_USE_PID_CONTROL,
    CONF_USE_ROOM_COUPLING,
    CONF_USE_WEATHER_PREDICTION,
    CONF_VALVE_PROTECTION_DAY,
    CONF_VALVE_PROTECTION_HOUR,
    CONF_VALVE_PROTECTION_INTERVAL_WEEKS,
    CONF_WEATHER_ENTITY,
    CONF_WINDOW_HOUSE_SETBACK_DELTA,
    CONF_WINDOW_NEIGHBOR_SETBACK_DELTA,
    CONF_WINDOW_NEIGHBOR_SETBACK_ENABLED,
    CONF_WINDOW_POST_CLOSE_SETBACK_MINUTES,
    CONF_WINDOW_SENSORS,
    DEFAULT_AWAY_TEMPERATURE,
    DEFAULT_COUPLING_STRENGTH,
    DEFAULT_DONT_HEAT_BELOW,
    DEFAULT_EARLY_START_MAX,
    DEFAULT_EARLY_START_OFFSET,
    DEFAULT_FRIDAY_WEEKEND_START_HOUR,
    DEFAULT_FROST_PROTECTION_TEMP,
    DEFAULT_GLOBAL_OFFSET_DURATION_HOURS,
    DEFAULT_GLOBAL_OFFSET_MODE,
    DEFAULT_GLOBAL_OFFSET_STEP,
    DEFAULT_GLOBAL_OVERRIDE_TIMEOUT,
    DEFAULT_HEATING_CURVE_SLOPE,
    DEFAULT_HOMEOFFICE_END_HOUR,
    DEFAULT_HOMEOFFICE_SINGLE_DAY,
    DEFAULT_HUB_MODE,
    DEFAULT_HUB_MODES,
    DEFAULT_HYSTERESIS,
    DEFAULT_LEARN_HEATING_RATE,
    DEFAULT_PID_KD,
    DEFAULT_PID_KI,
    DEFAULT_PID_KP,
    DEFAULT_TARGET_TEMP_STEP,
    DEFAULT_TRV_MAX_TEMP,
    DEFAULT_TRV_MIN_TEMP,
    DEFAULT_TRV_MODE,
    DEFAULT_USE_EARLY_START,
    DEFAULT_USE_HEATING_CURVE,
    DEFAULT_USE_ROOM_COUPLING,
    DEFAULT_USE_WEATHER_PREDICTION,
    DEFAULT_VALVE_PROTECTION_DAY,
    DEFAULT_VALVE_PROTECTION_HOUR,
    DEFAULT_VALVE_PROTECTION_INTERVAL_WEEKS,
    DEFAULT_WINDOW_CLOSE_TIMEOUT,
    DEFAULT_WINDOW_HOUSE_SETBACK_DELTA,
    DEFAULT_WINDOW_NEIGHBOR_SETBACK_DELTA,
    DEFAULT_WINDOW_NEIGHBOR_SETBACK_ENABLED,
    DEFAULT_WINDOW_OPEN_TIMEOUT,
    DEFAULT_WINDOW_POST_CLOSE_SETBACK_MINUTES,
    DOMAIN,
    HUB_MODE_DYNAMIC,
    HUB_MODE_HOLIDAY,
    HUB_MODE_HOMEOFFICE,
    HUB_MODE_NORMAL,
    HUB_UPDATE_INTERVAL,
    MAX_CUSTOM_MODES,
    MAX_TEMP,
    MIN_TEMP,
    OVERRIDE_TIMEOUT_ALWAYS,
    OVERRIDE_TIMEOUT_NEVER,
    OVERRIDE_TIMEOUT_NEXT_BLOCK,
    ROOM_UPDATE_INTERVAL,
    SCHEDULE_TYPE_DAILY,
    SCHEDULE_TYPE_WEEKDAY,
    SCHEDULE_TYPE_WEEKEND,
    STORAGE_KEY,
    STORAGE_KEY_SCHEDULES,
    STORAGE_VERSION,
    STORAGE_VERSION_SCHEDULES,
)
from .core.control import HeatingController, PIDConfig, PIDHeatingController
from .core.dynamic_mode import DynamicHubConfig, DynamicModeManager, DynamicRule
from .core.early_start import EarlyStartCalculator, HeatUpModel
from .core.heating_curve import HeatingCurve, HeatingCurveConfig
from .core.location import LocationManager
from .core.logger import TaDIYLogger
from .core.orchestrator import RoomOrchestrator
from .core.override import OverrideManager
from .core.room import RoomConfig, RoomData
from .core.room_coupling import RoomCouplingManager
from .core.schedule import ScheduleEngine
from .core.sensor_manager import SensorManager
from .core.trv_manager import MIN_COMMAND_INTERVAL_SECONDS, TrvManager
from .core.weather_predictor import WeatherPredictor
from .core.window import WindowDetector, WindowState

_LOGGER = logging.getLogger(__name__)

# Firmware revert protection: stop fighting TRVs with their own schedules
MAX_FIRMWARE_REVERTS: int = 3
FIRMWARE_REVERT_LOCKOUT_SECONDS: int = 900  # 15 minutes


class TaDIYHubCoordinator(DataUpdateCoordinator):
    """Coordinator for TaDIY Hub (global configuration)."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        config_data: dict[str, Any],
        config_entry: ConfigEntry | None = None,
    ) -> None:
        """Initialize the hub coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name="TaDIY Hub",
            update_interval=timedelta(seconds=HUB_UPDATE_INTERVAL),
        )
        self.entry_id = entry_id
        self.config_entry = config_entry
        # Fehleranalyse: AttributeError 'mappingproxy' object has no attribute 'update'
        # config_data kann als mappingproxy (read-only) übergeben werden; wir erzwingen ein reguläres dict.
        self.config_data = dict(config_data)

        # Hub state
        self.hub_mode = DEFAULT_HUB_MODE
        self.frost_protection_temp = DEFAULT_FROST_PROTECTION_TEMP
        self.off_temperature = config_data.get("off_temperature", 17.0)
        self._hub_mode_set_at: datetime | None = None  # Race condition guard
        self.mode_changed_at: datetime | None = None

        # Custom modes: Start with defaults, load additional from config
        self.custom_modes = list(DEFAULT_HUB_MODES)
        additional_modes = config_data.get(CONF_CUSTOM_MODES, [])
        for mode in additional_modes:
            if mode not in self.custom_modes:
                self.custom_modes.append(mode)

        # Global settings for room coordinators
        self.global_settings: dict[str, Any] = {}

        # Storage
        self.learning_store = Store(
            hass,
            STORAGE_VERSION,
            "{}_{}".format(STORAGE_KEY, entry_id),
        )
        self.schedule_store = Store(
            hass,
            STORAGE_VERSION_SCHEDULES,
            "{}_{}".format(STORAGE_KEY_SCHEDULES, entry_id),
        )
        self.location_store = Store(
            hass,
            1,
            f"tadiy_location_{entry_id}",
        )

        # Overrides tracking
        self.overrides: dict[str, dict[str, Any]] = {}

        # Heat models
        self.heat_models: dict[str, Any] = {}

        # Schedule engine
        self.schedule_engine: Any = None

        # Location-based control & persons
        self.location_mode_enabled = config_data.get(CONF_LOCATION_MODE_ENABLED, False)
        self.person_entities = list(config_data.get(CONF_PERSON_ENTITIES, []))
        self.location_manager = LocationManager(hass, self.person_entities)

        # Dynamic heating & night-routine manager
        self.dynamic_manager = DynamicModeManager(hass, self._build_dynamic_config())

        # Global quick offset (±X°C)
        self.global_offset_temp: float = 0.0
        self.global_offset_step: float = float(
            config_data.get(CONF_GLOBAL_OFFSET_STEP, DEFAULT_GLOBAL_OFFSET_STEP)
        )
        self.global_offset_mode: str = config_data.get(
            CONF_GLOBAL_OFFSET_MODE, DEFAULT_GLOBAL_OFFSET_MODE
        )
        self.global_offset_duration_hours: float = float(
            config_data.get(
                CONF_GLOBAL_OFFSET_DURATION_HOURS, DEFAULT_GLOBAL_OFFSET_DURATION_HOURS
            )
        )
        self.global_offset_until: datetime | None = None
        self._global_offset_room_until: dict[str, datetime] = {}

        # Window neighbor & house setback
        self.window_neighbor_setback_enabled: bool = bool(
            config_data.get(
                CONF_WINDOW_NEIGHBOR_SETBACK_ENABLED,
                DEFAULT_WINDOW_NEIGHBOR_SETBACK_ENABLED,
            )
        )
        self.window_neighbor_setback_delta: float = float(
            config_data.get(
                CONF_WINDOW_NEIGHBOR_SETBACK_DELTA,
                DEFAULT_WINDOW_NEIGHBOR_SETBACK_DELTA,
            )
        )
        self.window_house_setback_delta: float = float(
            config_data.get(
                CONF_WINDOW_HOUSE_SETBACK_DELTA, DEFAULT_WINDOW_HOUSE_SETBACK_DELTA
            )
        )
        self.window_post_close_setback_minutes: int = max(
            0,
            min(
                60,
                int(
                    config_data.get(
                        CONF_WINDOW_POST_CLOSE_SETBACK_MINUTES,
                        DEFAULT_WINDOW_POST_CLOSE_SETBACK_MINUTES,
                    )
                ),
            ),
        )
        self._last_window_closed_at: datetime | None = None

        # Update global settings now that all attributes are initialized
        self._update_global_settings()

        # Single-day homeoffice & holiday tracking
        self._homeoffice_started_date = (
            dt_util.now().date() if self.hub_mode == HUB_MODE_HOMEOFFICE else None
        )
        self._homeoffice_started_time = (
            dt_util.now() if self.hub_mode == HUB_MODE_HOMEOFFICE else None
        )
        self._homeoffice_tomorrow: bool = False
        self._homeoffice_tomorrow_set_date = None
        self._holiday_until: date | None = None

        self.data = {
            "hub": True,
            "name": config_data.get("name", "TaDIY Hub"),
            "hub_mode": self.hub_mode,
            "frost_protection_temp": self.frost_protection_temp,
        }

        # Weather Predictor (Phase 3.3)
        weather_entity = config_data.get(CONF_WEATHER_ENTITY)
        if weather_entity:
            self.weather_predictor = WeatherPredictor(hass, weather_entity)
            _LOGGER.info(
                "Weather predictor initialized with entity: %s", weather_entity
            )
        else:
            self.weather_predictor: WeatherPredictor | None = None

        # Weather update tracking
        self._last_weather_update: dt_util.dt.datetime | None = None
        self._weather_update_interval = timedelta(minutes=30)

        # Room Coupling Manager (Phase 3.2)
        self.room_coupling_manager = RoomCouplingManager()

        # Optional boiler / hot water supply flow temperature probe
        self.boiler_temp_sensor = config_data.get(CONF_BOILER_TEMP_SENSOR)
        self.boiler_temperature: float | None = None
        self.boiler_sensor_available: bool = True
        self.boiler_active: bool = False

        # Optional domestic hot water (DHW) / circulation temperature probe
        self.dhw_temp_sensor = config_data.get(CONF_DHW_TEMP_SENSOR)
        self.dhw_temperature: float | None = None
        self.dhw_sensor_available: bool = True

    def _build_dynamic_config(self) -> DynamicHubConfig:
        """Build DynamicHubConfig from current hub config_data and hub_mode."""
        return DynamicHubConfig(
            enabled=self.hub_mode == HUB_MODE_DYNAMIC,
            tv_entities=list(self.config_data.get(CONF_DYNAMIC_TV_ENTITIES, []) or []),
            office_entities=list(
                self.config_data.get(CONF_DYNAMIC_OFFICE_ENTITIES, []) or []
            ),
            music_entities=list(
                self.config_data.get(CONF_DYNAMIC_MUSIC_ENTITIES, []) or []
            ),
            guest_entities=list(
                self.config_data.get(CONF_DYNAMIC_GUEST_ENTITIES, []) or []
            ),
            bed_entities=list(
                self.config_data.get(CONF_DYNAMIC_BED_ENTITIES, []) or []
            ),
            alarm_entity=self.config_data.get(CONF_DYNAMIC_ALARM_ENTITY) or None,
            night_start_hour=int(
                self.config_data.get(CONF_DYNAMIC_NIGHT_START_HOUR, 21)
            ),
            night_end_hour=int(self.config_data.get(CONF_DYNAMIC_NIGHT_END_HOUR, 6)),
            night_temp=float(self.config_data.get(CONF_DYNAMIC_NIGHT_TEMP, 17.5)),
            rules=[
                DynamicRule.from_dict(r)
                for r in (self.config_data.get(CONF_DYNAMIC_RULES, []) or [])
                if isinstance(r, dict)
            ],
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from coordinator."""
        try:
            # Hub coordinator holds global config
            # Hub coordinator holds global config
            # self._update_hub_mode() -> REMOVED: Causes circular update loop (reverts state)
            # self._update_frost_protection_temp() -> REMOVED: Causes circular update loop

            # Update location state if location mode enabled
            if self.location_mode_enabled:
                location_state = self.location_manager.update_location_state()
                _LOGGER.debug(
                    "Location state: %d/%d persons home",
                    location_state.person_count_home,
                    location_state.person_count_total,
                )
            self._update_global_settings()

            # Activate scheduled homeoffice tomorrow when date rolls over
            now = dt_util.now()
            today = now.date()
            if self._homeoffice_tomorrow:
                set_date = getattr(self, "_homeoffice_tomorrow_set_date", None)
                if set_date is None or today > set_date:
                    self._homeoffice_tomorrow = False
                    self._homeoffice_tomorrow_set_date = None
                    if set_date is not None and today == set_date + timedelta(days=1):
                        _LOGGER.info(
                            "TaDIY: Activating scheduled Homeoffice for today (%s)",
                            today,
                        )
                        self.set_hub_mode(HUB_MODE_HOMEOFFICE)
                    await self.async_save_schedules()

            # Auto-reset single-day homeoffice mode at homeoffice_end_hour or midnight
            single_day = self.global_settings.get(
                CONF_HOMEOFFICE_SINGLE_DAY, DEFAULT_HOMEOFFICE_SINGLE_DAY
            )
            if self.hub_mode == HUB_MODE_HOMEOFFICE and single_day not in (
                False,
                "false",
            ):
                end_hour = self.global_settings.get(
                    CONF_HOMEOFFICE_END_HOUR, DEFAULT_HOMEOFFICE_END_HOUR
                )
                started_date = self._homeoffice_started_date
                started_time = getattr(self, "_homeoffice_started_time", None)

                should_reset = False
                if started_date is None:
                    should_reset = True
                elif today != started_date:
                    should_reset = True
                elif (
                    single_day not in ("midnight", "mitternacht")
                    and end_hour < 24
                    and now.hour >= end_hour
                ):
                    if (
                        started_time is None
                        or started_time.hour < end_hour
                        or (now - started_time).total_seconds() > 3600
                    ):
                        should_reset = True

                if should_reset:
                    _LOGGER.info(
                        "TaDIY: Single-day homeoffice mode ended (mode=%s, end hour: %02d:00), resetting hub mode to normal",
                        single_day,
                        end_hour if (started_date and today == started_date) else 0,
                    )
                    self.set_hub_mode(HUB_MODE_NORMAL)
                    await self.async_save_schedules()

            # Auto-reset holiday mode once holiday_until date has passed
            if (
                self.hub_mode == HUB_MODE_HOLIDAY
                and self._holiday_until is not None
                and today > self._holiday_until
            ):
                _LOGGER.info(
                    "TaDIY: Holiday mode expired (until=%s), resetting hub mode to normal",
                    self._holiday_until.isoformat(),
                )
                self._holiday_until = None
                self.set_hub_mode(HUB_MODE_NORMAL)
                await self.async_save_schedules()

            # Update weather forecast periodically (every 30 min)
            await self._update_weather_forecast()

            if self.global_offset_temp and (
                (
                    self.global_offset_mode == "duration"
                    and self.global_offset_until is not None
                    and dt_util.utcnow() >= self.global_offset_until
                )
                or (
                    self.global_offset_mode == "next_block"
                    and not any(
                        boundary > dt_util.utcnow()
                        for boundary in self._global_offset_room_until.values()
                    )
                )
            ):
                self.global_offset_temp = 0.0
                self.global_offset_until = None
                self._global_offset_room_until.clear()
                await self.async_save_schedules()
                self._notify_rooms_global_offset()

            # Build data dict
            data_dict = {
                "hub": True,
                "name": self.config_data.get("name", "TaDIY Hub"),
                "hub_mode": self.hub_mode,
                "frost_protection_temp": self.frost_protection_temp,
                "homeoffice_tomorrow": getattr(self, "_homeoffice_tomorrow", False),
                "holiday_until": (
                    self._holiday_until.isoformat()
                    if getattr(self, "_holiday_until", None)
                    else None
                ),
                "holiday_days_remaining": (
                    max(0, (self._holiday_until - dt_util.now().date()).days + 1)
                    if getattr(self, "_holiday_until", None)
                    else 0
                ),
                "global_offset_temp": self.global_offset_temp,
                "global_offset_step": self.global_offset_step,
                "global_offset_mode": self.global_offset_mode,
                "global_offset_duration_hours": self.global_offset_duration_hours,
                "global_offset_until": (
                    self.global_offset_until.isoformat()
                    if self.global_offset_until
                    else None
                ),
                CONF_PERSON_ENTITIES: self.person_entities,
                CONF_WINDOW_NEIGHBOR_SETBACK_ENABLED: self.window_neighbor_setback_enabled,
                CONF_WINDOW_NEIGHBOR_SETBACK_DELTA: self.window_neighbor_setback_delta,
                CONF_WINDOW_HOUSE_SETBACK_DELTA: self.window_house_setback_delta,
                CONF_WINDOW_POST_CLOSE_SETBACK_MINUTES: self.window_post_close_setback_minutes,
                CONF_DHW_TEMP_SENSOR: self.dhw_temp_sensor,
            }

            # Optional boiler supply flow temperature probe
            if self.boiler_temp_sensor:
                sensor_state = self.hass.states.get(self.boiler_temp_sensor)
                if sensor_state and sensor_state.state not in (
                    STATE_UNAVAILABLE,
                    STATE_UNKNOWN,
                    None,
                    "",
                ):
                    try:
                        self.boiler_temperature = round(float(sensor_state.state), 1)
                        self.boiler_sensor_available = True
                    except (ValueError, TypeError):
                        self.boiler_sensor_available = False
                elif sensor_state and sensor_state.state in (
                    STATE_UNAVAILABLE,
                    STATE_UNKNOWN,
                ):
                    # Sensor is temporarily unavailable/offline - preserve last known temperature
                    self.boiler_sensor_available = False
                else:
                    self.boiler_sensor_available = False

                if self.boiler_temperature is not None:
                    # Boiler considered actively delivering heat when supply temp is >= 45.0°C
                    self.boiler_active = self.boiler_temperature >= 45.0

                data_dict["boiler_temperature"] = self.boiler_temperature
                data_dict["boiler_sensor_available"] = self.boiler_sensor_available
                data_dict["boiler_active"] = self.boiler_active
                data_dict["boiler_temp_sensor_id"] = self.boiler_temp_sensor

            # Optional DHW / circulation temperature probe
            if self.dhw_temp_sensor:
                sensor_state = self.hass.states.get(self.dhw_temp_sensor)
                if sensor_state and sensor_state.state not in (
                    STATE_UNAVAILABLE,
                    STATE_UNKNOWN,
                    None,
                    "",
                ):
                    try:
                        self.dhw_temperature = round(float(sensor_state.state), 1)
                        self.dhw_sensor_available = True
                    except (ValueError, TypeError):
                        self.dhw_sensor_available = False
                elif sensor_state and sensor_state.state in (
                    STATE_UNAVAILABLE,
                    STATE_UNKNOWN,
                ):
                    self.dhw_sensor_available = False
                else:
                    self.dhw_sensor_available = False

                data_dict["dhw_temperature"] = self.dhw_temperature
                data_dict["dhw_sensor_available"] = self.dhw_sensor_available
                data_dict["dhw_temp_sensor_id"] = self.dhw_temp_sensor

            # Add location status if location mode enabled
            if self.location_mode_enabled:
                location_state = self.location_manager.get_location_state()
                if location_state.anyone_home:
                    location_status = f"{location_state.person_count_home}/{location_state.person_count_total} Home"
                else:
                    location_status = "Away (nobody home)"

                data_dict["location_status"] = location_status
                data_dict["location_attributes"] = {
                    "anyone_home": location_state.anyone_home,
                    "person_count_home": location_state.person_count_home,
                    "person_count_total": location_state.person_count_total,
                    "persons_home": location_state.persons_home,
                    "persons_away": location_state.persons_away,
                    "last_updated": location_state.last_updated.isoformat(),
                }
            else:
                data_dict["location_status"] = "Disabled"
                data_dict["location_attributes"] = {}

            self.data.update(data_dict)

            # Add weather prediction data if available
            if self.weather_predictor:
                weather_summary = self.weather_predictor.get_forecast_summary()
                self.data["weather_prediction"] = weather_summary

            return self.data
        except Exception as err:
            raise UpdateFailed("Error updating TaDIY Hub: {}".format(err)) from err

    def _update_global_settings(self) -> None:
        """Update global settings from config_data."""
        # Synchronize dynamic hub attributes from config_data if present
        if hasattr(self, "config_data") and isinstance(self.config_data, dict):
            if CONF_PERSON_ENTITIES in self.config_data:
                self.person_entities = list(
                    self.config_data.get(CONF_PERSON_ENTITIES) or []
                )
            self.boiler_temp_sensor = (
                self.config_data.get(CONF_BOILER_TEMP_SENSOR) or None
            )
            self.dhw_temp_sensor = self.config_data.get(CONF_DHW_TEMP_SENSOR) or None
            if CONF_GLOBAL_OFFSET_STEP in self.config_data:
                self.global_offset_step = float(
                    self.config_data.get(
                        CONF_GLOBAL_OFFSET_STEP, DEFAULT_GLOBAL_OFFSET_STEP
                    )
                )
            if (
                not self.global_offset_temp
                and CONF_GLOBAL_OFFSET_MODE in self.config_data
            ):
                self.global_offset_mode = str(
                    self.config_data.get(
                        CONF_GLOBAL_OFFSET_MODE, DEFAULT_GLOBAL_OFFSET_MODE
                    )
                )
            if (
                not self.global_offset_temp
                and CONF_GLOBAL_OFFSET_DURATION_HOURS in self.config_data
            ):
                self.global_offset_duration_hours = float(
                    self.config_data.get(
                        CONF_GLOBAL_OFFSET_DURATION_HOURS,
                        DEFAULT_GLOBAL_OFFSET_DURATION_HOURS,
                    )
                )
            if CONF_WINDOW_NEIGHBOR_SETBACK_ENABLED in self.config_data:
                self.window_neighbor_setback_enabled = bool(
                    self.config_data.get(
                        CONF_WINDOW_NEIGHBOR_SETBACK_ENABLED,
                        DEFAULT_WINDOW_NEIGHBOR_SETBACK_ENABLED,
                    )
                )
            if CONF_WINDOW_NEIGHBOR_SETBACK_DELTA in self.config_data:
                self.window_neighbor_setback_delta = float(
                    self.config_data.get(
                        CONF_WINDOW_NEIGHBOR_SETBACK_DELTA,
                        DEFAULT_WINDOW_NEIGHBOR_SETBACK_DELTA,
                    )
                )
            if CONF_WINDOW_HOUSE_SETBACK_DELTA in self.config_data:
                self.window_house_setback_delta = float(
                    self.config_data.get(
                        CONF_WINDOW_HOUSE_SETBACK_DELTA,
                        DEFAULT_WINDOW_HOUSE_SETBACK_DELTA,
                    )
                )
            if CONF_WINDOW_POST_CLOSE_SETBACK_MINUTES in self.config_data:
                self.window_post_close_setback_minutes = max(
                    0,
                    min(
                        60,
                        int(
                            self.config_data.get(
                                CONF_WINDOW_POST_CLOSE_SETBACK_MINUTES,
                                DEFAULT_WINDOW_POST_CLOSE_SETBACK_MINUTES,
                            )
                        ),
                    ),
                )

        early_offset = self.config_data.get(
            CONF_EARLY_START_OFFSET,
            self.config_data.get(
                CONF_GLOBAL_EARLY_START_OFFSET, DEFAULT_EARLY_START_OFFSET
            ),
        )
        early_max = self.config_data.get(
            CONF_EARLY_START_MAX,
            self.config_data.get(CONF_GLOBAL_EARLY_START_MAX, DEFAULT_EARLY_START_MAX),
        )
        self.global_settings.update(
            {
                CONF_GLOBAL_WINDOW_OPEN_TIMEOUT: int(
                    self.config_data.get(
                        CONF_GLOBAL_WINDOW_OPEN_TIMEOUT, DEFAULT_WINDOW_OPEN_TIMEOUT
                    )
                ),
                CONF_GLOBAL_WINDOW_CLOSE_TIMEOUT: int(
                    self.config_data.get(
                        CONF_GLOBAL_WINDOW_CLOSE_TIMEOUT, DEFAULT_WINDOW_CLOSE_TIMEOUT
                    )
                ),
                CONF_GLOBAL_DONT_HEAT_BELOW: self.config_data.get(
                    CONF_DONT_HEAT_BELOW_OUTDOOR,
                    self.config_data.get(
                        CONF_GLOBAL_DONT_HEAT_BELOW, DEFAULT_DONT_HEAT_BELOW
                    ),
                ),
                CONF_GLOBAL_USE_EARLY_START: self.config_data.get(
                    CONF_GLOBAL_USE_EARLY_START, DEFAULT_USE_EARLY_START
                ),
                CONF_GLOBAL_LEARN_HEATING_RATE: self.config_data.get(
                    CONF_GLOBAL_LEARN_HEATING_RATE, DEFAULT_LEARN_HEATING_RATE
                ),
                CONF_GLOBAL_EARLY_START_OFFSET: int(early_offset),
                CONF_GLOBAL_EARLY_START_MAX: int(early_max),
                CONF_GLOBAL_OVERRIDE_TIMEOUT: self.config_data.get(
                    CONF_GLOBAL_OVERRIDE_TIMEOUT, DEFAULT_GLOBAL_OVERRIDE_TIMEOUT
                ),
                CONF_FRIDAY_WEEKEND_START_HOUR: int(
                    self.config_data.get(
                        CONF_FRIDAY_WEEKEND_START_HOUR,
                        DEFAULT_FRIDAY_WEEKEND_START_HOUR,
                    )
                ),
                CONF_HOMEOFFICE_END_HOUR: int(
                    self.config_data.get(
                        CONF_HOMEOFFICE_END_HOUR,
                        DEFAULT_HOMEOFFICE_END_HOUR,
                    )
                ),
                CONF_HOMEOFFICE_SINGLE_DAY: (
                    False
                    if self.config_data.get(
                        CONF_HOMEOFFICE_SINGLE_DAY,
                        DEFAULT_HOMEOFFICE_SINGLE_DAY,
                    )
                    in (False, "false")
                    else (
                        "midnight"
                        if str(
                            self.config_data.get(
                                CONF_HOMEOFFICE_SINGLE_DAY,
                                DEFAULT_HOMEOFFICE_SINGLE_DAY,
                            )
                        ).lower()
                        in ("midnight", "mitternacht")
                        else "feierabend"
                    )
                ),
                CONF_VALVE_PROTECTION_DAY: int(
                    self.config_data.get(
                        CONF_VALVE_PROTECTION_DAY, DEFAULT_VALVE_PROTECTION_DAY
                    )
                ),
                CONF_VALVE_PROTECTION_HOUR: int(
                    self.config_data.get(
                        CONF_VALVE_PROTECTION_HOUR, DEFAULT_VALVE_PROTECTION_HOUR
                    )
                ),
                CONF_VALVE_PROTECTION_INTERVAL_WEEKS: int(
                    self.config_data.get(
                        CONF_VALVE_PROTECTION_INTERVAL_WEEKS,
                        DEFAULT_VALVE_PROTECTION_INTERVAL_WEEKS,
                    )
                ),
                CONF_USE_HEATING_CURVE: self.config_data.get(
                    CONF_USE_HEATING_CURVE, DEFAULT_USE_HEATING_CURVE
                ),
                CONF_HEATING_CURVE_SLOPE: float(
                    self.config_data.get(
                        CONF_HEATING_CURVE_SLOPE, DEFAULT_HEATING_CURVE_SLOPE
                    )
                ),
                CONF_USE_WEATHER_PREDICTION: self.config_data.get(
                    CONF_USE_WEATHER_PREDICTION, DEFAULT_USE_WEATHER_PREDICTION
                ),
                CONF_BOILER_TEMP_SENSOR: getattr(self, "boiler_temp_sensor", None),
                CONF_DHW_TEMP_SENSOR: getattr(self, "dhw_temp_sensor", None),
                CONF_PERSON_ENTITIES: getattr(self, "person_entities", []),
                CONF_GLOBAL_OFFSET_STEP: getattr(
                    self, "global_offset_step", DEFAULT_GLOBAL_OFFSET_STEP
                ),
                CONF_GLOBAL_OFFSET_MODE: getattr(
                    self, "global_offset_mode", DEFAULT_GLOBAL_OFFSET_MODE
                ),
                CONF_GLOBAL_OFFSET_DURATION_HOURS: getattr(
                    self,
                    "global_offset_duration_hours",
                    DEFAULT_GLOBAL_OFFSET_DURATION_HOURS,
                ),
                CONF_WINDOW_NEIGHBOR_SETBACK_ENABLED: getattr(
                    self,
                    "window_neighbor_setback_enabled",
                    DEFAULT_WINDOW_NEIGHBOR_SETBACK_ENABLED,
                ),
                CONF_WINDOW_NEIGHBOR_SETBACK_DELTA: getattr(
                    self,
                    "window_neighbor_setback_delta",
                    DEFAULT_WINDOW_NEIGHBOR_SETBACK_DELTA,
                ),
                CONF_WINDOW_HOUSE_SETBACK_DELTA: getattr(
                    self,
                    "window_house_setback_delta",
                    DEFAULT_WINDOW_HOUSE_SETBACK_DELTA,
                ),
                CONF_WINDOW_POST_CLOSE_SETBACK_MINUTES: getattr(
                    self,
                    "window_post_close_setback_minutes",
                    DEFAULT_WINDOW_POST_CLOSE_SETBACK_MINUTES,
                ),
                CONF_DEFAULT_TRV_MODE: self.config_data.get(
                    CONF_DEFAULT_TRV_MODE, DEFAULT_TRV_MODE
                ),
                CONF_DEFAULT_TRV_MIN_TEMP: float(
                    self.config_data.get(
                        CONF_DEFAULT_TRV_MIN_TEMP,
                        self.config_data.get(CONF_TRV_MIN_TEMP, DEFAULT_TRV_MIN_TEMP),
                    )
                ),
                CONF_DEFAULT_TRV_MAX_TEMP: float(
                    self.config_data.get(
                        CONF_DEFAULT_TRV_MAX_TEMP,
                        self.config_data.get(CONF_TRV_MAX_TEMP, DEFAULT_TRV_MAX_TEMP),
                    )
                ),
                CONF_DEFAULT_DISABLE_VALVE_PROTECTION: bool(
                    self.config_data.get(
                        CONF_DEFAULT_DISABLE_VALVE_PROTECTION,
                        self.config_data.get(CONF_DISABLE_VALVE_PROTECTION, False),
                    )
                ),
                CONF_AWAY_TEMPERATURE: float(
                    self.config_data.get(
                        CONF_AWAY_TEMPERATURE, DEFAULT_AWAY_TEMPERATURE
                    )
                ),
                CONF_HYSTERESIS: float(
                    self.config_data.get(CONF_HYSTERESIS, DEFAULT_HYSTERESIS)
                ),
                CONF_TARGET_TEMP_STEP: float(
                    self.config_data.get(
                        CONF_TARGET_TEMP_STEP, DEFAULT_TARGET_TEMP_STEP
                    )
                ),
                CONF_COUPLING_STRENGTH: float(
                    self.config_data.get(
                        CONF_COUPLING_STRENGTH, DEFAULT_COUPLING_STRENGTH
                    )
                ),
            }
        )

        if hasattr(self, "location_manager") and self.location_manager:
            persons = getattr(self, "person_entities", [])
            self.location_manager.person_entity_ids = persons
            self.location_manager.person_entities = persons

    def _find_hub_mode_entity_id(self) -> str | None:
        """Find the hub mode select entity ID dynamically.

        The entity_id depends on the device name (entry.title), so we cannot
        hardcode it.  We try common patterns first, then fall back to a state
        machine scan.
        """
        if hasattr(self, "_cached_hub_mode_entity_id"):
            return self._cached_hub_mode_entity_id

        # Try common patterns (device name "TaDIY Hub" + entity name "Mode")
        candidates = [
            f"select.{DOMAIN}_hub_mode",
            f"select.{DOMAIN}_hub_hub_mode",  # Legacy fallback
        ]
        for entity_id in candidates:
            state = self.hass.states.get(entity_id)
            if state is not None:
                self._cached_hub_mode_entity_id = entity_id
                return entity_id

        # Fallback: scan state machine for any select entity containing hub_mode
        for state in self.hass.states.async_all("select"):
            if "hub_mode" in state.entity_id and DOMAIN in state.entity_id:
                self._cached_hub_mode_entity_id = state.entity_id
                return state.entity_id

        return None

    def _update_hub_mode(self) -> None:
        """Update hub mode from select entity if available.

        Skips the entity read for 10 seconds after set_hub_mode() to prevent
        a race condition where the stale entity state overwrites the new mode.
        """
        if self._hub_mode_set_at is not None:
            elapsed = (dt_util.utcnow() - self._hub_mode_set_at).total_seconds()
            if elapsed < 10:
                return

        select_entity_id = self._find_hub_mode_entity_id()
        if not select_entity_id:
            return

        select_state = self.hass.states.get(select_entity_id)

        if select_state and select_state.state not in ("unknown", "unavailable"):
            # Accept any mode that's in the custom_modes list (includes manual, off)
            if select_state.state in self.custom_modes:
                self.hub_mode = select_state.state

    def _update_frost_protection_temp(self) -> None:
        """Update frost protection temperature from number entity if available."""
        # Try common entity_id patterns (device name varies)
        number_state = None
        for entity_id in [
            f"number.{DOMAIN}_hub_frost_protection_temperature",
            f"number.{DOMAIN}_hub_frost_protection",
            f"number.{DOMAIN}_frost_protection",
        ]:
            number_state = self.hass.states.get(entity_id)
            if number_state is not None:
                break

        if number_state and number_state.state not in ("unknown", "unavailable"):
            try:
                temp = float(number_state.state)
                self.frost_protection_temp = temp
                _LOGGER.debug("Frost protection temp updated to: %.1f°C", temp)
            except (ValueError, TypeError):
                pass

    async def async_load_schedules(self) -> None:
        """Load and parse schedules from storage."""
        _LOGGER.debug("Loading schedules for TaDIY Hub")

        data = await self.schedule_store.async_load()

        if not data:
            _LOGGER.info("No schedule data found, starting fresh")
            return

        try:
            hub_data = data.get("hub", {})
            self.hub_mode = hub_data.get("current_mode", DEFAULT_HUB_MODE)
            self.frost_protection_temp = hub_data.get(
                "frost_protection_temp",
                DEFAULT_FROST_PROTECTION_TEMP,
            )

            offset = hub_data.get("global_offset")
            if isinstance(offset, dict):
                try:
                    now = dt_util.utcnow()
                    mode = offset["mode"]
                    until = self._stored_utc_datetime(offset.get("until"))
                    room_until = {
                        key: boundary
                        for key, value in offset.get("room_until", {}).items()
                        if (boundary := self._stored_utc_datetime(value))
                        and boundary > now
                    }
                    if (mode == "duration" and until and until > now) or (
                        mode == "next_block" and room_until
                    ):
                        value = float(offset["temperature"])
                        duration = float(offset["duration_hours"])
                        if (
                            not math.isfinite(value)
                            or not math.isfinite(duration)
                            or duration <= 0
                        ):
                            raise ValueError("invalid saved offset")
                        self.global_offset_temp = value
                        self.global_offset_mode = mode
                        self.global_offset_duration_hours = duration
                        self.global_offset_until = until
                        self._global_offset_room_until = room_until
                except (AttributeError, KeyError, TypeError, ValueError):
                    _LOGGER.warning("Ignoring invalid saved TaDIY global offset")

            try:
                self.mode_changed_at = self._stored_utc_datetime(
                    hub_data.get("mode_changed_at")
                )
            except (ValueError, TypeError):
                self.mode_changed_at = None

            # Restore homeoffice tracking
            started_date_str = hub_data.get("homeoffice_started_date")
            try:
                self._homeoffice_started_date = (
                    date.fromisoformat(started_date_str) if started_date_str else None
                )
            except (ValueError, TypeError):
                self._homeoffice_started_date = None

            started_time_str = hub_data.get("homeoffice_started_time")
            try:
                self._homeoffice_started_time = self._stored_utc_datetime(
                    started_time_str
                )
                if self._homeoffice_started_time:
                    self._homeoffice_started_time = dt_util.as_local(
                        self._homeoffice_started_time
                    )
            except (ValueError, TypeError):
                self._homeoffice_started_time = None

            self._homeoffice_tomorrow = hub_data.get("homeoffice_tomorrow", False)
            tomorrow_date_str = hub_data.get("homeoffice_tomorrow_set_date")
            try:
                self._homeoffice_tomorrow_set_date = (
                    date.fromisoformat(tomorrow_date_str) if tomorrow_date_str else None
                )
            except (ValueError, TypeError):
                self._homeoffice_tomorrow_set_date = None

            holiday_until_str = hub_data.get("holiday_until")
            try:
                self._holiday_until = (
                    date.fromisoformat(holiday_until_str) if holiday_until_str else None
                )
            except (ValueError, TypeError):
                self._holiday_until = None

            # Auto-reset expired holiday mode on startup
            if (
                self.hub_mode == HUB_MODE_HOLIDAY
                and self._holiday_until is not None
                and dt_util.now().date() > self._holiday_until
            ):
                _LOGGER.info(
                    "TaDIY: Expired holiday mode on startup (until=%s), resetting to normal",
                    self._holiday_until.isoformat(),
                )
                self._holiday_until = None
                self.hub_mode = HUB_MODE_NORMAL
                self.mode_changed_at = dt_util.utcnow()
                self.hass.async_create_task(self.async_save_schedules())

            # Auto-reset stale homeoffice on startup
            if self.hub_mode == HUB_MODE_HOMEOFFICE:
                single_day = self.global_settings.get(
                    CONF_HOMEOFFICE_SINGLE_DAY, DEFAULT_HOMEOFFICE_SINGLE_DAY
                )
                if single_day not in (False, "false"):
                    today = dt_util.now().date()
                    if (
                        self._homeoffice_started_date is None
                        or self._homeoffice_started_date != today
                    ):
                        _LOGGER.info(
                            "TaDIY: Stale Homeoffice mode on startup (started: %s, today: %s), resetting to normal",
                            self._homeoffice_started_date,
                            today,
                        )
                        self.hub_mode = HUB_MODE_NORMAL
                        self.mode_changed_at = dt_util.utcnow()
                        self._homeoffice_started_date = None
                        self._homeoffice_started_time = None
                        self.hass.async_create_task(self.async_save_schedules())

            # Load custom modes
            saved_modes = hub_data.get("custom_modes", [])
            if saved_modes:
                # Merge with defaults (ensure defaults are always present)
                self.custom_modes = list(DEFAULT_HUB_MODES)
                for mode in saved_modes:
                    if mode not in self.custom_modes:
                        self.custom_modes.append(mode)
                _LOGGER.debug("Loaded custom modes: %s", self.custom_modes)

            if self.schedule_engine:
                self.schedule_engine.set_frost_protection_temp(
                    self.frost_protection_temp
                )

            _LOGGER.info("Schedules loaded successfully")
        except Exception as err:
            _LOGGER.error("Failed to load schedules: %s", err)

    @staticmethod
    def _stored_utc_datetime(value: str | None) -> datetime | None:
        if not value:
            return None
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            return None
        return dt_util.as_utc(parsed)

    async def async_save_schedules(self, *, raise_on_error: bool = False) -> None:
        """Save schedule data to storage."""
        _LOGGER.debug("Saving schedules for TaDIY Hub")

        try:
            data = {
                "hub": {
                    "current_mode": self.hub_mode,
                    "mode_changed_at": (
                        self.mode_changed_at.isoformat()
                        if self.mode_changed_at
                        else None
                    ),
                    "frost_protection_temp": self.frost_protection_temp,
                    "custom_modes": list(self.custom_modes),
                    "global_offset": {
                        "temperature": self.global_offset_temp,
                        "mode": self.global_offset_mode,
                        "duration_hours": self.global_offset_duration_hours,
                        "until": (
                            self.global_offset_until.isoformat()
                            if self.global_offset_until
                            else None
                        ),
                        "room_until": {
                            key: value.isoformat()
                            for key, value in self._global_offset_room_until.items()
                        },
                    },
                    "homeoffice_started_date": (
                        self._homeoffice_started_date.isoformat()
                        if self._homeoffice_started_date
                        else None
                    ),
                    "homeoffice_started_time": (
                        self._homeoffice_started_time.isoformat()
                        if getattr(self, "_homeoffice_started_time", None)
                        else None
                    ),
                    "homeoffice_tomorrow": getattr(self, "_homeoffice_tomorrow", False),
                    "homeoffice_tomorrow_set_date": (
                        self._homeoffice_tomorrow_set_date.isoformat()
                        if getattr(self, "_homeoffice_tomorrow_set_date", None)
                        else None
                    ),
                    "holiday_until": (
                        self._holiday_until.isoformat()
                        if getattr(self, "_holiday_until", None)
                        else None
                    ),
                },
                "rooms": {},
            }

            await self.schedule_store.async_save(data)
            _LOGGER.info("Schedules saved successfully")
        except Exception as err:
            _LOGGER.error("Failed to save schedules: %s", err)
            if raise_on_error:
                raise

    async def async_load_learning_data(self) -> None:
        """Load learning data from storage."""
        from .core.early_start import HeatUpModel

        _LOGGER.debug("Loading learning data for TaDIY Hub")

        data = await self.learning_store.async_load()

        if not data:
            _LOGGER.info("No learning data found, starting fresh")
            return

        try:
            for room_name, model_data in data.items():
                if room_name in self.heat_models:
                    # Convert dict back to HeatUpModel object
                    if isinstance(model_data, dict):
                        self.heat_models[room_name] = HeatUpModel.from_dict(model_data)
                        _LOGGER.debug(
                            "Loaded learning data for room %s: %.2f°C/h (%d samples)",
                            room_name,
                            model_data.get("degrees_per_hour", 0),
                            model_data.get("sample_count", 0),
                        )
                    else:
                        # Legacy: already a model object
                        self.heat_models[room_name] = model_data
                        _LOGGER.debug("Loaded learning data for room: %s", room_name)
        except Exception as err:
            _LOGGER.error("Failed to load learning data: %s", err)

    async def async_save_learning_data(self) -> None:
        """Save learning data to storage."""
        _LOGGER.debug("Saving learning data for TaDIY Hub")

        try:
            # Convert HeatUpModel objects to dicts for serialization
            serializable_data = {}
            for room_name, model in self.heat_models.items():
                if hasattr(model, "to_dict"):
                    serializable_data[room_name] = model.to_dict()
                    _LOGGER.debug(
                        "Saving learning data for room %s: %.2f°C/h (%d samples)",
                        room_name,
                        model.degrees_per_hour,
                        model.sample_count,
                    )
                else:
                    # Fallback: already a dict
                    serializable_data[room_name] = model

            await self.learning_store.async_save(serializable_data)
            _LOGGER.info("Learning data saved successfully")
        except Exception as err:
            _LOGGER.error("Failed to save learning data: %s", err)

    def get_hub_mode(self) -> str:
        """Get current hub mode."""
        # Do not poll hass.states via _update_hub_mode() here:
        # TaDIYHubCoordinator is the single source of truth for hub_mode.
        return self.hub_mode

    def set_hub_mode(self, mode: str) -> None:
        """Set hub mode and clear all room overrides."""
        if mode in self.custom_modes:
            old_mode = self.hub_mode
            self.hub_mode = mode
            self._hub_mode_set_at = dt_util.utcnow()
            if mode == HUB_MODE_HOMEOFFICE:
                self._homeoffice_started_date = dt_util.now().date()
                self._homeoffice_started_time = dt_util.now()
            else:
                self._homeoffice_started_date = None
                self._homeoffice_started_time = None
            if mode != HUB_MODE_HOLIDAY:
                self._holiday_until = None
            if isinstance(self.data, dict):
                self.data["hub_mode"] = mode
                self.data["holiday_until"] = (
                    self._holiday_until.isoformat() if self._holiday_until else None
                )
            if hasattr(self, "dynamic_manager"):
                self.dynamic_manager.config = self._build_dynamic_config()
            self.async_update_listeners()
            _LOGGER.debug("Hub mode set to: %s", mode)

            # Clear all room overrides on mode change
            if old_mode != mode:
                self.mode_changed_at = self._hub_mode_set_at
                self._clear_all_room_overrides()
        else:
            _LOGGER.warning(
                "Invalid hub mode: %s (available: %s)", mode, self.custom_modes
            )

    async def async_set_holiday(
        self,
        enabled: bool = True,
        days: int = 1,
        until_date: date | None = None,
    ) -> None:
        """Enable holiday mode (weekend schedule) for 1..N days or disable it."""
        if not enabled:
            self._holiday_until = None
            if self.hub_mode == HUB_MODE_HOLIDAY:
                self.set_hub_mode(HUB_MODE_NORMAL)
            if isinstance(self.data, dict):
                self.data["holiday_until"] = None
                self.data["holiday_days_remaining"] = 0
            await self.async_save_schedules(raise_on_error=True)
            self.async_update_listeners()
            return

        target_until = (
            until_date
            if until_date is not None
            else (dt_util.now().date() + timedelta(days=max(1, int(days)) - 1))
        )
        self._holiday_until = target_until
        self.set_hub_mode(HUB_MODE_HOLIDAY)
        if isinstance(self.data, dict):
            self.data["holiday_until"] = target_until.isoformat()
            self.data["holiday_days_remaining"] = max(
                0, (target_until - dt_util.now().date()).days + 1
            )
        await self.async_save_schedules(raise_on_error=True)
        self.async_update_listeners()
        _LOGGER.info(
            "TaDIY: Holiday mode enabled until %s",
            target_until.isoformat(),
        )

    async def async_set_homeoffice_tomorrow(self, enabled: bool = True) -> None:
        """Schedule or cancel single-day homeoffice for tomorrow."""
        self._homeoffice_tomorrow = bool(enabled)
        self._homeoffice_tomorrow_set_date = dt_util.now().date() if enabled else None
        if isinstance(self.data, dict):
            self.data["homeoffice_tomorrow"] = self._homeoffice_tomorrow
        await self.async_save_schedules(raise_on_error=True)
        self.async_update_listeners()
        _LOGGER.info(
            "TaDIY: Scheduled Homeoffice for tomorrow set to: %s",
            self._homeoffice_tomorrow,
        )

    async def async_set_global_offset(
        self,
        offset: float,
        mode: str | None = None,
        duration_hours: float | None = None,
    ) -> None:
        """Set or reset global quick offset (±X°C) across all rooms."""
        new_mode = mode or self.global_offset_mode
        duration = (
            float(duration_hours)
            if duration_hours is not None
            else self.global_offset_duration_hours
        )
        value = round(float(offset), 1)
        if new_mode not in ("duration", "next_block"):
            raise ValueError("Invalid global offset mode")
        if not math.isfinite(value) or not math.isfinite(duration) or duration <= 0:
            raise ValueError("Invalid global offset or duration")
        self.global_offset_temp = value
        self._global_offset_room_until.clear()
        if mode:
            self.global_offset_mode = mode
        if duration_hours is not None:
            self.global_offset_duration_hours = float(duration_hours)

        if self.global_offset_temp == 0.0:
            self.global_offset_until = None
            _LOGGER.info("TaDIY: Global offset reset to 0.0°C across all rooms")
        else:
            if self.global_offset_mode == "duration":
                self.global_offset_until = dt_util.utcnow() + timedelta(
                    hours=self.global_offset_duration_hours
                )
            else:
                self.global_offset_until = None
            _LOGGER.info(
                "TaDIY: Global offset set to %+.1f°C (mode=%s, duration=%.1fh, until=%s)",
                self.global_offset_temp,
                self.global_offset_mode,
                self.global_offset_duration_hours,
                self.global_offset_until,
            )

        if value and self.global_offset_mode == "next_block":
            now = dt_util.now()
            for item in self.hass.data.get(DOMAIN, {}).values():
                if isinstance(item, dict) and item.get("type") == "room":
                    room = item["coordinator"]
                    friday_hour, homeoffice_hour = room.get_schedule_transition_hours()
                    next_change = room.schedule_engine.get_next_schedule_change(
                        room.room_config.name,
                        self.hub_mode,
                        now,
                        friday_weekend_start_hour=friday_hour,
                        homeoffice_end_hour=homeoffice_hour,
                    )
                    if next_change:
                        self._global_offset_room_until[room.entry_id] = dt_util.as_utc(
                            next_change[0]
                        )
            if not self._global_offset_room_until:
                self.global_offset_temp = 0.0

        await self.async_save_schedules(raise_on_error=True)
        if isinstance(self.data, dict):
            self.data["global_offset_mode"] = self.global_offset_mode
            self.data["global_offset_duration_hours"] = (
                self.global_offset_duration_hours
            )
            self.data["global_offset_temp"] = self.global_offset_temp
            self.data["global_offset_until"] = (
                self.global_offset_until.isoformat()
                if self.global_offset_until
                else None
            )

        self._notify_rooms_global_offset()
        self.async_update_listeners()

    def _notify_rooms_global_offset(self) -> None:
        """Trigger update on all room coordinators for global offset change."""
        for entry_id, entry_data in self.hass.data.get(DOMAIN, {}).items():
            if isinstance(entry_data, dict) and entry_data.get("type") == "room":
                coord = entry_data.get("coordinator")
                if coord and hasattr(coord, "async_request_refresh"):
                    self.hass.async_create_task(coord.async_request_refresh())

    def get_room_global_offset(self, entry_id: str) -> float:
        """Return the boost only while its original deadline is in the future."""
        boundary = (
            self.global_offset_until
            if self.global_offset_mode == "duration"
            else self._global_offset_room_until.get(entry_id)
        )
        return (
            self.global_offset_temp if boundary and boundary > dt_util.utcnow() else 0.0
        )

    def is_any_window_open(self) -> bool:
        """Return True if any room in the house has an open window."""
        from . import DOMAIN

        for entry_id, entry_data in self.hass.data.get(DOMAIN, {}).items():
            if isinstance(entry_data, dict) and entry_data.get("type") == "room":
                coord = entry_data.get("coordinator")
                if coord and getattr(coord, "is_window_open", False):
                    return True
        return False

    def record_window_closed(self, room_name: str) -> None:
        """Record timestamp when a window transitions from open to closed."""
        self._last_window_closed_at = dt_util.utcnow()
        _LOGGER.debug("Window closed recorded for room %s", room_name)

    def is_post_window_setback_active(self) -> bool:
        """Return True while post-ventilation house-wide setback is active."""
        if not getattr(self, "window_neighbor_setback_enabled", True):
            return False
        minutes = int(
            getattr(
                self,
                "window_post_close_setback_minutes",
                DEFAULT_WINDOW_POST_CLOSE_SETBACK_MINUTES,
            )
        )
        if minutes <= 0:
            return False
        last_closed = getattr(self, "_last_window_closed_at", None)
        if last_closed is None:
            return False
        return (dt_util.utcnow() - last_closed).total_seconds() < minutes * 60

    def is_adjacent_window_open(self, adjacent_room_names: list[str]) -> bool:
        """Return True if any of the specified adjacent rooms has an open window."""
        if not adjacent_room_names:
            return False
        clean_adjacent = {name.strip().lower() for name in adjacent_room_names if name}
        from . import DOMAIN

        for entry_id, entry_data in self.hass.data.get(DOMAIN, {}).items():
            if isinstance(entry_data, dict) and entry_data.get("type") == "room":
                coord = entry_data.get("coordinator")
                if (
                    coord
                    and getattr(coord, "room_config", None)
                    and coord.room_config.name.strip().lower() in clean_adjacent
                ):
                    if getattr(coord, "is_window_open", False):
                        return True
        return False

    def _clear_all_room_overrides(self) -> None:
        """Clear overrides in all room coordinators on mode change and refresh immediately."""
        from . import DOMAIN

        count = 0
        room_count = 0
        for entry_id, entry_data in self.hass.data.get(DOMAIN, {}).items():
            if isinstance(entry_data, dict) and entry_data.get("type") == "room":
                coordinator = entry_data.get("coordinator")
                if coordinator and hasattr(coordinator, "override_manager"):
                    cleared = coordinator.override_manager.clear_all_overrides()
                    count += cleared
                    if cleared > 0:
                        self.hass.async_create_task(coordinator.async_save_overrides())
                    # Clear TRV firmware lockouts so new mode target goes through
                    if hasattr(coordinator, "trv_manager"):
                        coordinator.trv_manager.clear_all_lockouts()
                        coordinator.trv_manager._last_applied_target = None
                    # Immediately refresh so TRVs get the new mode target
                    self.hass.async_create_task(coordinator.async_request_refresh())
                    room_count += 1

        _LOGGER.info(
            "Mode change: Cleared %d override(s), refreshed %d room(s)",
            count,
            room_count,
        )

    def get_custom_modes(self) -> list[str]:
        """Get list of available custom modes."""
        return self.custom_modes

    def add_custom_mode(self, mode: str) -> bool:
        """Add a custom mode. Returns True if added, False if already exists or invalid."""
        # Check if mode name is valid
        if not mode or not mode.strip():
            _LOGGER.warning("Cannot add mode: empty name")
            return False

        mode = mode.strip().lower()

        # Check if it's a default mode
        if mode in DEFAULT_HUB_MODES:
            _LOGGER.warning("Cannot add mode: %s (is default mode)", mode)
            return False

        # Check if mode already exists
        if mode in self.custom_modes:
            _LOGGER.warning("Cannot add mode: %s (already exists)", mode)
            return False

        # Check limit
        if len(self.custom_modes) >= MAX_CUSTOM_MODES:
            _LOGGER.warning(
                "Cannot add mode: %s (limit of %d modes reached)",
                mode,
                MAX_CUSTOM_MODES,
            )
            return False

        self.custom_modes.append(mode)
        _LOGGER.info("Added custom mode: %s", mode)
        return True

    def remove_custom_mode(self, mode: str) -> bool:
        """Remove a custom mode. Returns True if removed, False if not found or is default."""
        if mode in DEFAULT_HUB_MODES:
            _LOGGER.warning("Cannot remove default mode: %s", mode)
            return False
        if mode in self.custom_modes:
            self.custom_modes.remove(mode)
            _LOGGER.info("Removed custom mode: %s", mode)
            return True
        return False

    def get_frost_protection_temp(self) -> float:
        """Get current frost protection temperature."""
        self._update_frost_protection_temp()
        return self.frost_protection_temp

    def set_frost_protection_temp(self, temp: float) -> None:
        """Set frost protection temperature."""
        if -10 <= temp <= 35:
            self.frost_protection_temp = temp
            if self.schedule_engine:
                self.schedule_engine.set_frost_protection_temp(temp)
            _LOGGER.debug("Frost protection temp set to: %.1f°C", temp)
        else:
            _LOGGER.warning("Invalid frost protection temp: %.1f°C", temp)

    def get_override_info(self, room_name: str) -> dict[str, Any]:
        """Get override information for a room."""
        return self.overrides.get(
            room_name,
            {"active": False, "until": None},
        )

    def set_override(self, room_name: str, override_data: dict[str, Any]) -> None:
        """Set override for a room."""
        self.overrides[room_name] = override_data
        _LOGGER.debug("Override set for room %s: %s", room_name, override_data)

    def clear_override(self, room_name: str) -> None:
        """Clear override for a room."""
        if room_name in self.overrides:
            del self.overrides[room_name]
            _LOGGER.debug("Override cleared for room %s", room_name)

    def get_location_state(self):
        """Get current location state."""
        return self.location_manager.get_location_state()

    def is_location_mode_enabled(self) -> bool:
        """Check if location mode is enabled."""
        return self.location_mode_enabled

    def is_away_mode_active(self) -> bool:
        """Check if away mode is active (nobody home)."""
        if not self.location_mode_enabled:
            return False
        return self.location_manager.is_away_mode_active()

    def should_reduce_heating_for_away(self) -> bool:
        """Check if heating should be reduced due to away mode."""
        if not self.location_mode_enabled:
            return False
        return self.location_manager.should_reduce_heating()

    async def async_load_location_data(self) -> None:
        """Load persisted location override state."""
        try:
            data = await self.location_store.async_load()
            if data and self.location_manager:
                self.location_manager.restore_from_dict(data)
                _LOGGER.debug("Location state restored: %s", data)
        except Exception as err:
            _LOGGER.warning("Failed to load location state: %s", err)

    async def async_save_location_data(self, *, raise_on_error: bool = False) -> None:
        """Persist location override state."""
        try:
            if self.location_manager:
                await self.location_store.async_save(self.location_manager.to_dict())
        except Exception as err:
            _LOGGER.warning("Failed to save location state: %s", err)
            if raise_on_error:
                raise

    async def async_set_location_override(
        self, override: bool | None, immediate: bool = True
    ) -> None:
        """Set manual location override and refresh all rooms."""
        self.location_manager.set_manual_override(override, immediate=immediate)
        await self.async_save_location_data(raise_on_error=True)
        self.async_update_listeners()

        from .const import DOMAIN

        for entry_id, entry_data in self.hass.data.get(DOMAIN, {}).items():
            if isinstance(entry_data, dict) and entry_data.get("type") == "room":
                coord = entry_data.get("coordinator")
                if coord:
                    if hasattr(coord, "trv_manager"):
                        coord.trv_manager._last_applied_target = None
                    self.hass.async_create_task(coord.async_request_refresh())

    def register_heat_model(self, room_name: str, model: Any) -> None:
        """Register a heat model for a room."""
        self.heat_models[room_name] = model
        _LOGGER.debug("Heat model registered for room: %s", room_name)

    def get_heat_model(self, room_name: str) -> Any | None:
        """Get heat model for a room."""
        return self.heat_models.get(room_name)

    async def _update_weather_forecast(self) -> None:
        """Update weather forecast if interval has passed."""
        if not self.weather_predictor:
            return

        now = dt_util.utcnow()
        if (
            self._last_weather_update is None
            or (now - self._last_weather_update) >= self._weather_update_interval
        ):
            success = await self.weather_predictor.async_update_forecast()
            if success:
                self._last_weather_update = now
                _LOGGER.debug("Weather forecast updated successfully")

    async def async_refresh_weather_forecast(self) -> bool:
        """Manually refresh weather forecast (for service call)."""
        if not self.weather_predictor:
            _LOGGER.warning("No weather entity configured for weather prediction")
            return False

        success = await self.weather_predictor.async_update_forecast()
        if success:
            self._last_weather_update = dt_util.utcnow()
            _LOGGER.info("Weather forecast manually refreshed")
        return success

    def get_weather_adjustment(self, outdoor_temp: float) -> float:
        """
        Get weather-based temperature adjustment.

        Args:
            outdoor_temp: Current outdoor temperature in °C

        Returns:
            Temperature adjustment in °C (positive = increase target, negative = decrease)
        """
        if not self.weather_predictor:
            return 0.0

        prediction = self.weather_predictor.predict_heating_adjustment(outdoor_temp)
        return prediction.adjustment_celsius

    def get_weather_prediction_status(self) -> dict[str, Any]:
        """Get current weather prediction status for sensors."""
        if not self.weather_predictor:
            return {
                "available": False,
                "event": "unknown",
                "adjustment": 0.0,
                "recommendation": "maintain",
            }

        # Get outdoor temp from cached data if available
        outdoor_temp = 10.0  # Default fallback
        weather_state = self.hass.states.get(self.weather_predictor.weather_entity_id)
        if weather_state:
            try:
                outdoor_temp = float(weather_state.attributes.get("temperature", 10.0))
            except (ValueError, TypeError):
                pass

        prediction = self.weather_predictor.predict_heating_adjustment(outdoor_temp)
        summary = self.weather_predictor.get_forecast_summary()

        return {
            "available": summary.get("available", False),
            "event": prediction.predicted_event,
            "adjustment": prediction.adjustment_celsius,
            "recommendation": prediction.recommendation,
            "temperature_change": prediction.temperature_change,
            "event_time": prediction.event_time.isoformat()
            if prediction.event_time
            else None,
            "trend": summary.get("trend", "stable"),
            "forecast_points": summary.get("forecast_points", 0),
        }


class TaDIYRoomCoordinator(DataUpdateCoordinator):
    """Room Coordinator for individual room management."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        room_data: dict[str, Any],
        hub_coordinator: TaDIYHubCoordinator | None = None,
    ) -> None:
        """Initialize Room Coordinator."""
        self.entry_id = entry_id
        self.hass = hass
        self._hub_coordinator = hub_coordinator
        self._raw_config_data = dict(room_data)

        # Transform config flow data to RoomConfig format
        room_config_data = self._transform_config_data(room_data)
        self.room_config = RoomConfig.from_dict(room_config_data)

        # Window detector for timeout calculations
        self.window_detector = WindowDetector(
            open_timeout_seconds=self.room_config.window_open_timeout,
            close_timeout_seconds=self.room_config.window_close_timeout,
        )

        # Initialize Logger (pass self so it can dynamically access hub config)
        self._logger = TaDIYLogger(self)

        self.current_room_data: RoomData | None = None
        self._last_decision_key: tuple[Any, ...] | None = None
        self._last_decision_time: datetime | None = None
        self._was_window_open: bool = False
        self._post_window_setback: bool = False
        self._heat_model = HeatUpModel(room_name=self.room_config.name)
        self._heat_model.set_debug_callback(self._debug_callback)
        self.early_start_calculator = EarlyStartCalculator(
            self._heat_model, debug_callback=self._debug_callback
        )
        if self.hub_coordinator:
            self.hub_coordinator.register_heat_model(
                self.room_config.name, self._heat_model
            )
        self.heat_model_store = Store(
            hass,
            STORAGE_VERSION,
            f"tadiy_heat_model_{entry_id}",
        )

        # Thermal Mass Model for cooling rate learning
        from .core.thermal_mass import ThermalMassModel

        self._thermal_mass_model = ThermalMassModel(room_name=self.room_config.name)
        self.thermal_mass_store = Store(
            hass,
            STORAGE_VERSION,
            f"tadiy_thermal_mass_{entry_id}",
        )

        # PID Auto-Tuner
        from .core.pid_tuning import PIDAutoTuner

        self.pid_autotuner = PIDAutoTuner(room_name=self.room_config.name)

        self.schedule_engine = ScheduleEngine(debug_callback=self._debug_callback)
        self.schedule_update_lock = asyncio.Lock()
        self.schedule_store = Store(
            hass,
            STORAGE_VERSION_SCHEDULES,
            STORAGE_KEY_SCHEDULES + "_" + entry_id,
        )
        self._boosts: dict[str, Any] = {}
        self._update_count = 0  # Track updates to suppress initial warnings

        # TRV Calibration Manager
        from .core.calibration import CalibrationManager

        self.calibration_manager = CalibrationManager(
            debug_callback=self._debug_callback
        )
        self.calibration_store = Store(
            hass,
            STORAGE_VERSION,
            f"tadiy_calibrations_{entry_id}",
        )

        # Overshoot Learning Manager
        from .core.overshoot import OvershootManager

        self.overshoot_manager = OvershootManager(debug_fn=self._debug_callback)
        self.overshoot_store = Store(
            hass,
            STORAGE_VERSION,
            f"tadiy_overshoot_{entry_id}",
        )

        # Override Manager
        self.override_manager = OverrideManager(debug_callback=self._debug_callback)
        self.override_store = Store(
            hass,
            STORAGE_VERSION,
            f"tadiy_overrides_{entry_id}",
        )

        # Safety Manager
        from .core.safety import SafetyManager

        self.safety_manager = SafetyManager(
            room_name=self.room_config.name,
            debug_callback=self._debug_callback,
        )
        self._last_problem_active: bool = False

        # Valve Protection Manager
        from .core.valve_protection import ValveProtectionManager

        self.valve_protection = ValveProtectionManager(
            room_name=self.room_config.name,
            debug_callback=self._debug_callback,
        )
        self.valve_protection_store = Store(
            hass,
            STORAGE_VERSION,
            f"tadiy_valve_protection_{entry_id}",
        )

        # Heating statistics store (daily/weekly/monthly heating time)
        self.heating_stats_store = Store(
            hass,
            STORAGE_VERSION,
            f"tadiy_heating_stats_{entry_id}",
        )
        self.heating_stats: dict[str, Any] = {}

        self.savings_stats_store = Store(
            hass,
            STORAGE_VERSION,
            f"tadiy_savings_stats_{entry_id}",
        )
        self.savings_stats: dict[str, Any] = {}

        self.sensor_manager = SensorManager(self)
        self.trv_manager = TrvManager(self)
        self.orchestrator = RoomOrchestrator(self)
        # self._logger is already initialized at the start of __init__
        self._state_listeners = []
        self._last_trv_targets: dict[str, float] = {}

        # Firmware revert tracking per TRV
        self._firmware_revert_counts: dict[str, int] = {}
        self._firmware_revert_lockout_until: dict[str, datetime] = {}
        self._last_hub_mode: str | None = None

        # Command and Remember: Store the last target TaDIY commanded
        self._commanded_target: float | None = None
        self._commanded_hvac_mode: str = "heat"
        self._manual_room_off: bool = False
        self.manual_hold_target: float | None = None
        self._next_calibration_checkpoint: datetime | None = None

        # Change detection: skip heavy work when nothing changed
        self._last_final_target: float | None = None
        self._last_enforce: bool = False

        # Cached outdoor temperature for heating curve
        self._cached_outdoor_temp: float | None = None

        # Schedule block change tracking for bounce prevention
        self._last_scheduled_target: float | None = None
        self._schedule_change_at: datetime | None = None

        # Global quick offset state for this room
        self._neighbor_window_open: bool = False
        self._house_window_open: bool = False

        # Heating Controller with Hysteresis and optional PID
        # Fehlerursache: __init__ las use_pid_control und hysteresis direkt aus rohem
        # room_data statt aus self.room_config, sodass Hub-default_trv_mode ("sonoff_pid")
        # und Hub-Hysterese nie an Räume vererbt wurden.
        hysteresis = max(0.3, self.room_config.hysteresis)
        use_pid = self.room_config.use_pid_control

        if use_pid:
            pid_config = PIDConfig(
                kp=self.room_config.pid_kp,
                ki=self.room_config.pid_ki,
                kd=self.room_config.pid_kd,
            )
            self.heating_controller = PIDHeatingController(
                pid_config, debug_fn=self._debug_callback
            )
            self.heating_controller.set_hysteresis(hysteresis)
            _LOGGER.info(
                "Initialized PID controller for room %s (Kp=%.2f, Ki=%.3f, Kd=%.2f, hysteresis=%.2f°C)",
                self.room_config.name,
                pid_config.kp,
                pid_config.ki,
                pid_config.kd,
                hysteresis,
            )
        else:
            self.heating_controller = HeatingController(
                hysteresis=hysteresis, debug_fn=self._debug_callback
            )
            _LOGGER.debug(
                "Initialized basic controller for room %s (hysteresis=%.2f°C)",
                self.room_config.name,
                hysteresis,
            )

        # Heating Curve (optional weather compensation - Hub setting or Room fallback)
        hub_settings = (
            self.hub_coordinator.global_settings if self.hub_coordinator else {}
        )
        use_curve = room_data.get(
            CONF_USE_HEATING_CURVE,
            hub_settings.get(CONF_USE_HEATING_CURVE, DEFAULT_USE_HEATING_CURVE),
        )
        if use_curve:
            curve_config = HeatingCurveConfig(
                curve_slope=room_data.get(
                    CONF_HEATING_CURVE_SLOPE,
                    hub_settings.get(
                        CONF_HEATING_CURVE_SLOPE, DEFAULT_HEATING_CURVE_SLOPE
                    ),
                ),
            )
            self.heating_curve = HeatingCurve(curve_config)
            _LOGGER.info(
                "Initialized heating curve for room %s (slope=%.2f)",
                self.room_config.name,
                curve_config.curve_slope,
            )
        else:
            self.heating_curve = None

        # Feature Settings Store
        self.feature_store = Store(
            hass,
            STORAGE_VERSION,
            f"tadiy_features_{entry_id}",
        )

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN + "_room_" + self.room_config.name,
            update_interval=timedelta(seconds=ROOM_UPDATE_INTERVAL),
        )

        # Register with room coupling manager (Phase 3.2)
        if (
            self.hub_coordinator
            and self.room_config.use_room_coupling
            and self.room_config.adjacent_rooms
        ):
            self.hub_coordinator.room_coupling_manager.register_room(
                room_name=self.room_config.name,
                adjacent_rooms=self.room_config.adjacent_rooms,
                coupling_strength=self.room_config.coupling_strength,
            )

    @property
    def is_window_open(self) -> bool:
        """Return True if window is currently evaluated as open in this room."""
        # Fehleranalyse: AttributeError 'WindowDetector' object has no attribute 'is_open'
        # Zentrale Property zur robusten Abfrage des Fensterzustands ohne direkte Attributannahmen.
        if (
            hasattr(self, "current_room_data")
            and self.current_room_data
            and hasattr(self.current_room_data, "window_state")
        ):
            return bool(getattr(self.current_room_data.window_state, "is_open", False))
        if hasattr(self, "window_detector") and self.window_detector:
            return bool(getattr(self.window_detector, "is_open", False))
        return False

    @property
    def hub_coordinator(self) -> TaDIYHubCoordinator | None:
        """Get the active hub coordinator dynamically from hass data."""
        if hasattr(self, "hass") and DOMAIN in self.hass.data:
            return self.hass.data[DOMAIN].get("hub_coordinator")
        return getattr(self, "_hub_coordinator", None)

    @hub_coordinator.setter
    def hub_coordinator(self, value: TaDIYHubCoordinator | None) -> None:
        """Set the hub coordinator reference."""
        # Fehleranalyse: AttributeError 'property hub_coordinator has no setter' bei Setup/Reload
        self._hub_coordinator = value

    def debug(self, category: str, message: str, *args: Any) -> None:
        """Log debug message if category enabled."""
        self._logger.debug(category, message, *args)

    def _debug_callback(self, category: str, message: str, args: tuple) -> None:
        """Callback for debug logging from sub-components."""
        self._logger.debug(category, message, *args)

    def notify_user_interaction(self) -> None:
        """Notify orchestrator of user interactive change."""
        self.orchestrator.notify_user_interaction()

    def _transform_config_data(self, room_data: dict[str, Any]) -> dict[str, Any]:
        """Transform config flow data to RoomConfig expected format."""
        hub_settings = (
            self.hub_coordinator.global_settings if self.hub_coordinator else {}
        )
        default_open_timeout = hub_settings.get(
            CONF_GLOBAL_WINDOW_OPEN_TIMEOUT, DEFAULT_WINDOW_OPEN_TIMEOUT
        )
        default_close_timeout = hub_settings.get(
            CONF_GLOBAL_WINDOW_CLOSE_TIMEOUT, DEFAULT_WINDOW_CLOSE_TIMEOUT
        )
        hub_trv_mode = hub_settings.get(CONF_DEFAULT_TRV_MODE, DEFAULT_TRV_MODE)
        default_pid = hub_trv_mode == "sonoff_pid"
        default_hvac_off = hub_trv_mode == "moes_hvac"
        return {
            "name": room_data.get(CONF_ROOM_NAME, "Unknown"),
            "trv_entity_ids": room_data.get(CONF_TRV_ENTITIES, []),
            "main_temp_sensor_id": room_data.get(CONF_MAIN_TEMP_SENSOR, ""),
            "humidity_sensor_id": room_data.get(CONF_HUMIDITY_SENSOR, ""),
            "window_sensor_ids": room_data.get(CONF_WINDOW_SENSORS, []),
            "outdoor_sensor_id": room_data.get(CONF_OUTDOOR_SENSOR, ""),
            "weather_entity_id": room_data.get(CONF_WEATHER_ENTITY, ""),
            "window_open_timeout": room_data.get(
                "window_open_timeout", default_open_timeout
            ),
            "window_close_timeout": room_data.get(
                "window_close_timeout", default_close_timeout
            ),
            "dont_heat_below_outdoor": (
                room_data["dont_heat_below_outdoor"]
                if room_data.get("dont_heat_below_outdoor") is not None
                else hub_settings.get(
                    CONF_DONT_HEAT_BELOW_OUTDOOR,
                    hub_settings.get(
                        CONF_GLOBAL_DONT_HEAT_BELOW, DEFAULT_DONT_HEAT_BELOW
                    ),
                )
            ),
            "use_early_start": room_data.get(
                "use_early_start",
                hub_settings.get(CONF_GLOBAL_USE_EARLY_START, DEFAULT_USE_EARLY_START),
            ),
            "learn_heating_rate": room_data.get(
                "learn_heating_rate",
                hub_settings.get(
                    CONF_GLOBAL_LEARN_HEATING_RATE, DEFAULT_LEARN_HEATING_RATE
                ),
            ),
            "early_start_offset": room_data.get("early_start_offset"),  # None = use hub
            "early_start_max": room_data.get("early_start_max"),  # None = use hub
            "override_timeout": room_data.get("override_timeout"),  # None = use hub
            "hysteresis": (
                room_data[CONF_HYSTERESIS]
                if room_data.get(CONF_HYSTERESIS) is not None
                else hub_settings.get(CONF_HYSTERESIS, DEFAULT_HYSTERESIS)
            ),
            "target_temp_step": (
                room_data[CONF_TARGET_TEMP_STEP]
                if room_data.get(CONF_TARGET_TEMP_STEP) is not None
                else hub_settings.get(CONF_TARGET_TEMP_STEP, DEFAULT_TARGET_TEMP_STEP)
            ),
            "use_pid_control": (
                room_data[CONF_USE_PID_CONTROL]
                if room_data.get(CONF_USE_PID_CONTROL) is not None
                else default_pid
            ),
            "pid_kp": room_data.get(CONF_PID_KP, DEFAULT_PID_KP),
            "pid_ki": room_data.get(CONF_PID_KI, DEFAULT_PID_KI),
            "pid_kd": room_data.get(CONF_PID_KD, DEFAULT_PID_KD),
            "use_heating_curve": room_data.get(
                CONF_USE_HEATING_CURVE,
                hub_settings.get(CONF_USE_HEATING_CURVE, DEFAULT_USE_HEATING_CURVE),
            ),
            "heating_curve_slope": room_data.get(
                CONF_HEATING_CURVE_SLOPE,
                hub_settings.get(CONF_HEATING_CURVE_SLOPE, DEFAULT_HEATING_CURVE_SLOPE),
            ),
            "use_humidity_compensation": room_data.get(
                "use_humidity_compensation", False
            ),
            "use_hvac_off_for_low_temp": (
                room_data[CONF_USE_HVAC_OFF_FOR_LOW_TEMP]
                if room_data.get(CONF_USE_HVAC_OFF_FOR_LOW_TEMP) is not None
                else default_hvac_off
            ),
            "trv_hvac_modes": room_data.get(CONF_TRV_HVAC_MODES, None),
            "use_weather_prediction": room_data.get(
                CONF_USE_WEATHER_PREDICTION,
                hub_settings.get(
                    CONF_USE_WEATHER_PREDICTION, DEFAULT_USE_WEATHER_PREDICTION
                ),
            ),
            "use_room_coupling": room_data.get(
                CONF_USE_ROOM_COUPLING, DEFAULT_USE_ROOM_COUPLING
            ),
            "adjacent_rooms": room_data.get(CONF_ADJACENT_ROOMS, []),
            "coupling_strength": (
                room_data[CONF_COUPLING_STRENGTH]
                if room_data.get(CONF_COUPLING_STRENGTH) is not None
                else hub_settings.get(CONF_COUPLING_STRENGTH, DEFAULT_COUPLING_STRENGTH)
            ),
            "away_temperature": (
                room_data[CONF_AWAY_TEMPERATURE]
                if room_data.get(CONF_AWAY_TEMPERATURE) is not None
                else hub_settings.get(CONF_AWAY_TEMPERATURE, DEFAULT_AWAY_TEMPERATURE)
            ),
            "trv_min_temp": (
                room_data[CONF_TRV_MIN_TEMP]
                if room_data.get(CONF_TRV_MIN_TEMP) is not None
                else hub_settings.get(CONF_DEFAULT_TRV_MIN_TEMP, DEFAULT_TRV_MIN_TEMP)
            ),
            "trv_max_temp": (
                room_data[CONF_TRV_MAX_TEMP]
                if room_data.get(CONF_TRV_MAX_TEMP) is not None
                else hub_settings.get(CONF_DEFAULT_TRV_MAX_TEMP, DEFAULT_TRV_MAX_TEMP)
            ),
            "disable_valve_protection": (
                room_data[CONF_DISABLE_VALVE_PROTECTION]
                if room_data.get(CONF_DISABLE_VALVE_PROTECTION) is not None
                else hub_settings.get(CONF_DEFAULT_DISABLE_VALVE_PROTECTION, False)
            ),
        }

    async def async_load_schedules(self) -> None:
        """Load room schedules from storage."""
        data = await self.schedule_store.async_load()
        if not data:
            _LOGGER.info(
                "No schedule data found for room: %s - creating default schedule",
                self.room_config.name,
            )
            # Create default schedule so heating works out of the box
            await self._create_default_schedule()
            return

        try:
            from .core.schedule_model import RoomSchedule

            room_schedule = RoomSchedule.from_dict(data)
            self.schedule_engine.update_room_schedule(
                self.room_config.name, room_schedule
            )
            _LOGGER.debug("Loaded schedule for room: %s", self.room_config.name)
        except (ValueError, KeyError) as err:
            _LOGGER.warning(
                "Failed to load schedule for %s: %s - creating default schedule",
                self.room_config.name,
                err,
            )
            await self._create_default_schedule()

    async def _create_default_schedule(self) -> None:
        """Create and save a default schedule for the room."""
        from datetime import time

        from .core.schedule_model import DaySchedule, RoomSchedule, ScheduleBlock

        # Default weekday schedule: 00:00-06:00 at 18°C, 06:00-22:00 at 21°C, 22:00-24:00 at 18°C
        weekday_blocks = [
            ScheduleBlock(start_time=time(0, 0), temperature=18.0),
            ScheduleBlock(start_time=time(6, 0), temperature=21.0),
            ScheduleBlock(start_time=time(22, 0), temperature=18.0),
        ]

        # Default weekend schedule: 00:00-08:00 at 18°C, 08:00-23:00 at 21°C, 23:00-24:00 at 18°C
        weekend_blocks = [
            ScheduleBlock(start_time=time(0, 0), temperature=18.0),
            ScheduleBlock(start_time=time(8, 0), temperature=21.0),
            ScheduleBlock(start_time=time(23, 0), temperature=18.0),
        ]

        # Default homeoffice schedule: 00:00-06:00 at 18°C, 06:00-22:00 at 21°C, 22:00-24:00 at 18°C
        homeoffice_blocks = [
            ScheduleBlock(start_time=time(0, 0), temperature=18.0),
            ScheduleBlock(start_time=time(6, 0), temperature=21.0),
            ScheduleBlock(start_time=time(22, 0), temperature=18.0),
        ]

        room_schedule = RoomSchedule(
            room_name=self.room_config.name,
            normal_weekday=DaySchedule(
                schedule_type=SCHEDULE_TYPE_WEEKDAY, blocks=weekday_blocks
            ),
            normal_weekend=DaySchedule(
                schedule_type=SCHEDULE_TYPE_WEEKEND, blocks=weekend_blocks
            ),
            homeoffice_daily=DaySchedule(
                schedule_type=SCHEDULE_TYPE_DAILY, blocks=homeoffice_blocks
            ),
        )

        self.schedule_engine.update_room_schedule(self.room_config.name, room_schedule)

        # Save the default schedule
        await self.async_save_schedules()
        _LOGGER.info(
            "Created default schedule for room: %s (weekday, weekend, homeoffice)",
            self.room_config.name,
        )

    async def async_load_calibrations(self) -> None:
        """Load TRV calibrations from storage."""
        data = await self.calibration_store.async_load()
        if not data:
            _LOGGER.info(
                "No calibration data found for room: %s (using defaults)",
                self.room_config.name,
            )
            return

        try:
            from .core.calibration import CalibrationManager

            self.calibration_manager = CalibrationManager.from_dict(
                data, debug_callback=self._debug_callback
            )
            _LOGGER.debug("Loaded calibrations for room: %s", self.room_config.name)
        except (ValueError, KeyError) as err:
            _LOGGER.warning(
                "Failed to load calibrations for %s: %s", self.room_config.name, err
            )

    async def async_save_calibrations(self) -> None:
        """Save TRV calibrations to storage."""
        try:
            data = self.calibration_manager.to_dict()
            await self.calibration_store.async_save(data)
            _LOGGER.debug("Saved calibrations for room: %s", self.room_config.name)
        except Exception as err:
            _LOGGER.error(
                "Failed to save calibrations for %s: %s", self.room_config.name, err
            )

    async def async_load_overshoot(self) -> None:
        """Load overshoot learning data from storage."""
        data = await self.overshoot_store.async_load()
        if not data:
            _LOGGER.info(
                "No overshoot data found for room: %s (using defaults)",
                self.room_config.name,
            )
            return

        try:
            self.overshoot_manager.load_from_dict(data)
            _LOGGER.debug("Loaded overshoot data for room: %s", self.room_config.name)
        except (ValueError, KeyError) as err:
            _LOGGER.warning(
                "Failed to load overshoot data for %s: %s", self.room_config.name, err
            )

    async def async_save_overshoot(self) -> None:
        """Save overshoot learning data to storage."""
        try:
            data = self.overshoot_manager.to_dict()
            await self.overshoot_store.async_save(data)
            _LOGGER.debug("Saved overshoot data for room: %s", self.room_config.name)
        except Exception as err:
            _LOGGER.error(
                "Failed to save overshoot data for %s: %s", self.room_config.name, err
            )

    async def async_load_overrides(self) -> None:
        """Load override data from storage."""
        data = await self.override_store.async_load()
        if not isinstance(data, dict) or not data:
            _LOGGER.info("No override data found for room: %s", self.room_config.name)
            return

        try:
            self._manual_room_off = data.get("manual_room_off") is True
            hold = data.get("manual_hold_target")
            if isinstance(hold, (int, float)) and MIN_TEMP <= hold <= MAX_TEMP:
                self.manual_hold_target = hold
            self.override_manager = OverrideManager.from_dict(
                {
                    key: value
                    for key, value in data.items()
                    if key not in ("manual_room_off", "manual_hold_target")
                },
                debug_callback=self._debug_callback,
            )
            hub = self.hub_coordinator
            changed_at = hub.mode_changed_at if hub else None
            if changed_at:
                for entity_id, override in list(
                    self.override_manager._overrides.items()
                ):
                    if dt_util.as_utc(override.started_at) < changed_at:
                        self.override_manager.clear_override(entity_id)
            self.override_manager.check_expired_overrides()
            _LOGGER.debug("Loaded overrides for room: %s", self.room_config.name)
        except (ValueError, KeyError) as err:
            _LOGGER.warning(
                "Failed to load overrides for %s: %s", self.room_config.name, err
            )

    async def async_save_overrides(self, *, raise_on_error: bool = False) -> None:
        """Save override data to storage."""
        try:
            data = self.override_manager.to_dict()
            data["manual_room_off"] = self._manual_room_off
            data["manual_hold_target"] = self.manual_hold_target
            await self.override_store.async_save(data)
            _LOGGER.debug("Saved overrides for room: %s", self.room_config.name)
        except Exception as err:
            _LOGGER.error(
                "Failed to save overrides for %s: %s", self.room_config.name, err
            )
            if raise_on_error:
                raise

    async def async_load_thermal_mass(self) -> None:
        """Load thermal mass model from storage."""
        data = await self.thermal_mass_store.async_load()
        if not data:
            _LOGGER.info(
                "No thermal mass data found for room: %s (using defaults)",
                self.room_config.name,
            )
            return

        try:
            from .core.thermal_mass import ThermalMassModel

            self._thermal_mass_model = ThermalMassModel.from_dict(data)
            _LOGGER.info(
                "Loaded thermal mass for room %s: cooling_rate=%.2f°C/h, confidence=%.0f%%",
                self.room_config.name,
                self._thermal_mass_model.cooling_rate,
                self._thermal_mass_model.confidence * 100,
            )
        except (ValueError, KeyError) as err:
            _LOGGER.warning(
                "Failed to load thermal mass for %s: %s", self.room_config.name, err
            )

    async def async_save_thermal_mass(self) -> None:
        """Save thermal mass model to storage."""
        try:
            data = self._thermal_mass_model.to_dict()
            await self.thermal_mass_store.async_save(data)
            _LOGGER.debug("Saved thermal mass for room: %s", self.room_config.name)
        except Exception as err:
            _LOGGER.error(
                "Failed to save thermal mass for %s: %s", self.room_config.name, err
            )

    async def async_load_heat_model(self) -> None:
        """Load heating rate model from storage."""
        data = await self.heat_model_store.async_load()
        if not data:
            _LOGGER.info(
                "No heat model data found for room: %s (using defaults)",
                self.room_config.name,
            )
            return

        try:
            self._heat_model = HeatUpModel.from_dict(data)
            self._heat_model.set_debug_callback(self._debug_callback)
            self.early_start_calculator = EarlyStartCalculator(
                self._heat_model, debug_callback=self._debug_callback
            )
            if self.hub_coordinator:
                self.hub_coordinator.register_heat_model(
                    self.room_config.name, self._heat_model
                )
            _LOGGER.info(
                "Loaded heat model for room %s: %.2f°C/h (samples=%d, confidence=%.0f%%)",
                self.room_config.name,
                self._heat_model.degrees_per_hour,
                self._heat_model.sample_count,
                self._heat_model.get_confidence() * 100,
            )
        except (ValueError, KeyError) as err:
            _LOGGER.warning(
                "Failed to load heat model for %s: %s", self.room_config.name, err
            )

    async def async_save_heat_model(self) -> None:
        """Save heating rate model to storage."""
        try:
            data = self._heat_model.to_dict()
            await self.heat_model_store.async_save(data)
            _LOGGER.debug("Saved heat model for room: %s", self.room_config.name)
        except Exception as err:
            _LOGGER.error(
                "Failed to save heat model for %s: %s", self.room_config.name, err
            )

    async def async_load_heating_stats(self) -> None:
        """Load heating statistics from storage."""
        data = await self.heating_stats_store.async_load()
        if data:
            self.heating_stats = data
            _LOGGER.debug("Loaded heating stats for room %s", self.room_config.name)
        else:
            self.heating_stats = {}
        # Only update listeners if coordinator is fully initialized
        if hasattr(self, "_listeners"):
            self.async_update_listeners()

    async def async_save_heating_stats(self) -> None:
        """Save heating statistics to storage."""
        try:
            await self.heating_stats_store.async_save(self.heating_stats)
        except Exception as err:
            _LOGGER.error(
                "Failed to save heating stats for %s: %s",
                self.room_config.name,
                err,
            )

    async def async_load_valve_protection(self) -> None:
        """Load valve protection state from storage."""
        from .core.valve_protection import ValveProtectionState

        data = await self.valve_protection_store.async_load()
        if not data:
            _LOGGER.info(
                "No valve protection data found for room: %s (using defaults)",
                self.room_config.name,
            )
            return

        try:
            self.valve_protection.state = ValveProtectionState.from_dict(data)
            self.valve_protection._compute_next_cycle()
            _LOGGER.info(
                "Loaded valve protection state for room %s: last_cycle=%s, cycling_active=%s, cycle_phase=%s",
                self.room_config.name,
                self.valve_protection.state.last_cycle,
                self.valve_protection.state.cycling_active,
                self.valve_protection.state.cycle_phase,
            )
        except (ValueError, KeyError) as err:
            _LOGGER.warning(
                "Failed to load valve protection state for %s: %s",
                self.room_config.name,
                err,
            )

    async def async_save_valve_protection(self) -> None:
        """Save valve protection state to storage."""
        try:
            data = self.valve_protection.to_dict()
            await self.valve_protection_store.async_save(data)
            _LOGGER.debug("Saved valve protection state for %s", self.room_config.name)
        except Exception as err:
            _LOGGER.warning(
                "Failed to save valve protection state for %s: %s",
                self.room_config.name,
                err,
            )

    async def async_load_savings_stats(self) -> None:
        """Load savings statistics from storage."""
        data = await self.savings_stats_store.async_load()
        if data:
            self.savings_stats = data
            _LOGGER.debug("Loaded savings stats for room %s", self.room_config.name)
        else:
            self.savings_stats = {}
        # Only update listeners if coordinator is fully initialized
        if hasattr(self, "_listeners"):
            self.async_update_listeners()

    async def async_save_savings_stats(self) -> None:
        """Save savings statistics to storage."""
        try:
            await self.savings_stats_store.async_save(self.savings_stats)
        except Exception as err:
            _LOGGER.error(
                "Failed to save savings stats for %s: %s",
                self.room_config.name,
                err,
            )

    async def async_load_feature_settings(self) -> None:
        """Load feature settings from storage."""
        data = await self.feature_store.async_load()

        if data is None:
            # First run: Use defaults from room config
            _LOGGER.info(
                "No feature settings found for room %s, using config defaults",
                self.room_config.name,
            )
            # Hysteresis is already loaded from room_data in __init__
            return

        # Load hysteresis from storage (with same guard as __init__)
        if "hysteresis" in data:
            hysteresis = max(0.3, data["hysteresis"])
            self.heating_controller.set_hysteresis(hysteresis)
            _LOGGER.debug(
                "Loaded hysteresis %.2f°C for room %s",
                hysteresis,
                self.room_config.name,
            )

        # Load PID settings from storage
        if "use_pid_control" in data:
            use_pid = data["use_pid_control"]
            if use_pid and not isinstance(
                self.heating_controller, PIDHeatingController
            ):
                # Switch to PID controller
                pid_config = PIDConfig(
                    kp=data.get("pid_kp", DEFAULT_PID_KP),
                    ki=data.get("pid_ki", DEFAULT_PID_KI),
                    kd=data.get("pid_kd", DEFAULT_PID_KD),
                )
                self.heating_controller = PIDHeatingController(
                    pid_config, debug_fn=self._debug_callback
                )
                _LOGGER.info(
                    "Switched to PID controller for room %s (Kp=%.2f, Ki=%.3f, Kd=%.2f)",
                    self.room_config.name,
                    pid_config.kp,
                    pid_config.ki,
                    pid_config.kd,
                )
            elif not use_pid and isinstance(
                self.heating_controller, PIDHeatingController
            ):
                # Switch to basic controller
                hysteresis = self.heating_controller.hysteresis
                self.heating_controller = HeatingController(
                    hysteresis=hysteresis, debug_fn=self._debug_callback
                )
                _LOGGER.info(
                    "Switched to basic controller for room %s", self.room_config.name
                )
            elif use_pid and isinstance(self.heating_controller, PIDHeatingController):
                # Update PID parameters
                self.heating_controller.config.kp = data.get("pid_kp", DEFAULT_PID_KP)
                self.heating_controller.config.ki = data.get("pid_ki", DEFAULT_PID_KI)
                self.heating_controller.config.kd = data.get("pid_kd", DEFAULT_PID_KD)
                _LOGGER.debug(
                    "Updated PID parameters for room %s (Kp=%.2f, Ki=%.3f, Kd=%.2f)",
                    self.room_config.name,
                    self.heating_controller.config.kp,
                    self.heating_controller.config.ki,
                    self.heating_controller.config.kd,
                )

        # Load heating curve settings from storage
        if "use_heating_curve" in data:
            use_curve = data["use_heating_curve"]
            if use_curve and self.heating_curve is None:
                # Enable heating curve
                curve_config = HeatingCurveConfig(
                    curve_slope=data.get(
                        "heating_curve_slope", DEFAULT_HEATING_CURVE_SLOPE
                    ),
                )
                self.heating_curve = HeatingCurve(curve_config)
                _LOGGER.info(
                    "Enabled heating curve for room %s (slope=%.2f)",
                    self.room_config.name,
                    curve_config.curve_slope,
                )
            elif not use_curve and self.heating_curve is not None:
                # Disable heating curve
                self.heating_curve = None
                _LOGGER.info(
                    "Disabled heating curve for room %s", self.room_config.name
                )
            elif use_curve and self.heating_curve is not None:
                # Update heating curve slope
                self.heating_curve.config.curve_slope = data.get(
                    "heating_curve_slope", DEFAULT_HEATING_CURVE_SLOPE
                )
                _LOGGER.debug(
                    "Updated heating curve slope for room %s (slope=%.2f)",
                    self.room_config.name,
                    self.heating_curve.config.curve_slope,
                )

        _LOGGER.info(
            "Loaded feature settings from storage for room %s", self.room_config.name
        )

    async def async_save_feature_settings(self) -> None:
        """Save feature settings to storage."""
        try:
            data = {
                "hysteresis": self.heating_controller.hysteresis,
                "use_pid_control": isinstance(
                    self.heating_controller, PIDHeatingController
                ),
            }

            # Save PID parameters if using PID controller
            if isinstance(self.heating_controller, PIDHeatingController):
                data["pid_kp"] = self.heating_controller.config.kp
                data["pid_ki"] = self.heating_controller.config.ki
                data["pid_kd"] = self.heating_controller.config.kd

            # Save heating curve settings
            data["use_heating_curve"] = self.heating_curve is not None
            if self.heating_curve is not None:
                data["heating_curve_slope"] = self.heating_curve.config.curve_slope

            await self.feature_store.async_save(data)
            _LOGGER.debug("Saved feature settings for room: %s", self.room_config.name)
        except Exception as err:
            _LOGGER.error(
                "Failed to save feature settings for %s: %s",
                self.room_config.name,
                err,
            )

    async def async_save_schedules(self) -> None:
        """Save room schedules to storage."""
        async with self.schedule_update_lock:
            try:
                if self.room_config.name in self.schedule_engine._room_schedules:
                    room_schedule = self.schedule_engine._room_schedules[
                        self.room_config.name
                    ]
                    await self.schedule_store.async_save(room_schedule.to_dict())
                    _LOGGER.debug("Saved schedule for room: %s", self.room_config.name)
            except Exception as err:
                _LOGGER.error(
                    "Failed to save schedule for %s: %s", self.room_config.name, err
                )

    def get_hub_settings(self) -> dict[str, Any]:
        """Get hub global settings."""
        if self.hub_coordinator:
            return self.hub_coordinator.global_settings
        return {}

    def get_hub_mode(self) -> str:
        """Get current hub mode."""
        if self.hub_coordinator:
            # IMPORTANT: Call get_hub_mode() to trigger _update_hub_mode()
            # which reads the current state from the Select entity
            return self.hub_coordinator.get_hub_mode()
        return "normal"

    def is_manual_room_off(self) -> bool:
        return self._manual_room_off

    def set_manual_room_off(self, enabled: bool) -> None:
        self._manual_room_off = enabled

    def get_early_start_offset(self) -> int:
        """
        Get effective early start offset (Room > Hub priority).

        Returns:
            Early start offset in minutes
        """
        # Room override has priority
        if self.room_config.early_start_offset is not None:
            return self.room_config.early_start_offset

        # Fallback to hub setting
        hub_settings = self.get_hub_settings()
        return hub_settings.get(
            CONF_GLOBAL_EARLY_START_OFFSET, DEFAULT_EARLY_START_OFFSET
        )

    def get_early_start_max(self) -> int:
        """
        Get effective early start maximum (Room > Hub priority).

        Returns:
            Early start maximum in minutes
        """
        # Room override has priority
        if self.room_config.early_start_max is not None:
            return self.room_config.early_start_max

        # Fallback to hub setting
        hub_settings = self.get_hub_settings()
        return hub_settings.get(CONF_GLOBAL_EARLY_START_MAX, DEFAULT_EARLY_START_MAX)

    def _check_cooldown_lock(
        self,
        fused_temp: float | None,
        final_target: float | None,
        hub_mode: str,
        now_local: datetime | None = None,
    ) -> str | None:
        """Return reason string if pre-setback cool-down lock should suppress heating."""
        if (
            fused_temp is None
            or final_target is None
            or hub_mode in ("manual", "off")
            or not getattr(self, "schedule_engine", None)
        ):
            return None
        # Fehlerursache: OverrideManager besitzt kein is_boost_active()/is_override_active(),
        # sondern get_active_override(), was im Cool-down-Check zum AttributeError führte.
        if (
            hasattr(self, "override_manager")
            and self.override_manager.get_active_override() is not None
        ):
            return None

        hub_settings = self.get_hub_settings()
        friday_weekend_start_hour = hub_settings.get(
            CONF_FRIDAY_WEEKEND_START_HOUR, DEFAULT_FRIDAY_WEEKEND_START_HOUR
        )
        homeoffice_end_hour = hub_settings.get(
            CONF_HOMEOFFICE_END_HOUR, DEFAULT_HOMEOFFICE_END_HOUR
        )
        next_change = self.schedule_engine.get_next_schedule_change(
            self.room_config.name,
            hub_mode,
            friday_weekend_start_hour=friday_weekend_start_hour,
            homeoffice_end_hour=homeoffice_end_hour,
        )
        from .core.control import evaluate_cooldown_lock

        return evaluate_cooldown_lock(
            fused_temp=fused_temp,
            final_target=final_target,
            next_change=next_change,
            now_local=now_local or dt_util.now(),
        )

    def get_override_timeout(self) -> str:
        """
        Get effective override timeout mode (Room > Hub priority).

        Returns:
            Override timeout mode string
        """
        # Room override has priority
        if self.room_config.override_timeout is not None:
            return self.room_config.override_timeout

        # Fallback to hub setting
        hub_settings = self.get_hub_settings()
        return hub_settings.get(
            CONF_GLOBAL_OVERRIDE_TIMEOUT, DEFAULT_GLOBAL_OVERRIDE_TIMEOUT
        )

    def get_current_temperature(self) -> float | None:
        """Get current room temperature (fused from all sensors)."""
        if hasattr(self, "current_room_data") and self.current_room_data:
            return self.current_room_data.current_temperature
        return getattr(self, "_last_fused_temp", None)

    def get_schedule_transition_hours(self) -> tuple[int, int]:
        """Return the configured Friday and Homeoffice switch times."""
        # Read friday_weekend_start_hour and homeoffice_end_hour from hub global settings
        friday_weekend_start_hour = DEFAULT_FRIDAY_WEEKEND_START_HOUR
        homeoffice_end_hour = DEFAULT_HOMEOFFICE_END_HOUR
        if self.hub_coordinator:
            friday_weekend_start_hour = self.hub_coordinator.global_settings.get(
                CONF_FRIDAY_WEEKEND_START_HOUR, DEFAULT_FRIDAY_WEEKEND_START_HOUR
            )
            homeoffice_end_hour = self.hub_coordinator.global_settings.get(
                CONF_HOMEOFFICE_END_HOUR, DEFAULT_HOMEOFFICE_END_HOUR
            )

        return friday_weekend_start_hour, homeoffice_end_hour

    def get_scheduled_target(self) -> float | None:
        """Get scheduled target temperature for this room (with optional heating curve and weather prediction)."""
        mode = self.get_hub_mode()
        self._dynamic_reason = None

        friday_weekend_start_hour, homeoffice_end_hour = (
            self.get_schedule_transition_hours()
        )

        schedule_mode = HUB_MODE_NORMAL if mode == HUB_MODE_DYNAMIC else mode
        base_target = self.schedule_engine.get_target_temperature(
            self.room_config.name,
            schedule_mode,
            friday_weekend_start_hour=friday_weekend_start_hour,
            homeoffice_end_hour=homeoffice_end_hour,
        )

        # Evaluate dynamic / night-routine mode if active on hub
        if (
            mode == HUB_MODE_DYNAMIC
            and self.hub_coordinator
            and hasattr(self.hub_coordinator, "dynamic_manager")
        ):
            raw_room_cfg = getattr(self, "_raw_config_data", None) or {}
            dyn_res = self.hub_coordinator.dynamic_manager.evaluate_room(
                self.room_config.name,
                base_target,
                activity_entities=list(
                    raw_room_cfg.get(CONF_DYNAMIC_ACTIVITY_ENTITIES, []) or []
                ),
                comfort_temp=float(raw_room_cfg.get(CONF_DYNAMIC_COMFORT_TEMP, 21.5)),
                eco_temp=float(raw_room_cfg.get(CONF_DYNAMIC_ECO_TEMP, 18.0)),
                idle_timeout_minutes=int(
                    raw_room_cfg.get(CONF_DYNAMIC_IDLE_TIMEOUT, 20)
                ),
            )
            if dyn_res.target_override is not None:
                base_target = dyn_res.target_override
                self._dynamic_reason = dyn_res.reason

        self.debug(
            "rooms", "get_scheduled_target - mode=%s, target=%s", mode, base_target
        )

        # Detect schedule block change for bounce prevention and next_block override clearing
        if base_target is not None and base_target != self._last_scheduled_target:
            if self._last_scheduled_target is not None:
                self._schedule_change_at = dt_util.utcnow()
                self.debug(
                    "rooms",
                    "Schedule block changed: %.1f -> %.1f",
                    self._last_scheduled_target,
                    base_target,
                )
                # Clear overrides that expire at the next schedule block
                for trv_id, override in list(self.override_manager._overrides.items()):
                    if override.timeout_mode in (
                        OVERRIDE_TIMEOUT_NEXT_BLOCK,
                        OVERRIDE_TIMEOUT_ALWAYS,
                    ):
                        self.override_manager.clear_override(trv_id)
                        self.debug(
                            "rooms",
                            "Cleared %s override for %s on schedule block change",
                            override.timeout_mode,
                            trv_id,
                        )
                # Force immediate application of the new scheduled target
                self.trv_manager._last_applied_target = None
            self._last_scheduled_target = base_target

        hub_settings = self.get_hub_settings()

        # Apply Early Start pre-heating if enabled
        self._early_start_target_time = None
        use_early_start = hub_settings.get(
            CONF_GLOBAL_USE_EARLY_START, self.room_config.use_early_start
        )
        if (
            base_target is not None
            and use_early_start
            and mode not in ("manual", "off")
            and hasattr(self, "early_start_calculator")
        ):
            current_temp = self.get_current_temperature()
            next_change = self.schedule_engine.get_next_schedule_change(
                self.room_config.name,
                mode,
                friday_weekend_start_hour=friday_weekend_start_hour,
                homeoffice_end_hour=homeoffice_end_hour,
            )
            if (
                next_change is not None
                and current_temp is not None
                and next_change[1] > base_target
                and current_temp < next_change[1]
            ):
                next_dt, next_temp = next_change
                now_local = dt_util.now()
                raw_start = self.early_start_calculator.calculate_start_time(
                    current_temp, next_temp, next_dt
                ) - timedelta(minutes=self.get_early_start_offset())
                earliest_allowed = next_dt - timedelta(
                    minutes=self.get_early_start_max()
                )
                effective_start = max(raw_start, earliest_allowed)
                if effective_start <= now_local < next_dt:
                    self.debug(
                        "early_start",
                        "Early start active for %s: pre-heating to %.1f°C for %s (start=%s)",
                        self.room_config.name,
                        next_temp,
                        next_dt.strftime("%H:%M"),
                        effective_start.strftime("%H:%M"),
                    )
                    self._early_start_target_time = next_dt.strftime("%H:%M")
                    base_target = next_temp

        # Apply heating curve if enabled and outdoor temp available (Hub setting takes precedence)
        use_heating_curve = hub_settings.get(
            CONF_USE_HEATING_CURVE, self.room_config.use_heating_curve
        )
        if use_heating_curve:
            slope = hub_settings.get(
                CONF_HEATING_CURVE_SLOPE, self.room_config.heating_curve_slope
            )
            if self.heating_curve is None:
                self.heating_curve = HeatingCurve(HeatingCurveConfig(curve_slope=slope))
            else:
                self.heating_curve.config.curve_slope = slope
        elif self.heating_curve is not None and not self.room_config.use_heating_curve:
            self.heating_curve = None

        if (
            base_target is not None
            and self.heating_curve is not None
            and self._cached_outdoor_temp is not None
        ):
            adjusted_target = self.heating_curve.calculate_target(
                self._cached_outdoor_temp, base_target
            )
            self.debug(
                "heating",
                "Heating curve applied: base=%.1f°C, outdoor=%.1f°C, adjusted=%.1f°C",
                base_target,
                self._cached_outdoor_temp,
                adjusted_target,
            )
            base_target = adjusted_target

        # Apply weather prediction adjustment if enabled (Phase 3.3)
        use_weather_prediction = hub_settings.get(
            CONF_USE_WEATHER_PREDICTION, self.room_config.use_weather_prediction
        )
        if (
            base_target is not None
            and use_weather_prediction
            and self.hub_coordinator
            and self._cached_outdoor_temp is not None
        ):
            weather_adjustment = self.hub_coordinator.get_weather_adjustment(
                self._cached_outdoor_temp
            )
            if abs(weather_adjustment) > 0.1:  # Only apply meaningful adjustments
                adjusted = base_target + weather_adjustment
                self.debug(
                    "heating",
                    "Weather prediction applied: base=%.1f°C, adj=%.1f°C, result=%.1f°C",
                    base_target,
                    weather_adjustment,
                    adjusted,
                )
                base_target = adjusted

        window_setback_enabled = self.hub_coordinator and getattr(
            self.hub_coordinator, "window_neighbor_setback_enabled", True
        )
        house_window_open = (
            window_setback_enabled and self.hub_coordinator.is_any_window_open()
        )

        # Apply room coupling adjustment if enabled (Phase 3.2)
        if (
            base_target is not None
            and self.room_config.use_room_coupling
            and self.hub_coordinator
            and self.room_config.adjacent_rooms
        ):
            coupling_adjustment = (
                self.hub_coordinator.room_coupling_manager.get_coupling_adjustment(
                    self.room_config.name
                )
            )
            if house_window_open:
                coupling_adjustment = min(0.0, coupling_adjustment)
            if abs(coupling_adjustment) > 0.05:  # Only apply meaningful adjustments
                adjusted = base_target + coupling_adjustment
                self.debug(
                    "heating",
                    "Room coupling applied: base=%.1f°C, adj=%.1f°C, result=%.1f°C",
                    base_target,
                    coupling_adjustment,
                    adjusted,
                )
                base_target = adjusted

        # Apply window neighbor, house-wide, and post-close setback if enabled
        self._neighbor_window_open = False
        self._house_window_open = False
        self._post_window_setback = False
        if (
            base_target is not None
            and self.hub_coordinator
            and window_setback_enabled
            and not self.is_window_open
        ):
            neighbor_open = False
            if self.room_config.adjacent_rooms:
                neighbor_open = self.hub_coordinator.is_adjacent_window_open(
                    self.room_config.adjacent_rooms
                )
                if neighbor_open:
                    self._neighbor_window_open = True
                    delta = getattr(
                        self.hub_coordinator, "window_neighbor_setback_delta", 1.5
                    )
                    min_limit = getattr(
                        self.room_config,
                        "min_temp",
                        getattr(self.room_config, "trv_min_temp", MIN_TEMP),
                    )
                    adjusted = min(base_target, max(min_limit, base_target - delta))
                    self.debug(
                        "rooms",
                        "Neighbor window open: reducing target by %.1f°C (base=%.1f°C -> %.1f°C)",
                        delta,
                        base_target,
                        adjusted,
                    )
                    base_target = adjusted

            if not neighbor_open and house_window_open:
                self._house_window_open = True
                delta = getattr(self.hub_coordinator, "window_house_setback_delta", 1.0)
                min_limit = getattr(
                    self.room_config,
                    "min_temp",
                    getattr(self.room_config, "trv_min_temp", MIN_TEMP),
                )
                adjusted = min(base_target, max(min_limit, base_target - delta))
                self.debug(
                    "rooms",
                    "House-wide window open: reducing target by %.1f°C (base=%.1f°C -> %.1f°C)",
                    delta,
                    base_target,
                    adjusted,
                )
                base_target = adjusted
            elif (
                not neighbor_open
                and not house_window_open
                and hasattr(self.hub_coordinator, "is_post_window_setback_active")
                and self.hub_coordinator.is_post_window_setback_active()
            ):
                self._post_window_setback = True
                delta = getattr(self.hub_coordinator, "window_house_setback_delta", 1.0)
                min_limit = getattr(
                    self.room_config,
                    "min_temp",
                    getattr(self.room_config, "trv_min_temp", MIN_TEMP),
                )
                adjusted = min(base_target, max(min_limit, base_target - delta))
                self.debug(
                    "rooms",
                    "Post-window setback active: reducing target by %.1f°C (base=%.1f°C -> %.1f°C)",
                    delta,
                    base_target,
                    adjusted,
                )
                base_target = adjusted

        if base_target is not None and self.hub_coordinator:
            offset = self.hub_coordinator.get_room_global_offset(self.entry_id)
            if offset:
                base_target = max(
                    self.room_config.min_temp,
                    min(self.room_config.max_temp, base_target + offset),
                )

        if base_target is not None:
            step = self.room_config.target_temp_step
            base_target = round(round(base_target / step) * step, 1)

        return base_target

    def setup_state_listeners(self) -> None:
        """Set up state listeners for TRV entities to detect manual overrides."""
        # Remove any existing listeners
        for remove_listener in self._state_listeners:
            remove_listener()
        self._state_listeners.clear()

        # Initialize _last_trv_targets from current TRV state to prevent
        # false-positive overrides on startup (empty dict -> last_known=None)
        for trv_id in self.room_config.trv_entity_ids:
            state = self.hass.states.get(trv_id)
            if state:
                temp = state.attributes.get("temperature")
                if temp is not None:
                    try:
                        self._last_trv_targets[trv_id] = float(temp)
                    except (ValueError, TypeError):
                        pass

        # Set up listener for each TRV
        for trv_id in self.room_config.trv_entity_ids:
            remove_listener = async_track_state_change_event(
                self.hass,
                [trv_id],
                self._handle_trv_state_change,
            )
            self._state_listeners.append(remove_listener)
            _LOGGER.debug("Set up state listener for TRV: %s", trv_id)

    @callback
    def _handle_trv_state_change(self, event: Event) -> None:
        """Handle TRV state change to detect manual overrides."""
        entity_id = event.data.get("entity_id")
        new_state = event.data.get("new_state")
        old_state = event.data.get("old_state")

        if not new_state or not old_state:
            return

        # Context-based echo detection
        # If this event was caused by our own command, ignore it
        if self.trv_manager.is_own_context(event.context):
            _LOGGER.debug(
                "TRV %s: Ignoring echo of our own command (context match)", entity_id
            )
            return

        # Get temperature attribute
        new_temp_attr = new_state.attributes.get("temperature")
        old_temp_attr = old_state.attributes.get("temperature")

        if new_temp_attr is None or old_temp_attr is None:
            return

        try:
            new_temp = float(new_temp_attr)
            old_temp = float(old_temp_attr)
        except (ValueError, TypeError):
            return

        # Check if temperature actually changed
        if abs(new_temp - old_temp) < 0.1:
            return

        # Check if the new temperature matches what we last commanded (Calibrated Echo Detection)
        # This is critical because we might have sent a calibrated value (e.g. 26)
        # that differs from the schedule (e.g. 21). We shouldn't treat 26 as a manual override
        # if 26 is exactly what we asked for.
        last_commanded = self.trv_manager.get_last_commanded(entity_id)
        if last_commanded and last_commanded.get("temperature") is not None:
            last_sent_temp = last_commanded["temperature"]
            last_cmd_time = last_commanded.get("timestamp")
            matches_commanded = abs(new_temp - last_sent_temp) < 0.1
            if matches_commanded:
                _LOGGER.debug(
                    "TRV %s: State matches last commanded value (%.1f), ignoring as echo",
                    entity_id,
                    last_sent_temp,
                )
                # Update known state to prevent future false positives
                self._last_trv_targets[entity_id] = new_temp
                # TRV accepted our command — reset firmware revert counter
                if self._firmware_revert_counts.get(entity_id, 0) > 0:
                    _LOGGER.info(
                        "TRV %s: Command accepted, resetting revert counter",
                        entity_id,
                    )
                    self._firmware_revert_counts[entity_id] = 0
                    if self.trv_manager.is_locked_out(entity_id):
                        self.trv_manager.clear_lockout(entity_id)
                        self._firmware_revert_lockout_until.pop(entity_id, None)
                        _LOGGER.info(
                            "TRV %s: Firmware revert lockout cleared (accepted command)",
                            entity_id,
                        )
                return

            if self.orchestrator.is_in_grace_period():
                self._last_trv_targets[entity_id] = new_temp
                return

            # Post-command grace period: TRV firmware may revert our command
            # within seconds. During this window, ignore changes that move AWAY
            # from our commanded value - these are firmware reverts, not user input.
            if last_cmd_time is not None:
                seconds_since_cmd = (dt_util.utcnow() - last_cmd_time).total_seconds()
                # Grace period: 2x the command interval (120s default)
                # Within this window, only accept changes that are clearly
                # user-initiated (close to a round number, not min_temp/frost)
                if seconds_since_cmd < MIN_COMMAND_INTERVAL_SECONDS * 2:
                    profile = self.trv_manager.get_trv_profile(entity_id)
                    frost_temp = (
                        self.hub_coordinator.get_frost_protection_temp()
                        if self.hub_coordinator
                        else 5.0
                    )
                    # TRV firmware reverts typically go to min_temp or frost temp
                    is_likely_revert = (
                        abs(new_temp - profile.min_temp) < 1.0
                        or abs(new_temp - frost_temp) < 1.0
                        or abs(new_temp - last_sent_temp) > 5.0
                    )
                    if is_likely_revert:
                        revert_count = (
                            self._firmware_revert_counts.get(entity_id, 0) + 1
                        )
                        self._firmware_revert_counts[entity_id] = revert_count

                        if revert_count >= MAX_FIRMWARE_REVERTS:
                            _LOGGER.warning(
                                "TRV %s: Firmware revert loop detected "
                                "(%d consecutive reverts, %.1f -> %.1f). "
                                "The TRV likely has its own internal schedule "
                                "overriding TaDIY. Entering lockout for %d min "
                                "to prevent battery drain. Please disable the "
                                "TRV's internal schedule.",
                                entity_id,
                                revert_count,
                                old_temp,
                                new_temp,
                                FIRMWARE_REVERT_LOCKOUT_SECONDS // 60,
                            )
                            self.trv_manager.set_lockout(entity_id, last_sent_temp)
                            self._firmware_revert_lockout_until[entity_id] = (
                                dt_util.utcnow()
                                + timedelta(seconds=FIRMWARE_REVERT_LOCKOUT_SECONDS)
                            )
                            self._last_trv_targets[entity_id] = new_temp
                            # Do NOT reset _last_applied_target — stop the loop
                            return

                        _LOGGER.info(
                            "TRV %s: Firmware revert #%d detected (%.1f -> %.1f) "
                            "within %ds of last command (sent %.1f), "
                            "will re-send on next cycle",
                            entity_id,
                            revert_count,
                            old_temp,
                            new_temp,
                            int(seconds_since_cmd),
                            last_sent_temp,
                        )
                        self._last_trv_targets[entity_id] = new_temp
                        # Force re-send on next update cycle by resetting
                        # the trv_manager's last applied state
                        self.trv_manager._last_applied_target = None
                        return

        if self.orchestrator.is_in_grace_period():
            self._last_trv_targets[entity_id] = new_temp
            return

        # Get hub mode to determine reference value and timeout
        hub_mode = self.get_hub_mode()

        # Off mode: no overrides allowed - hub off means off
        if hub_mode == "off":
            _LOGGER.debug("TRV %s: Hub mode OFF, ignoring manual change", entity_id)
            self._last_trv_targets[entity_id] = new_temp
            return

        # Determine reference value based on mode
        if hub_mode == "manual":
            # Manual mode: reference is last commanded target
            reference_target = self._commanded_target
            override_timeout = OVERRIDE_TIMEOUT_NEVER  # Never expires in manual mode
        else:
            # Schedule mode: reference is scheduled target
            reference_target = self.get_scheduled_target()
            override_timeout = self.get_override_timeout()

        # If no reference value available, cannot create override
        if reference_target is None:
            _LOGGER.debug(
                "TRV %s: No reference temperature available for override detection",
                entity_id,
            )
            return

        # If timeout mode is "always", reject manual overrides (only in schedule mode)
        if (
            hub_mode not in ("manual", "off")
            and override_timeout == OVERRIDE_TIMEOUT_ALWAYS
        ):
            _LOGGER.info(
                "Manual override detected for %s but timeout mode is 'always', "
                "will restore scheduled temperature",
                entity_id,
            )
            # Schedule restoration in next update cycle
            return

        # A physical adjustment starts from the calibrated device setpoint.
        # Translate the change back into room degrees when that baseline is known.
        override_temp = new_temp
        if (
            last_commanded
            and last_commanded.get("temperature") is not None
            and abs(old_temp - last_commanded["temperature"]) < 0.1
            and self._commanded_target is not None
        ):
            override_temp = max(
                MIN_TEMP, min(MAX_TEMP, self._commanded_target + new_temp - old_temp)
            )
            override_temp = round(override_temp, 2)

        # Compare physical state changes in device degrees and overrides in room degrees.
        if abs(override_temp - reference_target) > 0.05 or (
            self._commanded_target is not None
            and abs(override_temp - self._commanded_target) > 0.05
        ):
            last_known = self._last_trv_targets.get(entity_id)
            if last_known is None or abs(new_temp - last_known) >= 0.1:
                # Get next schedule block time for timeout calculation (only relevant for schedule mode)
                next_block_time = None
                if hub_mode not in ("manual", "off"):
                    friday_weekend_start_hour, homeoffice_end_hour = (
                        self.get_schedule_transition_hours()
                    )
                    next_change = self.schedule_engine.get_next_schedule_change(
                        self.room_config.name,
                        hub_mode,
                        friday_weekend_start_hour=friday_weekend_start_hour,
                        homeoffice_end_hour=homeoffice_end_hour,
                    )
                    next_block_time = next_change[0] if next_change else None

                # Create override record for the triggering TRV
                _LOGGER.info(
                    "TRV %s: Creating override in %s mode (reference=%.1f, override=%.1f, timeout=%s)",
                    entity_id,
                    hub_mode,
                    reference_target,
                    override_temp,
                    override_timeout,
                )
                self.override_manager.create_override(
                    entity_id=entity_id,
                    scheduled_temp=reference_target,
                    override_temp=override_temp,
                    timeout_mode=override_timeout,
                    next_block_time=next_block_time,
                )

                # Sync override to all other TRVs in the same room
                # so they all hold the same temperature setpoint
                other_trvs = [
                    tid for tid in self.room_config.trv_entity_ids if tid != entity_id
                ]
                for other_trv in other_trvs:
                    self.override_manager.create_override(
                        entity_id=other_trv,
                        scheduled_temp=reference_target,
                        override_temp=override_temp,
                        timeout_mode=override_timeout,
                        next_block_time=next_block_time,
                    )
                    _LOGGER.debug(
                        "TRV %s: Syncing override %.1f°C from %s",
                        other_trv,
                        override_temp,
                        entity_id,
                    )

                # Save overrides to storage
                self.hass.async_create_task(self.async_save_overrides())

        # Update last known target
        self._last_trv_targets[entity_id] = new_temp

    def check_window_override(self, current_target: float) -> bool:
        """Check if window open overrides heating."""
        if (
            self.current_room_data
            and self.current_room_data.window_state.heating_should_stop
        ):
            return True
        return False

    def _check_firmware_lockout_expiry(self) -> None:
        """Check and clear expired firmware revert lockouts."""
        if not self._firmware_revert_lockout_until:
            return

        now = dt_util.utcnow()
        expired = [
            trv_id
            for trv_id, lockout_until in self._firmware_revert_lockout_until.items()
            if now >= lockout_until
        ]
        for trv_id in expired:
            del self._firmware_revert_lockout_until[trv_id]
            self._firmware_revert_counts[trv_id] = 0
            self.trv_manager.clear_lockout(trv_id)
            self.trv_manager._last_applied_target = None  # Allow retry
            _LOGGER.info(
                "TRV %s: Firmware revert lockout expired, will retry control",
                trv_id,
            )

    async def _async_update_data(self) -> RoomData:
        """Fetch and process room data using modular managers."""
        self.debug("rooms", "Starting room update cycle")

        # Check firmware revert lockout expiry
        self._check_firmware_lockout_expiry()

        # 1. Gather Sensor Data
        fused_temp = self.sensor_manager.get_fused_temperature()
        outdoor_temp = self.sensor_manager.get_outdoor_temperature()
        self._cached_outdoor_temp = outdoor_temp
        humidity = self.sensor_manager.get_humidity()

        # Update temperature-based window detection before checking window state
        self.sensor_manager.update_temp_drop_detection(
            self.sensor_manager.window_temperature
        )
        window_open = self.sensor_manager.is_window_open()

        # Update overshoot tracking with current temperature
        if hasattr(self, "overshoot_manager") and fused_temp is not None:
            new_overshoot_sample = self.overshoot_manager.update_temperature(
                self.room_config.name, fused_temp, outdoor_temp
            )
            if new_overshoot_sample:
                self.hass.async_create_task(self.async_save_overshoot())

        # 2. Get Hub and TRV states
        hub_mode = self.get_hub_mode()
        trv_state = self.trv_manager.get_current_trv_state()

        # Clear firmware lockouts on hub mode change
        if self._last_hub_mode is not None and hub_mode != self._last_hub_mode:
            if self._firmware_revert_lockout_until:
                _LOGGER.info(
                    "Hub mode changed %s -> %s, clearing firmware revert lockouts",
                    self._last_hub_mode,
                    hub_mode,
                )
                self._firmware_revert_counts.clear()
                self._firmware_revert_lockout_until.clear()
                self.trv_manager.clear_all_lockouts()
        self._last_hub_mode = hub_mode
        if hub_mode == "manual" and self.manual_hold_target is None:
            self.manual_hold_target = self._commanded_target or 20.0
            await self.async_save_overrides()
        elif hub_mode != "manual" and self.manual_hold_target is not None:
            self.manual_hold_target = None
            await self.async_save_overrides()

        # 3. Handle Window Logic
        window_state = self._calculate_window_state(window_open)
        if self._was_window_open and not window_state.is_open and self.hub_coordinator:
            self.hub_coordinator.record_window_closed(self.room_config.name)
        self._was_window_open = bool(window_state.is_open)

        # 4. Determine Target Temperature
        scheduled_target = self.get_scheduled_target()

        # Check for expired overrides first
        expired = self.override_manager.check_expired_overrides()
        if expired:
            self.debug("rooms", "Expired overrides cleared: %s", expired)
            await self.async_save_overrides()

        active_override = self.override_manager.get_active_override()
        override_target = active_override.override_temp if active_override else None

        self.debug(
            "rooms",
            "UPDATE CYCLE | mode=%s | scheduled=%.1f | override=%s | commanded=%.1f | window=%s",
            hub_mode,
            scheduled_target or 0,
            override_target,
            self._commanded_target or 0,
            window_state.is_open,
        )

        final_target, enforce_target = self.orchestrator.calculate_target_temperature(
            scheduled_target=scheduled_target,
            active_override_target=override_target,
            hub_mode=hub_mode,
            outdoor_temp=outdoor_temp,
            window_should_stop=window_state.heating_should_stop,
        )

        self.debug(
            "rooms",
            "RESULT | final_target=%s | enforce=%s",
            final_target,
            enforce_target,
        )

        # 5. Inhibit selection bounce (Grace Period)
        # If we are in grace period, we ignore the TRV's reported target and stick to what we sent
        if self.orchestrator.is_in_grace_period():
            self.debug(
                "rooms",
                "Grace Period Active: Prioritizing target %.1f over TRV %.1f",
                final_target,
                trv_state["target"],
            )
        else:
            # If TRV target changed significantly and we AREN'T enforcing a schedule,
            # we should detect this as a manual change (echo detection)
            # This is partly handled by setup_state_listeners, but we sync here too.
            pass

        # 5b. Safety checks (overheat / frost override any target)
        overheat = self.safety_manager.check_overheat(fused_temp)
        frost_emergency = self.safety_manager.check_frost(
            fused_temp, heating_active=True
        )
        if overheat:
            enforce_target = True
            final_target = self.room_config.min_temp
        if frost_emergency and not overheat:
            enforce_target = True
            final_target = max(final_target or 10.0, 10.0)

        # 5c. Valve protection cycling (configurable day/time/interval, per-room disable)
        valve_cycling_active = False
        prev_cycling_active = self.valve_protection.state.cycling_active
        prev_phase = self.valve_protection.state.cycle_phase

        # Sync schedule from hub global settings so config changes take effect live
        if self.hub_coordinator:
            from datetime import time as dt_time

            vp_day = self.hub_coordinator.global_settings.get(
                CONF_VALVE_PROTECTION_DAY, DEFAULT_VALVE_PROTECTION_DAY
            )
            vp_hour = self.hub_coordinator.global_settings.get(
                CONF_VALVE_PROTECTION_HOUR, DEFAULT_VALVE_PROTECTION_HOUR
            )
            vp_interval = self.hub_coordinator.global_settings.get(
                CONF_VALVE_PROTECTION_INTERVAL_WEEKS,
                DEFAULT_VALVE_PROTECTION_INTERVAL_WEEKS,
            )
            self.valve_protection.update_schedule(
                cycle_day=vp_day,
                cycle_time=dt_time(vp_hour, 0),
                cycle_interval_weeks=vp_interval,
            )

        # Per-room opt-out (e.g. bedroom should not cycle at night)
        room_valve_protection_disabled = (
            self.room_config.disable_valve_protection
            or window_state.heating_should_stop
            or self._manual_room_off
            or hub_mode == "off"
            or overheat
            or frost_emergency
        )

        if (
            not room_valve_protection_disabled
            and self.valve_protection.should_cycle_now()
        ):
            self.valve_protection.start_cycle()

        if (
            not room_valve_protection_disabled
            and self.valve_protection.state.cycling_active
        ):
            phase, cycle_temp = self.valve_protection.update_cycle()
            if cycle_temp is not None:
                final_target = cycle_temp
                enforce_target = True
                valve_cycling_active = True
                self.debug(
                    "rooms",
                    "Valve protection active: phase=%s, temp=%.1f",
                    phase,
                    cycle_temp,
                )

        # Save state if valve protection state changed
        if (
            self.valve_protection.state.cycling_active != prev_cycling_active
            or self.valve_protection.state.cycle_phase != prev_phase
        ):
            await self.async_save_valve_protection()

        # 6. Apply Target if needed and store commanded target
        overshoot_cutoff = None
        if enforce_target and final_target is not None:
            # Validate target within min/max range
            clamped_target = max(MIN_TEMP, min(final_target, MAX_TEMP))
            if clamped_target != final_target:
                _LOGGER.warning(
                    "TRV target temperature clamped from %.1f°C to %.1f°C (range: %.1f-%.1f°C)",
                    final_target,
                    clamped_target,
                    MIN_TEMP,
                    MAX_TEMP,
                )
                final_target = clamped_target

            recent_schedule_change = (
                self._schedule_change_at is not None
                and dt_util.utcnow() - self._schedule_change_at < timedelta(minutes=5)
            )
            if (
                self.room_config.use_hvac_off_for_low_temp
                and not valve_cycling_active
                and not recent_schedule_change
            ):
                compensated = self.overshoot_manager.get_compensated_target(
                    self.room_config.name, final_target
                )
                if compensated < final_target - 0.05:
                    overshoot_cutoff = max(
                        compensated,
                        final_target - self.heating_controller.hysteresis / 2,
                    )

            should_heat = self.orchestrator.calculate_heating_decision(
                fused_temp=fused_temp,
                target_temp=final_target,
                hvac_mode="heat",
                overshoot_cutoff=overshoot_cutoff,
            )

            # Hub mode "off" or window open timeout reached: never heat
            if hub_mode == "off" or window_state.heating_should_stop:
                should_heat = False

            # Pre-setback cool-down lock (20 min before scheduled drop)
            self._cooldown_lock_reason = None
            if should_heat and not overheat:
                cooldown_reason = self._check_cooldown_lock(
                    fused_temp, final_target, hub_mode
                )
                if cooldown_reason:
                    should_heat = False
                    self._cooldown_lock_reason = cooldown_reason

            # Fehlerursache: _last_overshoot_compensated wurde nie gesetzt, wodurch
            # Energy IQ Overshoot-Einsparungen immer 0 blieben.
            self._last_overshoot_compensated = bool(
                self._cooldown_lock_reason is not None
                or (
                    overshoot_cutoff is not None
                    and fused_temp is not None
                    and fused_temp >= overshoot_cutoff
                    and not should_heat
                )
            )

            # Safety overrides
            if overheat:
                should_heat = False
            if frost_emergency and not overheat:
                should_heat = True

            self.debug(
                "rooms",
                "Heating decision | fused=%.1f | target=%.1f | should_heat=%s%s",
                fused_temp or 0,
                final_target,
                should_heat,
                " [OVERHEAT]" if overheat else (" [FROST]" if frost_emergency else ""),
            )

            await self.trv_manager.apply_target(
                final_target,
                should_heat=should_heat,
                safety_override=(
                    overheat
                    or frost_emergency
                    or window_state.heating_should_stop
                    or self._manual_room_off
                    or hub_mode == "off"
                ),
            )
            if should_heat and (
                self._next_calibration_checkpoint is None
                or dt_util.utcnow() >= self._next_calibration_checkpoint
            ):
                self._next_calibration_checkpoint = dt_util.utcnow() + timedelta(
                    minutes=5
                )
                await self.async_save_calibrations()
            self.safety_manager.on_trv_command_sent(fused_temp)

            # Update room coupling heating status (heat transfer to neighbors)
            if self.hub_coordinator and hasattr(
                self.hub_coordinator, "room_coupling_manager"
            ):
                self.hub_coordinator.room_coupling_manager.update_room_heating_status(
                    self.room_config.name,
                    is_heating=bool(should_heat),
                    current_temp=fused_temp,
                    target_temp=final_target,
                )

            # Overshoot learning
            if not valve_cycling_active:
                if should_heat and fused_temp is not None:
                    self.overshoot_manager.start_heating_cycle(
                        self.room_config.name, fused_temp, final_target
                    )
                elif (
                    hub_mode == "off"
                    or window_state.heating_should_stop
                    or self._manual_room_off
                    or (
                        self._last_final_target is not None
                        and final_target < self._last_final_target - 0.1
                    )
                ):
                    self.overshoot_manager.end_heating_cycle(self.room_config.name)

            self._commanded_target = final_target
            self._commanded_hvac_mode = (
                "off"
                if not should_heat
                and (overheat or hub_mode == "off" or window_state.heating_should_stop)
                else "heat"
            )
            self._last_final_target = final_target
            self._last_enforce = True
            heating_active = should_heat
        else:
            self._commanded_target = trv_state["target"]
            self._last_enforce = False
            heating_active = trv_state["mode"] == "heat"

        # 6b. Safety & Heating problem detection with TRV cross-check (K-13)
        trv_current_temps: list[float] = []
        trv_target_temps: list[float] = []
        trv_modes: list[str] = []
        for trv_id in self.room_config.trv_entity_ids:
            st = self.hass.states.get(trv_id)
            if st:
                if st.attributes.get("current_temperature") is not None:
                    try:
                        trv_current_temps.append(
                            float(st.attributes["current_temperature"])
                        )
                    except (ValueError, TypeError):
                        pass
                if st.attributes.get("temperature") is not None:
                    try:
                        trv_target_temps.append(float(st.attributes["temperature"]))
                    except (ValueError, TypeError):
                        pass
                trv_modes.append(st.state)

        self.safety_manager.check_safety(
            fused_temp,
            final_target,
            heating_active,
            trv_temperatures=trv_current_temps,
            trv_targets=trv_target_temps,
            trv_modes=trv_modes,
        )
        is_problem = self.safety_manager.state.any_alert
        if is_problem and not self._last_problem_active:
            problem_type = self.safety_manager.state.active_problem_type
            problem_msg = self.safety_manager.state.active_problem_description
            self.hass.bus.async_fire(
                "tadiy_alert",
                {
                    "room": self.room_config.name,
                    "problem_type": problem_type,
                    "message": problem_msg,
                    "timestamp": dt_util.utcnow().isoformat(),
                },
            )
            try:
                from homeassistant.components import persistent_notification

                persistent_notification.async_create(
                    self.hass,
                    message=problem_msg or f"Störung in Raum {self.room_config.name}",
                    title=f"TaDIY Warnung: {self.room_config.name}",
                    notification_id=f"tadiy_alert_{self.entry_id}",
                )
            except Exception as notif_err:
                _LOGGER.warning(
                    "Could not create persistent notification: %s", notif_err
                )
        elif not is_problem and self._last_problem_active:
            try:
                from homeassistant.components import persistent_notification

                persistent_notification.async_dismiss(
                    self.hass,
                    notification_id=f"tadiy_alert_{self.entry_id}",
                )
            except Exception:
                pass
        self._last_problem_active = is_problem

        # 7. Update models (Learning)
        if fused_temp is not None:
            hub_settings = self.get_hub_settings()
            learn_heating_rate = hub_settings.get(
                CONF_GLOBAL_LEARN_HEATING_RATE, self.room_config.learn_heating_rate
            )
            # Heat-up Model Tracking (Learning heating rate)
            if heating_active and learn_heating_rate:
                prev_temp = getattr(self, "_learning_start_temp", None)
                prev_time = getattr(self, "_learning_start_time", None)
                now = dt_util.utcnow()

                if prev_temp is None or prev_time is None:
                    self._learning_start_temp = fused_temp
                    self._learning_start_time = now
                else:
                    time_delta = (now - prev_time).total_seconds() / 60.0
                    if time_delta >= 5.0:
                        temp_increase = fused_temp - prev_temp
                        if temp_increase >= 0.05 or (
                            time_delta >= 15.0 and temp_increase > 0.01
                        ):
                            try:
                                self._heat_model.update_with_measurement(
                                    temp_increase, time_delta
                                )
                                # Save heat model after update
                                self.hass.async_create_task(
                                    self.async_save_heat_model()
                                )
                                if self.hub_coordinator:
                                    self.hass.async_create_task(
                                        self.hub_coordinator.async_save_learning_data()
                                    )
                            except ValueError:
                                pass
                            # Advance measurement baseline after valid measurement
                            self._learning_start_temp = fused_temp
                            self._learning_start_time = now
                        elif temp_increase < -0.1:
                            # Temperature dropped despite heating (e.g. open door) - reset baseline
                            self._learning_start_temp = fused_temp
                            self._learning_start_time = now
            else:
                self._learning_start_temp = None
                self._learning_start_time = None

            # Thermal Mass Model Tracking (Learning cooling rate)
            self._thermal_mass_model.start_cooling_measurement(
                fused_temp, heating_active
            )
            if not heating_active:
                if self._thermal_mass_model.update_with_cooling_measurement(
                    fused_temp, outdoor_temp
                ):
                    self.hass.async_create_task(self.async_save_thermal_mass())

            self._last_fused_temp = fused_temp

        # Determine human-readable target source description
        if window_state.heating_should_stop:
            target_source = "Fenster offen / Lüftungspause"
        elif active_override:
            expiry = active_override.expires_at
            duration = (
                f"bis {dt_util.as_local(expiry):%H:%M}" if expiry else "dauerhaft"
            )
            target_source = f"Manueller Override ({active_override.override_temp:.1f}°C, {duration})"
        elif self._manual_room_off:
            target_source = "Raum manuell AUS"
        elif hub_mode == "away" or (
            self.hub_coordinator
            and self.hub_coordinator.is_away_mode_active()
            and hub_mode not in ("manual", "off")
        ):
            loc_mgr = (
                self.hub_coordinator.location_manager if self.hub_coordinator else None
            )
            phase = loc_mgr.get_away_phase() if loc_mgr else "full"
            if phase == "grace":
                rem_min = max(
                    1,
                    int((1800 - loc_mgr.get_away_duration_seconds()) / 60),
                )
                target_source = f"Abwesend: Schonfrist (noch {rem_min} Min.)"
            elif phase == "partial":
                target_source = f"Abwesend: Teilabsenkung ({final_target:.1f}°C)"
            else:
                target_source = (
                    f"Abwesend: Volle Absenkung ({final_target:.1f}°C)"
                    if final_target is not None
                    else f"Abwesend-Modus ({self.room_config.away_temperature:.1f}°C)"
                )
        elif hub_mode == "homeoffice":
            target_source = (
                f"Homeoffice ({scheduled_target:.1f}°C)"
                if scheduled_target
                else "Homeoffice"
            )
        elif hub_mode == HUB_MODE_HOLIDAY:
            target_source = (
                f"Urlaub / Frei (WE-Plan: {scheduled_target:.1f}°C)"
                if scheduled_target
                else "Urlaub / Frei (WE-Plan)"
            )
        elif hub_mode == "off":
            target_source = "System AUS (Frostschutz)"
        elif getattr(self, "_dynamic_reason", None):
            target_source = self._dynamic_reason
        elif scheduled_target is not None:
            early_time = getattr(self, "_early_start_target_time", None)
            if early_time:
                target_source = f"Vorheizen (Early Start für {early_time}: {scheduled_target:.1f}°C)"
            else:
                friday_weekend_start_hour = DEFAULT_FRIDAY_WEEKEND_START_HOUR
                if self.hub_coordinator:
                    friday_weekend_start_hour = (
                        self.hub_coordinator.global_settings.get(
                            CONF_FRIDAY_WEEKEND_START_HOUR,
                            DEFAULT_FRIDAY_WEEKEND_START_HOUR,
                        )
                    )
                now_dt = dt_util.now()
                is_friday_weekend = (
                    now_dt.weekday() == 4 and now_dt.hour >= friday_weekend_start_hour
                )
                sched_label = (
                    "Wochenende"
                    if (now_dt.weekday() >= 5 or is_friday_weekend)
                    else "Wochentag"
                )
                target_source = f"Zeitplan ({sched_label}: {scheduled_target:.1f}°C)"
        else:
            target_source = "Standard-Sollwert"

        if not active_override and hub_mode not in ("off", "manual"):
            if getattr(self, "_neighbor_window_open", False):
                target_source += " (Fenster-Absenkung Nachbar)"
            elif getattr(self, "_house_window_open", False):
                target_source += " (Fenster-Absenkung Wohnung)"
            elif getattr(self, "_post_window_setback", False):
                target_source += " (Nach-Lüften Absenkung)"

        # Determine human-readable decision reason
        if overheat:
            decision_reason = "Überhitzungsschutz aktiv (Abschaltung)"
        elif frost_emergency:
            decision_reason = "Frostschutz-Notfall aktiv"
        elif window_state.heating_should_stop:
            decision_reason = "Fenster geöffnet (Heizstopp)"
        elif hub_mode == "off":
            decision_reason = "Hub-Modus ist AUS"
        elif self._manual_room_off:
            decision_reason = "Raum manuell ausgeschaltet"
        elif valve_cycling_active:
            decision_reason = f"Ventilschutz-Zyklus aktiv ({phase})"
        elif heating_active:
            if fused_temp is not None and final_target is not None:
                if fused_temp < final_target:
                    decision_reason = f"Heizbedarf aktiv (Ist: {fused_temp:.1f}°C, Soll: {final_target:.1f}°C)"
                else:
                    decision_reason = f"Hysterese-Nachlauf aktiv (Ist: {fused_temp:.1f}°C, Soll: {final_target:.1f}°C)"
            else:
                decision_reason = "Heizbedarf aktiv"
        else:
            if getattr(self, "_cooldown_lock_reason", None):
                decision_reason = self._cooldown_lock_reason
            elif (
                fused_temp is not None
                and final_target is not None
                and overshoot_cutoff is not None
                and fused_temp >= overshoot_cutoff
            ):
                decision_reason = f"Zieltemperatur erreicht / Overshoot-Vorabschaltung (Ist: {fused_temp:.1f}°C, Soll: {final_target:.1f}°C, Vorabschaltung: {overshoot_cutoff:.1f}°C)"
            elif fused_temp is not None and final_target is not None:
                decision_reason = f"Zieltemperatur erreicht / Hysterese im Leerlauf (Ist: {fused_temp:.1f}°C, Soll: {final_target:.1f}°C)"
            else:
                decision_reason = "Leerlauf / Sollwert erreicht"

        # 8. Create RoomData using COMMANDED target (not TRV feedback)
        # Fehlerursache: decision_time wurde bei jedem ~5s-Poll neu auf dt_util.utcnow()
        # gesetzt, wodurch HA bei jedem Poll ein State-Change-Event + Recorder-DB-Write
        # erzeugte (>830.000 Writes/Woche).
        decision_key = (
            decision_reason,
            self._commanded_target,
            heating_active,
            target_source,
        )
        if self._last_decision_time is None or decision_key != self._last_decision_key:
            self._last_decision_key = decision_key
            self._last_decision_time = dt_util.utcnow()

        room_data = RoomData(
            room_name=self.room_config.name,
            current_temperature=fused_temp if fused_temp is not None else 20.0,
            main_sensor_temperature=self.sensor_manager._get_sensor_value(
                self.room_config.main_temp_sensor_id
            )
            or 0.0,
            trv_temperatures=trv_state["all_targets"],
            window_state=window_state,
            outdoor_temperature=outdoor_temp,
            target_temperature=self._commanded_target,  # Use commanded target!
            hvac_mode=self._commanded_hvac_mode
            if enforce_target
            else trv_state["mode"],
            humidity=humidity,
            heating_active=heating_active,
            heating_rate=self._heat_model.get_heating_rate(),
            heating_rate_sample_count=self._heat_model.sample_count,
            heating_rate_confidence=self._heat_model.get_confidence(),
            heating_rate_last_updated=self._heat_model.last_updated,
            override_active=active_override is not None,
            override_count=1 if active_override else 0,
            safety_problem_active=self.safety_manager.state.any_alert,
            safety_problem_type=self.safety_manager.state.active_problem_type,
            safety_problem_description=self.safety_manager.state.active_problem_description,
            safety_problem_since=self.safety_manager.state.active_problem_since,
            target_source=target_source,
            decision_reason=decision_reason,
            decision_time=self._last_decision_time,
            active_temp_sensor=self.sensor_manager.active_sensor_id,
            sensor_fallback_active=self.sensor_manager.is_fallback_active,
            frost_emergency=frost_emergency and not overheat,
        )

        # Increment update counter
        self._update_count += 1

        self.current_room_data = room_data

        # Attach safety info (not part of dataclass but accessible via coordinator)
        self._safety_alerts = self.safety_manager.get_active_alerts()

        return room_data

    def _calculate_window_state(self, window_open: bool) -> WindowState:
        """Calculate current window state."""
        hub_settings = self.get_hub_settings()
        open_timeout = hub_settings.get(
            CONF_GLOBAL_WINDOW_OPEN_TIMEOUT, self.room_config.window_open_timeout
        )
        close_timeout = hub_settings.get(
            CONF_GLOBAL_WINDOW_CLOSE_TIMEOUT, self.room_config.window_close_timeout
        )
        self.window_detector.update_timeouts(open_timeout, close_timeout)

        raw_state = WindowState(
            is_open=window_open,
            detection_method=self.sensor_manager.window_detection_method,
            reason="window_open_heating_disabled" if window_open else "window_closed",
            last_change=dt_util.utcnow(),
        )
        return self.window_detector.update(raw_state)

    async def async_shutdown(self) -> None:
        """Shutdown the coordinator and cleanup."""
        # Unregister from room coupling manager
        if self.hub_coordinator and self.room_config.use_room_coupling:
            self.hub_coordinator.room_coupling_manager.unregister_room(
                self.room_config.name
            )
            _LOGGER.debug(
                "Unregistered room %s from coupling manager", self.room_config.name
            )

        # Remove state listeners
        for remove_listener in self._state_listeners:
            remove_listener()
        self._state_listeners.clear()
