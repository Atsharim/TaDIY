"""Select platform for TaDIY integration."""

from __future__ import annotations

from datetime import date
import logging
from typing import Any

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import (
    CONF_AWAY_TEMPERATURE,
    CONF_BOILER_MIN_RUN_TIME,
    CONF_BOILER_TEMP_SENSOR,
    CONF_BOOST_DURATION,
    CONF_BOOST_TEMPERATURE,
    CONF_COUPLING_STRENGTH,
    CONF_CYCLE_LOCK_ON_SETPOINT_DROP,
    CONF_DEFAULT_DISABLE_VALVE_PROTECTION,
    CONF_DEFAULT_TRV_MAX_TEMP,
    CONF_DEFAULT_TRV_MIN_TEMP,
    CONF_DEFAULT_TRV_MODE,
    CONF_DHW_TEMP_SENSOR,
    CONF_DISABLE_VALVE_PROTECTION,
    CONF_DONT_HEAT_BELOW_OUTDOOR,
    CONF_DYNAMIC_ALARM_ENTITY,
    CONF_DYNAMIC_BED_ENTITIES,
    CONF_DYNAMIC_GUEST_ENTITIES,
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
    CONF_FROST_PROTECTION_TEMP,
    CONF_GLOBAL_DONT_HEAT_BELOW,
    CONF_GLOBAL_OFFSET_DURATION_HOURS,
    CONF_GLOBAL_OFFSET_MODE,
    CONF_GLOBAL_OFFSET_STEP,
    CONF_GLOBAL_OVERRIDE_TIMEOUT,
    CONF_HEATING_CURVE_SLOPE,
    CONF_HOMEOFFICE_END_HOUR,
    CONF_HOMEOFFICE_SINGLE_DAY,
    CONF_HYSTERESIS,
    CONF_PERSON_ENTITIES,
    CONF_TARGET_TEMP_STEP,
    CONF_TRV_MAX_TEMP,
    CONF_TRV_MIN_TEMP,
    CONF_USE_HEATING_CURVE,
    CONF_USE_HVAC_OFF_FOR_LOW_TEMP,
    CONF_USE_PID_CONTROL,
    CONF_USE_WEATHER_PREDICTION,
    CONF_VALVE_PROTECTION_DAY,
    CONF_VALVE_PROTECTION_HOUR,
    CONF_VALVE_PROTECTION_INTERVAL_WEEKS,
    CONF_WINDOW_CLOSE_TIMEOUT,
    CONF_WINDOW_HOUSE_SETBACK_DELTA,
    CONF_WINDOW_NEIGHBOR_SETBACK_DELTA,
    CONF_WINDOW_NEIGHBOR_SETBACK_ENABLED,
    CONF_WINDOW_OPEN_TIMEOUT,
    CONF_WINDOW_POST_CLOSE_SETBACK_MINUTES,
    DEFAULT_HOMEOFFICE_SINGLE_DAY,
    DOMAIN,
    ICON_MODE,
)

_LOGGER = logging.getLogger(__name__)
PARALLEL_UPDATES = 0


HUB_SELECT_TYPES: tuple[SelectEntityDescription, ...] = (
    SelectEntityDescription(
        key="hub_mode",
        name="Mode",
        icon=ICON_MODE,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up TaDIY select entities."""
    entry_data = hass.data[DOMAIN][entry.entry_id]
    coordinator = entry_data["coordinator"]
    entry_type = entry_data.get("type")

    entities: list[SelectEntity] = []

    if entry_type == "hub":
        # Hub selects
        for description in HUB_SELECT_TYPES:
            entities.append(
                TaDIYHubSelect(
                    coordinator=coordinator,
                    description=description,
                    entry_id=entry.entry_id,
                )
            )
        _LOGGER.info("Added %d hub select entities", len(entities))

    elif entry_type == "room":
        # Room doesn't have select entities currently
        _LOGGER.debug("Room entry - no select entities")
        return

    async_add_entities(entities)


class TaDIYHubSelect(CoordinatorEntity, SelectEntity):
    """Representation of a TaDIY Hub Select."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator,
        description: SelectEntityDescription,
        entry_id: str,
    ) -> None:
        """Initialize the select."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{DOMAIN}_{description.key}"
        self._attr_name = description.name

        # Device info
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry_id)},
        }

    @property
    def options(self) -> list[str]:
        """Return available options dynamically from coordinator."""
        if self.entity_description.key == "hub_mode":
            return self.coordinator.get_custom_modes()
        return []

    @property
    def current_option(self) -> str | None:
        """Return the selected option."""
        if self.entity_description.key == "hub_mode":
            return self.coordinator.get_hub_mode()
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return hub configuration options and boiler attributes."""
        if self.entity_description.key == "hub_mode":
            cfg = getattr(self.coordinator, "config_data", {})
            return {
                CONF_FROST_PROTECTION_TEMP: getattr(
                    self.coordinator, "frost_protection_temp", 7.0
                ),
                CONF_BOOST_TEMPERATURE: cfg.get(CONF_BOOST_TEMPERATURE, 24.0),
                CONF_BOOST_DURATION: cfg.get(CONF_BOOST_DURATION, 60),
                CONF_WINDOW_OPEN_TIMEOUT: cfg.get(CONF_WINDOW_OPEN_TIMEOUT, 30),
                CONF_WINDOW_CLOSE_TIMEOUT: cfg.get(CONF_WINDOW_CLOSE_TIMEOUT, 60),
                CONF_GLOBAL_OVERRIDE_TIMEOUT: cfg.get(
                    CONF_GLOBAL_OVERRIDE_TIMEOUT, 120
                ),
                CONF_DONT_HEAT_BELOW_OUTDOOR: cfg.get(
                    CONF_DONT_HEAT_BELOW_OUTDOOR, cfg.get(CONF_GLOBAL_DONT_HEAT_BELOW)
                ),
                CONF_BOILER_MIN_RUN_TIME: cfg.get(CONF_BOILER_MIN_RUN_TIME, 300),
                CONF_CYCLE_LOCK_ON_SETPOINT_DROP: cfg.get(
                    CONF_CYCLE_LOCK_ON_SETPOINT_DROP, True
                ),
                CONF_BOILER_TEMP_SENSOR: getattr(
                    self.coordinator, "boiler_temp_sensor", None
                ),
                "boiler_temperature": getattr(
                    self.coordinator, "boiler_temperature", None
                ),
                "boiler_sensor_available": getattr(
                    self.coordinator, "boiler_sensor_available", True
                ),
                "boiler_active": getattr(self.coordinator, "boiler_active", False),
                CONF_DHW_TEMP_SENSOR: getattr(
                    self.coordinator, "dhw_temp_sensor", cfg.get(CONF_DHW_TEMP_SENSOR)
                ),
                "dhw_temperature": getattr(self.coordinator, "dhw_temperature", None),
                "dhw_sensor_available": getattr(
                    self.coordinator, "dhw_sensor_available", True
                ),
                "homeoffice_tomorrow": getattr(
                    self.coordinator, "_homeoffice_tomorrow", False
                ),
                "holiday_until": (
                    self.coordinator._holiday_until.isoformat()
                    if isinstance(
                        getattr(self.coordinator, "_holiday_until", None), date
                    )
                    else None
                ),
                "holiday_days_remaining": (
                    max(
                        0,
                        (self.coordinator._holiday_until - dt_util.now().date()).days
                        + 1,
                    )
                    if isinstance(
                        getattr(self.coordinator, "_holiday_until", None), date
                    )
                    else 0
                ),
                "location_override": (
                    "auto"
                    if getattr(
                        getattr(self.coordinator, "location_manager", None),
                        "_manual_override",
                        None,
                    )
                    is None
                    else (
                        "home"
                        if self.coordinator.location_manager._manual_override
                        else "away"
                    )
                ),
                "away_phase": (
                    self.coordinator.location_manager.get_away_phase()
                    if getattr(self.coordinator, "location_manager", None)
                    else "inactive"
                ),
                CONF_PERSON_ENTITIES: getattr(
                    self.coordinator,
                    "person_entities",
                    cfg.get(CONF_PERSON_ENTITIES, []),
                ),
                CONF_WINDOW_NEIGHBOR_SETBACK_ENABLED: getattr(
                    self.coordinator, "window_neighbor_setback_enabled", True
                ),
                CONF_WINDOW_NEIGHBOR_SETBACK_DELTA: getattr(
                    self.coordinator, "window_neighbor_setback_delta", 1.5
                ),
                CONF_WINDOW_HOUSE_SETBACK_DELTA: getattr(
                    self.coordinator, "window_house_setback_delta", 1.0
                ),
                CONF_WINDOW_POST_CLOSE_SETBACK_MINUTES: getattr(
                    self.coordinator, "window_post_close_setback_minutes", 15
                ),
                CONF_GLOBAL_OFFSET_STEP: getattr(
                    self.coordinator, "global_offset_step", 1.5
                ),
                CONF_GLOBAL_OFFSET_MODE: getattr(
                    self.coordinator, "global_offset_mode", "next_block"
                ),
                CONF_GLOBAL_OFFSET_DURATION_HOURS: getattr(
                    self.coordinator, "global_offset_duration_hours", 3.0
                ),
                "global_offset_temp": getattr(
                    self.coordinator, "global_offset_temp", 0.0
                ),
                "global_offset_until": (
                    getattr(self.coordinator, "global_offset_until", None).isoformat()
                    if getattr(self.coordinator, "global_offset_until", None)
                    else None
                ),
                CONF_EARLY_START_OFFSET: cfg.get(CONF_EARLY_START_OFFSET, 15),
                CONF_EARLY_START_MAX: cfg.get(CONF_EARLY_START_MAX, 45),
                CONF_FRIDAY_WEEKEND_START_HOUR: cfg.get(
                    CONF_FRIDAY_WEEKEND_START_HOUR, 16
                ),
                CONF_HOMEOFFICE_END_HOUR: cfg.get(CONF_HOMEOFFICE_END_HOUR, 17),
                CONF_HOMEOFFICE_SINGLE_DAY: cfg.get(
                    CONF_HOMEOFFICE_SINGLE_DAY, DEFAULT_HOMEOFFICE_SINGLE_DAY
                ),
                CONF_VALVE_PROTECTION_DAY: cfg.get(CONF_VALVE_PROTECTION_DAY, 0),
                CONF_VALVE_PROTECTION_HOUR: cfg.get(CONF_VALVE_PROTECTION_HOUR, 10),
                CONF_VALVE_PROTECTION_INTERVAL_WEEKS: cfg.get(
                    CONF_VALVE_PROTECTION_INTERVAL_WEEKS, 2
                ),
                CONF_USE_HEATING_CURVE: cfg.get(CONF_USE_HEATING_CURVE, False),
                CONF_HEATING_CURVE_SLOPE: cfg.get(CONF_HEATING_CURVE_SLOPE, 0.5),
                CONF_USE_WEATHER_PREDICTION: cfg.get(CONF_USE_WEATHER_PREDICTION, True),
                CONF_AWAY_TEMPERATURE: cfg.get(CONF_AWAY_TEMPERATURE, 17.0),
                CONF_HYSTERESIS: cfg.get(CONF_HYSTERESIS, 0.4),
                "tolerance": cfg.get(CONF_HYSTERESIS, 0.4),
                CONF_TARGET_TEMP_STEP: cfg.get(CONF_TARGET_TEMP_STEP, 0.5),
                CONF_COUPLING_STRENGTH: cfg.get(CONF_COUPLING_STRENGTH, 0.5),
                CONF_TRV_MIN_TEMP: cfg.get(CONF_TRV_MIN_TEMP, 5.0),
                "default_trv_min_temp": cfg.get(
                    CONF_DEFAULT_TRV_MIN_TEMP, cfg.get(CONF_TRV_MIN_TEMP, 5.0)
                ),
                CONF_TRV_MAX_TEMP: cfg.get(CONF_TRV_MAX_TEMP, 35.0),
                "default_trv_max_temp": cfg.get(
                    CONF_DEFAULT_TRV_MAX_TEMP, cfg.get(CONF_TRV_MAX_TEMP, 35.0)
                ),
                CONF_DISABLE_VALVE_PROTECTION: cfg.get(
                    CONF_DISABLE_VALVE_PROTECTION, False
                ),
                "default_disable_valve_protection": cfg.get(
                    CONF_DEFAULT_DISABLE_VALVE_PROTECTION,
                    cfg.get(CONF_DISABLE_VALVE_PROTECTION, False),
                ),
                CONF_DEFAULT_TRV_MODE: cfg.get(
                    CONF_DEFAULT_TRV_MODE,
                    (
                        "moes_hvac"
                        if cfg.get(CONF_USE_HVAC_OFF_FOR_LOW_TEMP)
                        else (
                            "sonoff_pid"
                            if cfg.get(CONF_USE_PID_CONTROL)
                            else "standard"
                        )
                    ),
                ),
                CONF_USE_PID_CONTROL: cfg.get(CONF_USE_PID_CONTROL, False),
                CONF_USE_HVAC_OFF_FOR_LOW_TEMP: cfg.get(
                    CONF_USE_HVAC_OFF_FOR_LOW_TEMP, False
                ),
                CONF_DYNAMIC_TV_ENTITIES: cfg.get(CONF_DYNAMIC_TV_ENTITIES, []),
                CONF_DYNAMIC_OFFICE_ENTITIES: cfg.get(CONF_DYNAMIC_OFFICE_ENTITIES, []),
                CONF_DYNAMIC_MUSIC_ENTITIES: cfg.get(CONF_DYNAMIC_MUSIC_ENTITIES, []),
                CONF_DYNAMIC_GUEST_ENTITIES: cfg.get(CONF_DYNAMIC_GUEST_ENTITIES, []),
                CONF_DYNAMIC_BED_ENTITIES: cfg.get(CONF_DYNAMIC_BED_ENTITIES, []),
                CONF_DYNAMIC_ALARM_ENTITY: cfg.get(CONF_DYNAMIC_ALARM_ENTITY),
                CONF_DYNAMIC_NIGHT_START_HOUR: cfg.get(
                    CONF_DYNAMIC_NIGHT_START_HOUR, 21
                ),
                CONF_DYNAMIC_NIGHT_END_HOUR: cfg.get(CONF_DYNAMIC_NIGHT_END_HOUR, 6),
                CONF_DYNAMIC_NIGHT_TEMP: cfg.get(CONF_DYNAMIC_NIGHT_TEMP, 17.5),
                CONF_DYNAMIC_RULES: cfg.get(CONF_DYNAMIC_RULES, []),
                "dynamic_rules_status": (
                    self.coordinator.dynamic_manager.get_rules_status()
                    if getattr(self.coordinator, "dynamic_manager", None)
                    else {}
                ),
            }
        return {}

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        if self.entity_description.key == "hub_mode":
            available_modes = self.coordinator.get_custom_modes()
            if option in available_modes:
                self.coordinator.set_hub_mode(option)
                await self.coordinator.async_save_schedules()
                await self.coordinator.async_request_refresh()
                _LOGGER.info("Hub mode changed to: %s", option)
            else:
                _LOGGER.error(
                    "Invalid hub mode: %s (available: %s)", option, available_modes
                )

        self.async_write_ha_state()
