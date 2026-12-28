"""Unit tests for audited core modules: calibration, weather, coupling, valve_protection (K-08)."""

from __future__ import annotations

import asyncio
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, MagicMock

_TEST_ROOT = Path(__file__).resolve().parents[1]
if str(_TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(_TEST_ROOT))


def _install_stubs():
    if "voluptuous" not in sys.modules:
        vol = types.ModuleType("voluptuous")
        vol.Schema = MagicMock()
        vol.Required = MagicMock()
        vol.Optional = MagicMock()
        vol.In = MagicMock()
        vol.Coerce = MagicMock()
        sys.modules["voluptuous"] = vol

    if "homeassistant" not in sys.modules:
        ha = types.ModuleType("homeassistant")
        ha.__path__ = []
        sys.modules["homeassistant"] = ha
    else:
        ha = sys.modules["homeassistant"]
        if not hasattr(ha, "__path__"):
            ha.__path__ = []

    if "homeassistant.core" not in sys.modules:
        ha_core = types.ModuleType("homeassistant.core")

        class HomeAssistant:
            pass

        class Event:
            pass

        class Context:
            def __init__(self):
                self.id = str(id(self))
                self.parent_id = None

        def callback(fn):
            return fn

        ha_core.HomeAssistant = HomeAssistant
        ha_core.Event = Event
        ha_core.Context = Context
        ha_core.callback = callback
        sys.modules["homeassistant.core"] = ha_core
        ha.core = ha_core
    else:
        ha_core = sys.modules["homeassistant.core"]
        if not hasattr(ha_core, "Event"):

            class Event:
                pass

            ha_core.Event = Event
        if not hasattr(ha_core, "Context"):

            class Context:
                def __init__(self):
                    self.id = str(id(self))
                    self.parent_id = None

            ha_core.Context = Context
        if not hasattr(ha_core, "callback"):

            def callback(fn):
                return fn

            ha_core.callback = callback

    if "homeassistant.util" not in sys.modules:
        ha_util = types.ModuleType("homeassistant.util")
        ha_util.__path__ = []
        sys.modules["homeassistant.util"] = ha_util
        ha.util = ha_util
    else:
        ha_util = sys.modules["homeassistant.util"]
        if not hasattr(ha_util, "__path__"):
            ha_util.__path__ = []

    if "homeassistant.util.dt" not in sys.modules:
        ha_dt = types.ModuleType("homeassistant.util.dt")

        def utcnow() -> datetime:
            return datetime.now(timezone.utc)

        def now() -> datetime:
            return datetime.now(timezone.utc)

        def as_utc(dt: datetime) -> datetime:
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)

        def as_local(dt: datetime) -> datetime:
            return dt

        ha_dt.utcnow = utcnow
        ha_dt.now = now
        ha_dt.as_utc = as_utc
        ha_dt.as_local = as_local
        sys.modules["homeassistant.util.dt"] = ha_dt
        ha_util.dt = ha_dt
    else:
        ha_dt = sys.modules["homeassistant.util.dt"]
        if not hasattr(ha_dt, "as_utc"):

            def as_utc(dt: datetime) -> datetime:
                if dt.tzinfo is None:
                    return dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc)

            ha_dt.as_utc = as_utc
        if not hasattr(ha_dt, "as_local"):

            def as_local(dt: datetime) -> datetime:
                return dt

            ha_dt.as_local = as_local

    if "homeassistant.const" not in sys.modules:
        ha_const = types.ModuleType("homeassistant.const")

        class UnitOfTemperature:
            CELSIUS = "°C"

        ha_const.UnitOfTemperature = UnitOfTemperature
        ha_const.ATTR_TEMPERATURE = "temperature"
        ha_const.STATE_UNAVAILABLE = "unavailable"
        ha_const.STATE_UNKNOWN = "unknown"
        ha_const.Platform = MagicMock()
        sys.modules["homeassistant.const"] = ha_const

    if "homeassistant.config_entries" not in sys.modules:
        ha_cfg = types.ModuleType("homeassistant.config_entries")

        class ConfigEntry:
            entry_id = "test_entry"

        ha_cfg.ConfigEntry = ConfigEntry
        sys.modules["homeassistant.config_entries"] = ha_cfg

    if "homeassistant.components" not in sys.modules:
        ha_comp = types.ModuleType("homeassistant.components")
        ha_comp.__path__ = []
        sys.modules["homeassistant.components"] = ha_comp
        ha.components = ha_comp

    if "homeassistant.components.binary_sensor" not in sys.modules:
        ha_bs = types.ModuleType("homeassistant.components.binary_sensor")

        class BinarySensorDeviceClass:
            PROBLEM = "problem"
            WINDOW = "window"

        class BinarySensorEntity:
            _attr_has_entity_name = True
            _attr_device_class = None
            _attr_entity_category = None
            _attr_icon = None

            @property
            def device_class(self):
                return self._attr_device_class

            def async_write_ha_state(self):
                pass

        ha_bs.BinarySensorDeviceClass = BinarySensorDeviceClass
        ha_bs.BinarySensorEntity = BinarySensorEntity
        sys.modules["homeassistant.components.binary_sensor"] = ha_bs

    if "homeassistant.components.select" not in sys.modules:
        ha_sel = types.ModuleType("homeassistant.components.select")

        class SelectEntity:
            _attr_has_entity_name = True

            def __init__(self, *args, **kwargs):
                pass

        class SelectEntityDescription:
            def __init__(self, key="", name="", icon=None):
                self.key = key
                self.name = name
                self.icon = icon

        ha_sel.SelectEntity = SelectEntity
        ha_sel.SelectEntityDescription = SelectEntityDescription
        sys.modules["homeassistant.components.select"] = ha_sel

    if "homeassistant.helpers" not in sys.modules:
        ha_helpers = types.ModuleType("homeassistant.helpers")
        ha_helpers.__path__ = []
        sys.modules["homeassistant.helpers"] = ha_helpers
        ha.helpers = ha_helpers

    if "homeassistant.helpers.entity" not in sys.modules:
        ha_entity = types.ModuleType("homeassistant.helpers.entity")

        class EntityCategory:
            DIAGNOSTIC = "diagnostic"
            CONFIG = "config"

        ha_entity.EntityCategory = EntityCategory
        sys.modules["homeassistant.helpers.entity"] = ha_entity

    if "homeassistant.helpers.entity_platform" not in sys.modules:
        ha_ep = types.ModuleType("homeassistant.helpers.entity_platform")
        ha_ep.AddEntitiesCallback = MagicMock()
        sys.modules["homeassistant.helpers.entity_platform"] = ha_ep

    if "homeassistant.helpers.update_coordinator" not in sys.modules:
        ha_uc = types.ModuleType("homeassistant.helpers.update_coordinator")

        class CoordinatorEntity:
            def __init__(self, coordinator):
                self.coordinator = coordinator

            def async_write_ha_state(self):
                pass

        class DataUpdateCoordinator:
            def __init__(self, hass=None, *args, **kwargs):
                self.hass = hass

        class UpdateFailed(Exception):
            pass

        ha_uc.CoordinatorEntity = CoordinatorEntity
        ha_uc.DataUpdateCoordinator = DataUpdateCoordinator
        ha_uc.UpdateFailed = UpdateFailed
        sys.modules["homeassistant.helpers.update_coordinator"] = ha_uc

    cc_dir = _TEST_ROOT / "custom_components"
    tadiy_dir = cc_dir / "tadiy"
    core_dir = tadiy_dir / "core"

    if "custom_components" not in sys.modules:
        cc = types.ModuleType("custom_components")
        cc.__path__ = [str(cc_dir)]
        sys.modules["custom_components"] = cc

    if "custom_components.tadiy" not in sys.modules:
        tadiy = types.ModuleType("custom_components.tadiy")
        tadiy.__path__ = [str(tadiy_dir)]
        sys.modules["custom_components.tadiy"] = tadiy
        sys.modules["custom_components"].tadiy = tadiy

    if "custom_components.tadiy.core" not in sys.modules:
        core = types.ModuleType("custom_components.tadiy.core")
        core.__path__ = [str(core_dir)]
        sys.modules["custom_components.tadiy.core"] = core
        sys.modules["custom_components.tadiy"].core = core


_install_stubs()

from custom_components.tadiy.core.calibration import CalibrationManager
from custom_components.tadiy.core.room_coupling import RoomCouplingManager
from custom_components.tadiy.core.valve_protection import ValveProtectionManager
from custom_components.tadiy.core.weather_predictor import WeatherPredictor


class TestCalibrationManager(unittest.TestCase):
    """Test TRV calibration fixes (K-08)."""

    def setUp(self):
        self.mgr = CalibrationManager()

    def test_disabled_mode_ignores_previous_offset(self):
        """Disabled mode returns exact target regardless of prior auto-learned offset."""
        # 1. TRV learns an offset in auto mode
        self.mgr.get_calibrated_target(
            "climate.trv_1", target_temp=21.0, room_temp=20.0, trv_temp=24.0
        )
        cal = self.mgr._calibrations["climate.trv_1"]
        self.assertEqual(cal.offset, 4.0)

        # 2. Disable calibration
        self.mgr.set_mode("climate.trv_1", "disabled")
        target = self.mgr.get_calibrated_target(
            "climate.trv_1", target_temp=21.0, room_temp=20.0, trv_temp=24.0
        )
        self.assertEqual(target, 21.0)

    def test_manual_mode_applies_offset_without_sensor_temps(self):
        """Manual mode applies static offset even when room_temp or trv_temp is None."""
        self.mgr.set_manual_offset("climate.trv_1", offset=2.5)

        target = self.mgr.get_calibrated_target(
            "climate.trv_1", target_temp=20.0, room_temp=None, trv_temp=None
        )
        self.assertEqual(target, 22.5)

    def test_manual_mode_clamps_at_max_temp(self):
        """Manual offset respects max_temp clamping."""
        self.mgr.set_manual_offset("climate.trv_1", offset=5.0)
        target = self.mgr.get_calibrated_target(
            "climate.trv_1", target_temp=28.0, max_temp=30.0
        )
        self.assertEqual(target, 30.0)

    def test_multi_trv_independent_calibration(self):
        """Each TRV in a multi-radiator room learns independent calibration offsets."""
        # TRV 1: Near cold window, internal sensor reads 22.0°C when room is 20.0°C -> offset +2.0
        # TRV 2: Deep in niche, internal sensor reads 25.0°C when room is 20.0°C -> offset +5.0
        target_room = 21.0
        cal_1 = self.mgr.get_calibrated_target(
            "climate.trv_window", target_temp=target_room, room_temp=20.0, trv_temp=22.0
        )
        cal_2 = self.mgr.get_calibrated_target(
            "climate.trv_niche", target_temp=target_room, room_temp=20.0, trv_temp=25.0
        )
        self.assertEqual(cal_1, 23.0)  # 21.0 + 2.0
        self.assertEqual(cal_2, 26.0)  # 21.0 + 5.0
        self.assertNotEqual(
            self.mgr._calibrations["climate.trv_window"].offset,
            self.mgr._calibrations["climate.trv_niche"].offset,
        )


class TestWeatherPredictor(unittest.TestCase):
    """Test weather predictor timezone handling and cold/warm front detection (K-08)."""

    def setUp(self):
        self.hass = MagicMock()
        self.predictor = WeatherPredictor(self.hass, "weather.forecast_home")

    def test_forecast_parsing_handles_naive_and_iso_datetimes(self):
        """Forecast datetimes without timezone offset are converted to UTC without crashing."""
        now = datetime(2026, 11, 12, 12, 0, tzinfo=timezone.utc)
        with unittest.mock.patch("homeassistant.util.dt.utcnow", return_value=now):
            # Simulate service response with string ISO datetime
            self.hass.services.async_call = AsyncMock(
                return_value={
                    "weather.forecast_home": {
                        "forecast": [
                            {"datetime": "2026-11-12T13:00:00", "temperature": 8.0},
                            {"datetime": "2026-11-12T14:00:00", "temperature": 4.0},
                        ]
                    }
                }
            )
            success = asyncio.run(self.predictor.async_update_forecast())
            self.assertTrue(success)
            self.assertEqual(len(self.predictor._last_forecast), 2)

    def test_cold_front_prediction(self):
        """Sudden temperature drop triggers preheat recommendation."""
        now = datetime(2026, 11, 12, 12, 0, tzinfo=timezone.utc)
        with unittest.mock.patch("homeassistant.util.dt.utcnow", return_value=now):
            self.hass.services.async_call = AsyncMock(
                return_value={
                    "weather.forecast_home": {
                        "forecast": [
                            {
                                "datetime": "2026-11-12T13:00:00+00:00",
                                "temperature": 2.0,
                            },  # drop of 6°C
                        ]
                    }
                }
            )
            asyncio.run(self.predictor.async_update_forecast())
            prediction = self.predictor.predict_heating_adjustment(
                current_outdoor_temp=8.0
            )

            self.assertEqual(prediction.predicted_event, "cold_front")
            self.assertEqual(prediction.recommendation, "preheat")
            self.assertGreater(prediction.adjustment_celsius, 0.0)


class TestRoomCoupling(unittest.TestCase):
    """Test room coupling logic (K-08)."""

    def setUp(self):
        self.mgr = RoomCouplingManager()
        self.mgr.register_room(
            "Living Room", adjacent_rooms=["Kitchen"], coupling_strength=0.5
        )

    def test_cold_unheated_room_does_not_heat_neighbors(self):
        """When is_heating is False, room must not be marked as actively heating even if colder than target."""
        # Kitchen is at 18°C with target 21°C, but heating is OFF (e.g. window open or manual off)
        self.mgr.update_room_heating_status(
            room_name="Kitchen",
            is_heating=False,
            current_temp=18.0,
            target_temp=21.0,
        )

        state = self.mgr.get_room_state("Living Room")
        self.assertNotIn("Kitchen", state.neighbors_heating)
        self.assertEqual(self.mgr.get_coupling_adjustment("Living Room"), 0.0)

    def test_actively_heating_room_reduces_neighbor_target(self):
        """When neighbor is actively heating, target is reduced by coupling strength."""
        self.mgr.update_room_heating_status(
            room_name="Kitchen",
            is_heating=True,
            current_temp=18.0,
            target_temp=21.0,
        )

        state = self.mgr.get_room_state("Living Room")
        self.assertIn("Kitchen", state.neighbors_heating)

        # 1 neighbor * 0.5 base * 0.5 strength = -0.25°C
        adjustment = self.mgr.get_coupling_adjustment("Living Room")
        self.assertAlmostEqual(adjustment, -0.25, places=2)


class TestValveProtection(unittest.TestCase):
    """Test valve protection lifecycle (K-08)."""

    def setUp(self):
        self.mgr = ValveProtectionManager(
            room_name="Bedroom",
            cycle_day=0,  # Monday
            cycle_time=time(10, 0),
            cycle_interval_weeks=2,
        )

    def test_lifecycle_opening_closing_done(self):
        """Valve protection cycles through opening -> closing -> done."""
        start_time = datetime(2026, 11, 12, 10, 0, 0, tzinfo=timezone.utc)

        with unittest.mock.patch(
            "homeassistant.util.dt.utcnow", return_value=start_time
        ):
            open_temp = self.mgr.start_cycle()
            self.assertEqual(open_temp, 30.0)
            self.assertTrue(self.mgr.state.cycling_active)

            phase, temp = self.mgr.update_cycle()
            self.assertEqual(phase, "opening")
            self.assertEqual(temp, 30.0)

        # 130s elapsed -> closing phase
        with unittest.mock.patch(
            "homeassistant.util.dt.utcnow",
            return_value=start_time + timedelta(seconds=130),
        ):
            phase, temp = self.mgr.update_cycle()
            self.assertEqual(phase, "closing")
            self.assertEqual(temp, 5.0)

        # 250s elapsed -> done
        with unittest.mock.patch(
            "homeassistant.util.dt.utcnow",
            return_value=start_time + timedelta(seconds=250),
        ):
            phase, temp = self.mgr.update_cycle()
            self.assertEqual(phase, "done")
            self.assertIsNone(temp)
            self.assertFalse(self.mgr.state.cycling_active)


class TestRoomWindowBinarySensor(unittest.TestCase):
    """Test window binary sensor entity on the room device."""

    def setUp(self):
        from custom_components.tadiy.binary_sensor import TaDIYRoomWindowBinarySensor
        from custom_components.tadiy.core.window import WindowState

        self.WindowState = WindowState
        self.coordinator = MagicMock()
        self.coordinator.hass = MagicMock()
        self.coordinator.room_config = MagicMock()
        self.coordinator.room_config.name = "Living Room"
        self.coordinator.room_config.window_sensor_ids = ["binary_sensor.living_window"]

        self.entry = MagicMock()
        self.entry.entry_id = "test_room_123"
        self.entry.title = "Living Room"
        self.entry.data = {"room_name": "Living Room"}

        self.sensor = TaDIYRoomWindowBinarySensor(self.coordinator, self.entry)

    def test_window_closed(self):
        """Sensor reports off when window is closed."""
        self.coordinator.data = MagicMock()
        self.coordinator.data.window_state = self.WindowState(
            is_open=False,
            reason="window_closed",
            heating_should_stop=False,
        )
        self.assertFalse(self.sensor.is_on)
        self.assertEqual(self.sensor.device_class, "window")

    def test_window_open_within_grace(self):
        """Sensor reports on even during grace period before heating stops."""
        self.coordinator.data = MagicMock()
        self.coordinator.data.window_state = self.WindowState(
            is_open=True,
            reason="window_open_within_timeout",
            heating_should_stop=False,
            timeout_active=True,
        )
        self.assertTrue(self.sensor.is_on)
        attrs = self.sensor.extra_state_attributes
        self.assertFalse(attrs["heating_should_stop"])
        self.assertTrue(attrs["timeout_active"])
        self.assertEqual(attrs["detection_method"], "contact_sensor")

    def test_window_open_heating_stopped(self):
        """Sensor reports on and heating_should_stop is True after timeout."""
        self.coordinator.data = MagicMock()
        self.coordinator.data.window_state = self.WindowState(
            is_open=True,
            reason="window_open_heating_disabled",
            heating_should_stop=True,
            timeout_active=False,
        )
        self.assertTrue(self.sensor.is_on)
        attrs = self.sensor.extra_state_attributes
        self.assertTrue(attrs["heating_should_stop"])
        self.assertEqual(attrs["reason"], "window_open_heating_disabled")


class TestHubCoordinatorAndBoiler(unittest.TestCase):
    """Test Hub coordinator setter and boiler temperature sensor handling."""

    def test_room_coordinator_hub_setter(self):
        """Verify room coordinator hub_coordinator has setter to prevent crash."""
        from custom_components.tadiy.coordinator import TaDIYRoomCoordinator

        prop = getattr(TaDIYRoomCoordinator, "hub_coordinator")
        self.assertIsNotNone(prop.fset, "hub_coordinator must have a setter")

    def test_boiler_binary_sensor_active(self):
        """Test boiler binary sensor reports on when boiler >= 45°C."""
        from custom_components.tadiy.binary_sensor import TaDIYHubBoilerBinarySensor

        coordinator = MagicMock()
        coordinator.data = {
            "boiler_active": True,
            "boiler_temperature": 55.4,
            "boiler_sensor_available": True,
            "boiler_temp_sensor_id": "sensor.boilertemperatur_temperature_probe",
        }
        coordinator.hass = MagicMock()
        entry = MagicMock()
        entry.entry_id = "hub_123"
        sensor = TaDIYHubBoilerBinarySensor(coordinator, entry)
        self.assertTrue(sensor.is_on)
        attrs = sensor.extra_state_attributes
        self.assertEqual(attrs["boiler_temperature"], 55.4)
        self.assertTrue(attrs["sensor_available"])

    def test_boiler_binary_sensor_inactive(self):
        """Test boiler binary sensor reports off when boiler < 45°C."""
        from custom_components.tadiy.binary_sensor import TaDIYHubBoilerBinarySensor

        coordinator = MagicMock()
        coordinator.data = {
            "boiler_active": False,
            "boiler_temperature": 28.1,
            "boiler_sensor_available": True,
        }
        coordinator.hass = MagicMock()
        entry = MagicMock()
        entry.entry_id = "hub_123"
        sensor = TaDIYHubBoilerBinarySensor(coordinator, entry)
        self.assertFalse(sensor.is_on)

    def test_hub_coordinator_init_attributes(self):
        """Test TaDIYHubCoordinator initializes without AttributeError."""
        from custom_components.tadiy.coordinator import TaDIYHubCoordinator

        hass = MagicMock()
        hass.states = MagicMock()
        entry = MagicMock()
        entry.entry_id = "test_hub_entry"
        entry.data = {"name": "Test Hub"}
        coord = TaDIYHubCoordinator(hass, "test_hub_entry", {}, entry)
        self.assertIsNotNone(coord.global_settings)
        self.assertEqual(coord.person_entities, [])
        self.assertEqual(coord.global_offset_step, 1.5)
        self.assertTrue(coord.window_neighbor_setback_enabled)

    def test_invalid_persisted_temperature_step_falls_back(self):
        from custom_components.tadiy.core.room import RoomConfig

        for step in (0.0, -0.5, float("nan"), float("inf"), None, True):
            with self.subTest(step=step):
                config = RoomConfig(
                    name="Living room",
                    trv_entity_ids=["climate.thermostat"],
                    main_temp_sensor_id="",
                    target_temp_step=step,
                )
                self.assertEqual(config.target_temp_step, 0.5)

    def test_room_config_min_max_temp_properties(self):
        """Test RoomConfig min_temp and max_temp properties exist and return floats."""
        from custom_components.tadiy.core.room import RoomConfig

        cfg = RoomConfig(
            name="Test Room",
            trv_entity_ids=["climate.trv1"],
            main_temp_sensor_id="sensor.temp1",
            trv_min_temp=4.5,
            trv_max_temp=28.0,
        )
        self.assertEqual(cfg.min_temp, 4.5)
        self.assertEqual(cfg.max_temp, 28.0)

    def test_hub_coordinator_mappingproxy_handling(self):
        """Test TaDIYHubCoordinator handles mappingproxy config_data safely."""
        from types import MappingProxyType
        from custom_components.tadiy.coordinator import TaDIYHubCoordinator

        hass = MagicMock()
        entry = MagicMock()
        entry.entry_id = "hub_proxy"
        proxy_data = MappingProxyType({"name": "Proxy Hub", "global_offset_step": 2.0})
        coord = TaDIYHubCoordinator(hass, "hub_proxy", proxy_data, entry)
        self.assertIsInstance(coord.config_data, dict)
        coord.config_data.update({"new_key": "val"})
        self.assertEqual(coord.config_data.get("new_key"), "val")

    def test_location_manager_person_entities_property(self):
        """Test LocationManager person_entities getter and setter alias."""
        from custom_components.tadiy.core.location import LocationManager

        hass = MagicMock()
        lm = LocationManager(hass, ["person.micha"])
        self.assertEqual(lm.person_entities, ["person.micha"])
        lm.person_entities = ["person.micha", "person.dimimon"]
        self.assertEqual(lm.person_entity_ids, ["person.micha", "person.dimimon"])
        self.assertEqual(lm.person_entities, ["person.micha", "person.dimimon"])

    def test_services_yaml_selectors_valid(self):
        """Test services.yaml parses cleanly and every select selector defines 'options'."""
        import os

        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed in test environment")

        yaml_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "custom_components",
            "tadiy",
            "services.yaml",
        )
        self.assertTrue(os.path.exists(yaml_path))
        with open(yaml_path, "r", encoding="utf-8") as f:
            services = yaml.safe_load(f)

        self.assertIn("set_room_config", services)
        self.assertIn("set_hub_config", services)

        # Recursively check that every select selector has 'options' defined
        def check_selectors(data, path=""):
            if isinstance(data, dict):
                for k, v in data.items():
                    current_path = f"{path}.{k}" if path else k
                    if k == "select" and isinstance(v, dict):
                        self.assertIn(
                            "options",
                            v,
                            f"Missing 'options' key in select selector at {current_path}",
                        )
                    check_selectors(v, current_path)
            elif isinstance(data, list):
                for i, item in enumerate(data):
                    check_selectors(item, f"{path}[{i}]")

        check_selectors(services)

    def test_hub_select_extra_attributes_includes_runtime_and_cycle_lock(self):
        """Test hub_mode select entity exposes boiler_min_run_time and cycle_lock."""
        from custom_components.tadiy.select import TaDIYHubSelect, HUB_SELECT_TYPES
        from custom_components.tadiy.const import (
            CONF_BOILER_MIN_RUN_TIME,
            CONF_CYCLE_LOCK_ON_SETPOINT_DROP,
        )

        coord = MagicMock()
        coord.config_data = {
            CONF_BOILER_MIN_RUN_TIME: 450,
            CONF_CYCLE_LOCK_ON_SETPOINT_DROP: False,
        }
        coord.frost_protection_temp = 6.5
        coord.boiler_temp_sensor = "sensor.boiler"
        coord.dhw_temp_sensor = "sensor.dhw"
        coord.boiler_temperature = 55.0
        coord.boiler_sensor_available = True
        coord.boiler_active = True
        coord.dhw_temperature = 48.0
        coord.dhw_sensor_available = True
        coord._homeoffice_tomorrow = False
        coord.person_entities = []
        coord.window_neighbor_setback_enabled = True
        coord.window_neighbor_setback_delta = 1.5
        coord.window_house_setback_delta = 1.0
        coord.global_offset_step = 1.0
        coord.global_offset_mode = "duration"
        coord.global_offset_duration_hours = 2.0
        coord.global_offset_temp = 0.0
        coord.global_offset_until = None

        entity = TaDIYHubSelect(coord, HUB_SELECT_TYPES[0], "test_hub_id")
        attrs = entity.extra_state_attributes
        self.assertEqual(attrs.get(CONF_BOILER_MIN_RUN_TIME), 450)
        self.assertEqual(attrs.get(CONF_CYCLE_LOCK_ON_SETPOINT_DROP), False)
        self.assertEqual(attrs.get("global_offset_mode"), "duration")

    def test_trv_idle_temperature_control_preserves_target_without_slam_to_frost(self):
        """When use_hvac_off_for_low_temp is False and should_heat is False, target is preserved."""
        import asyncio
        from custom_components.tadiy.core.trv_manager import TrvManager
        from custom_components.tadiy.core.room import RoomConfig

        coord = MagicMock()
        coord.room_config = RoomConfig(
            name="Esszimmer",
            trv_entity_ids=["climate.thermostat_essbereich"],
            main_temp_sensor_id="sensor.temp_essbereich",
            use_hvac_off_for_low_temp=False,
            trv_min_temp=5.0,
            trv_max_temp=30.0,
            target_temp_step=0.5,
        )
        coord.get_current_temperature.return_value = 21.2
        coord.hass = MagicMock()
        trv_state = MagicMock()
        trv_state.state = "heat"
        trv_state.attributes = {
            "current_temperature": 23.0,
            "temperature": 21.0,
            "hvac_modes": ["heat", "off"],
        }
        coord.hass.states.get.return_value = trv_state
        coord.hass.services.async_call = AsyncMock()

        mgr = TrvManager(coord)
        asyncio.run(mgr._apply_target_locked(target=21.0, should_heat=False))

        last_cmd = mgr.get_last_commanded("climate.thermostat_essbereich")
        self.assertIsNotNone(last_cmd)
        self.assertEqual(last_cmd["hvac_mode"], "heat")
        self.assertEqual(last_cmd["temperature"], 21.0)

    def test_queued_shutdown_is_not_discarded_during_heating_command(self):
        from custom_components.tadiy.core.trv_manager import TrvManager
        import homeassistant.util.dt as dt_util

        manager = TrvManager(MagicMock())

        async def run():
            started = asyncio.Event()
            resume = asyncio.Event()
            calls = []

            async def apply(target, should_heat, *, safety_override):
                calls.append((target, should_heat, safety_override))
                manager._last_command_time = dt_util.utcnow()
                if should_heat:
                    started.set()
                    await resume.wait()
                return True

            manager._apply_target_locked = apply
            await manager.apply_target(12, False, safety_override=True)
            heating = asyncio.create_task(manager.apply_target(21, True))
            await started.wait()
            shutdown = asyncio.create_task(
                manager.apply_target(12, False, safety_override=True)
            )
            await asyncio.sleep(0)
            resume.set()
            await asyncio.gather(heating, shutdown)
            self.assertEqual(
                calls, [(12, False, True), (21, True, False), (12, False, True)]
            )

        asyncio.run(run())

    def test_unavailable_trv_does_not_cache_a_successful_shutdown(self):
        from custom_components.tadiy.core.room import RoomConfig
        from custom_components.tadiy.core.trv_manager import TrvManager

        coord = MagicMock()
        coord.hub_coordinator = None
        coord.room_config = RoomConfig(
            name="Living room",
            trv_entity_ids=["climate.thermostat"],
            main_temp_sensor_id=None,
            use_hvac_off_for_low_temp=False,
        )
        coord.hass.services.async_call = AsyncMock()
        coord.hass.states.get.side_effect = [
            MagicMock(state="unavailable"),
            MagicMock(
                state="heat", attributes={"temperature": 21.0, "hvac_modes": ["heat"]}
            ),
        ]
        manager = TrvManager(coord)
        manager.get_trv_profile = MagicMock()

        async def run():
            await manager.apply_target(12, False, safety_override=True)
            coord.hass.services.async_call.assert_not_awaited()
            await manager.apply_target(12, False, safety_override=True)

        asyncio.run(run())
        coord.hass.services.async_call.assert_awaited_once()

    def test_emergency_frost_heat_overrides_normal_hvac_off_cutoff(self):
        from custom_components.tadiy.core.room import RoomConfig
        from custom_components.tadiy.core.trv_manager import TrvManager

        coord = MagicMock()
        trv = "climate.thermostat"
        coord.room_config = RoomConfig(
            name="Living room",
            trv_entity_ids=[trv],
            main_temp_sensor_id=None,
            use_hvac_off_for_low_temp=True,
        )
        coord.hub_coordinator.get_frost_protection_temp.return_value = 12.0
        coord.hass.services.async_call = AsyncMock()
        coord.hass.states.get.return_value = MagicMock(
            state="off",
            attributes={
                "temperature": 12.0,
                "current_temperature": 4.0,
                "hvac_modes": ["heat", "off"],
            },
        )
        coord.get_current_temperature.return_value = 4.5
        mgr = TrvManager(coord)

        asyncio.run(mgr.apply_target(10.0, should_heat=True, safety_override=True))
        self.assertEqual(mgr.get_last_commanded(trv)["hvac_mode"], "heat")
        self.assertEqual(mgr.get_last_commanded(trv)["temperature"], 10.0)
        coord.calibration_manager.get_calibrated_target.assert_not_called()

    def test_safety_target_bypasses_firmware_lockout(self):
        from custom_components.tadiy.core.room import RoomConfig
        from custom_components.tadiy.core.trv_manager import TrvManager

        coord = MagicMock()
        trv = "climate.thermostat"
        coord.room_config = RoomConfig(
            name="Living room",
            trv_entity_ids=[trv],
            main_temp_sensor_id=None,
            use_hvac_off_for_low_temp=False,
        )
        coord.hub_coordinator = None
        coord.hass.services.async_call = AsyncMock()
        coord.hass.states.get.return_value = MagicMock(
            state="heat", attributes={"temperature": 21.0, "hvac_modes": ["heat"]}
        )
        mgr = TrvManager(coord)
        mgr.set_lockout(trv, 12.0)

        async def run():
            await mgr.apply_target(12.0, should_heat=False)
            coord.hass.services.async_call.assert_not_awaited()
            await mgr.apply_target(12.0, should_heat=False, safety_override=True)

        asyncio.run(run())
        self.assertEqual(mgr.get_last_commanded(trv)["temperature"], 12.0)
        self.assertTrue(mgr.is_locked_out(trv))
        coord.hass.services.async_call.assert_awaited_once()

    def test_offset_deadline_survives_hub_restart(self):
        from unittest.mock import patch
        from custom_components.tadiy.coordinator import TaDIYHubCoordinator

        hass = MagicMock()
        hass.data = {}
        entry = MagicMock(entry_id="test_hub", data={}, options={})
        original = TaDIYHubCoordinator(hass, entry, {})
        original.async_update_listeners = MagicMock()
        original.async_request_refresh = AsyncMock()
        original.schedule_store.async_save = AsyncMock()
        now = datetime(2026, 11, 29, 14, tzinfo=timezone.utc)

        with patch(
            "custom_components.tadiy.coordinator.dt_util.utcnow", return_value=now
        ):
            asyncio.run(original.async_set_global_offset(1.5, "duration", 2))
        storage = original.schedule_store.async_save.call_args.args[0]

        restored = TaDIYHubCoordinator(hass, entry, {})
        restored.schedule_store.async_load = AsyncMock(return_value=storage)
        with patch(
            "custom_components.tadiy.coordinator.dt_util.utcnow",
            return_value=now + timedelta(hours=1),
        ):
            asyncio.run(restored.async_load_schedules())
            restored._update_global_settings()
            self.assertEqual(restored.global_offset_until, now + timedelta(hours=2))
            self.assertEqual(restored.get_room_global_offset("room"), 1.5)

        expired = TaDIYHubCoordinator(hass, entry, {})
        expired.schedule_store.async_load = AsyncMock(return_value=storage)
        with patch(
            "custom_components.tadiy.coordinator.dt_util.utcnow",
            return_value=now + timedelta(hours=3),
        ):
            asyncio.run(expired.async_load_schedules())
            self.assertEqual(expired.get_room_global_offset("room"), 0.0)

    def test_next_block_offset_does_not_restart_an_expired_room(self):
        from unittest.mock import patch
        from custom_components.tadiy.coordinator import TaDIYHubCoordinator

        hass = MagicMock()
        hass.data = {}
        entry = MagicMock(entry_id="test_hub", data={}, options={})
        hub = TaDIYHubCoordinator(hass, entry, {})
        now = datetime(2026, 11, 29, 14, tzinfo=timezone.utc)
        saved = {
            "hub": {
                "global_offset": {
                    "temperature": 1.5,
                    "mode": "next_block",
                    "duration_hours": 2,
                    "room_until": {
                        "old": (now - timedelta(hours=1)).isoformat(),
                        "active": (now + timedelta(hours=1)).isoformat(),
                    },
                }
            }
        }
        hub.schedule_store.async_load = AsyncMock(return_value=saved)
        with patch(
            "custom_components.tadiy.coordinator.dt_util.utcnow", return_value=now
        ):
            asyncio.run(hub.async_load_schedules())
            self.assertEqual(hub.get_room_global_offset("old"), 0.0)
            self.assertEqual(hub.get_room_global_offset("active"), 1.5)

    def test_persisted_room_off_and_hold_ignore_override_from_older_hub_mode(self):
        from custom_components.tadiy.coordinator import TaDIYRoomCoordinator
        from custom_components.tadiy.core.override import OverrideRecord

        hass = MagicMock()
        hass.data = {}
        entry = MagicMock(entry_id="test_room", data={}, options={})
        hub = MagicMock()
        now = datetime(2026, 11, 29, 14, tzinfo=timezone.utc)
        hub.mode_changed_at = now
        hub.global_settings = {}
        room_config = {"name": "Room", "trv_entities": ["climate.trv"]}
        original = TaDIYRoomCoordinator(hass, entry, room_config, hub)
        original.override_store.async_save = AsyncMock()
        original.set_manual_room_off(True)
        original.manual_hold_target = 21.5
        original.override_manager._overrides["climate.trv"] = OverrideRecord(
            "climate.trv", now - timedelta(seconds=1), 21.0, 25.0, "never", None
        )
        asyncio.run(original.async_save_overrides())
        storage = original.override_store.async_save.call_args.args[0]
        restored = TaDIYRoomCoordinator(hass, entry, room_config, hub)
        restored.override_store.async_load = AsyncMock(return_value=storage)
        asyncio.run(restored.async_load_overrides())
        self.assertTrue(restored.is_manual_room_off())
        self.assertEqual(restored.manual_hold_target, 21.5)
        self.assertIsNone(restored.override_manager.get_active_override())

    def test_interrupted_valve_cycle_is_not_replayed_on_restore(self):
        from custom_components.tadiy.core.valve_protection import ValveProtectionState

        started = datetime(2026, 11, 29, 14, tzinfo=timezone.utc)
        active = ValveProtectionState(
            cycling_active=True, cycle_phase="opening", cycle_started=started
        )
        restored = ValveProtectionState.from_dict(active.to_dict())
        self.assertFalse(restored.cycling_active)
        self.assertEqual(restored.last_cycle, started)

    def test_homeoffice_stale_startup_resets_to_normal(self):
        """When hub starts up with homeoffice from an earlier day or without start date, it resets to normal."""
        from datetime import date
        from custom_components.tadiy.coordinator import TaDIYHubCoordinator
        import homeassistant.util.dt as dt_util

        hass = MagicMock()
        entry = MagicMock()
        entry.entry_id = "test_entry"
        entry.data = {}
        entry.options = {
            "homeoffice_single_day": "feierabend",
            "homeoffice_end_hour": 17,
        }

        coord = TaDIYHubCoordinator(hass, entry, {})
        coord.schedule_store = MagicMock()
        coord.schedule_store.async_load = AsyncMock(
            return_value={
                "hub": {
                    "current_mode": "homeoffice",
                    "homeoffice_started_date": "2026-11-20",  # Earlier date
                    "homeoffice_started_time": "2026-11-20T08:00:00",
                }
            }
        )
        coord.async_save_schedules = AsyncMock()

        asyncio.run(coord.async_load_schedules())

        self.assertEqual(coord.hub_mode, "normal")
        self.assertIsNone(coord._homeoffice_started_date)
        hass.async_create_task.assert_called()
        hass.async_create_task.call_args.args[0].close()

    def test_homeoffice_tomorrow_activates_only_on_the_planned_day(self):
        from datetime import date
        from unittest.mock import patch
        from custom_components.tadiy.coordinator import TaDIYHubCoordinator

        for day, expected_mode in ((12, "normal"), (13, "homeoffice"), (14, "normal")):
            with self.subTest(day=day):
                hass = MagicMock()
                entry = MagicMock()
                entry.entry_id = "test_hub"
                entry.data = {}
                entry.options = {}
                coord = TaDIYHubCoordinator(hass, entry, {})
                coord._homeoffice_tomorrow = True
                coord._homeoffice_tomorrow_set_date = date(2026, 11, 12)
                coord.async_save_schedules = AsyncMock()
                coord._update_weather_forecast = AsyncMock()
                coord.async_update_listeners = MagicMock()
                coord._clear_all_room_overrides = MagicMock()
                with patch(
                    "custom_components.tadiy.coordinator.dt_util.now",
                    return_value=datetime(2026, 11, day, 8, tzinfo=timezone.utc),
                ):
                    asyncio.run(coord._async_update_data())
                self.assertEqual(coord.hub_mode, expected_mode)
                self.assertEqual(coord._homeoffice_tomorrow, day == 12)
                self.assertEqual(coord.async_save_schedules.await_count, int(day != 12))

    def test_room_refresh_accepts_timed_and_permanent_manual_overrides(self):
        from custom_components.tadiy.coordinator import TaDIYRoomCoordinator
        from custom_components.tadiy.core.override import OverrideRecord
        import homeassistant.util.dt as dt_util

        hass = MagicMock()
        hass.states.get.return_value = None
        hass.async_create_task.side_effect = lambda coroutine: coroutine.close()
        entry = MagicMock()
        entry.entry_id = "test_room"
        entry.data = {}
        entry.options = {}
        room_data = {
            "name": "Esszimmer",
            "trv_entities": ["climate.esszimmer"],
            "main_temp_sensor": "sensor.esszimmer",
        }
        coord = TaDIYRoomCoordinator(hass, entry, room_data)
        coord.get_hub_mode = MagicMock(return_value="normal")
        coord.get_scheduled_target = MagicMock(return_value=22.0)
        coord.sensor_manager.get_fused_temperature = MagicMock(return_value=22.0)
        coord.valve_protection.should_cycle_now = MagicMock(return_value=False)
        coord.trv_manager.apply_target = AsyncMock()

        now = dt_util.utcnow()
        expiry = now + timedelta(hours=1)
        for until, expected in (
            (expiry, f"bis {dt_util.as_local(expiry):%H:%M}"),
            (None, "dauerhaft"),
        ):
            with self.subTest(until=until):
                record = OverrideRecord(
                    "climate.esszimmer", now, 22.0, 20.0, "manual", until
                )
                coord.override_manager.get_active_override = MagicMock(
                    return_value=record
                )

                data = asyncio.run(coord._async_update_data())

                self.assertTrue(data.override_active)
                self.assertEqual(data.target_temperature, 20.0)
                self.assertIn(expected, data.target_source)

    def test_calibrated_trv_step_down_reduces_the_room_target(self):
        from types import SimpleNamespace
        from custom_components.tadiy.coordinator import TaDIYRoomCoordinator

        hass = MagicMock()
        hass.async_create_task.side_effect = lambda coroutine: coroutine.close()
        entry = MagicMock(entry_id="test_room", data={}, options={})
        coord = TaDIYRoomCoordinator(
            hass,
            entry,
            {
                "name": "Essbereich",
                "trv_entities": ["climate.trv"],
            },
        )
        coord._commanded_target = 21.0
        coord._last_trv_targets["climate.trv"] = 25.8
        coord.get_hub_mode = MagicMock(return_value="manual")
        coord.trv_manager.is_own_context = MagicMock(return_value=False)
        coord.trv_manager.get_last_commanded = MagicMock(
            return_value={"temperature": 25.8}
        )
        event = SimpleNamespace(
            context=None,
            data={
                "entity_id": "climate.trv",
                "old_state": SimpleNamespace(attributes={"temperature": 25.8}),
                "new_state": SimpleNamespace(attributes={"temperature": 25.3}),
            },
        )

        coord._handle_trv_state_change(event)

        self.assertEqual(
            coord.override_manager.get_active_override().override_temp, 20.5
        )

    def test_window_fallback_uses_raw_readings_when_contact_is_unavailable(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from custom_components.tadiy.core.sensor_manager import SensorManager

        coord = MagicMock()
        coord.room_config.main_temp_sensor_id = "sensor.room"
        coord.room_config.trv_entity_ids = []
        coord.room_config.window_sensor_ids = ["binary_sensor.window"]
        states = {
            "sensor.room": SimpleNamespace(state="18.0"),
            "binary_sensor.window": SimpleNamespace(state="unavailable"),
        }
        coord.hass.states.get.side_effect = states.get
        manager = SensorManager(coord)
        with patch(
            "custom_components.tadiy.core.sensor_manager._time.monotonic",
            side_effect=[0, 30, 60, 90],
        ):
            manager.get_fused_temperature()
            manager.update_temp_drop_detection(manager.window_temperature)
            states["sensor.room"].state = "21.0"
            manager.get_fused_temperature()
            manager.update_temp_drop_detection(manager.window_temperature)
            states["sensor.room"].state = "20.4"
            for _ in range(2):
                manager.get_fused_temperature()
                manager.update_temp_drop_detection(manager.window_temperature)

        self.assertTrue(manager.is_window_open())
        self.assertEqual(manager.window_detection_method, "temperature_drop")
        states["binary_sensor.window"].state = "off"
        self.assertFalse(manager.is_window_open())
        self.assertEqual(manager.window_detection_method, "contact_sensor")

    def test_nonadjacent_open_window_applies_house_setback_without_coupling_boost(self):
        from custom_components.tadiy.coordinator import TaDIYRoomCoordinator

        hass = MagicMock()
        hass.async_create_task.side_effect = lambda coroutine: coroutine.close()
        entry = MagicMock(entry_id="test_room", data={}, options={})
        coord = TaDIYRoomCoordinator(
            hass,
            entry,
            {
                "name": "Essbereich",
                "trv_entities": ["climate.trv"],
            },
        )
        coord.room_config.adjacent_rooms = ["Wohnbereich"]
        coord.room_config.use_room_coupling = True
        hub = MagicMock()
        hub.global_settings = {}
        hub.window_neighbor_setback_enabled = True
        hub.window_house_setback_delta = 1.0
        hub.global_offset_temp = 0.0
        hub.get_room_global_offset.return_value = 0.0
        hub.is_any_window_open.return_value = True
        hub.is_adjacent_window_open.return_value = False
        hub.room_coupling_manager.get_coupling_adjustment.return_value = 2.0
        coord.hub_coordinator = hub
        coord.get_hub_mode = MagicMock(return_value="normal")
        coord.schedule_engine = MagicMock()
        coord.schedule_engine.get_target_temperature.return_value = 21.0

        self.assertEqual(coord.get_scheduled_target(), 20.0)
        self.assertTrue(coord._house_window_open)

    def test_get_scheduled_target_does_not_reduce_target_by_overshoot(self):
        """Overshoot compensation must not reduce the room target temperature (Sollwert)."""
        from custom_components.tadiy.coordinator import TaDIYRoomCoordinator
        from custom_components.tadiy.core.room import RoomConfig
        from custom_components.tadiy.core.overshoot import OvershootManager

        hass = MagicMock()
        hass.async_create_task.side_effect = lambda coroutine: coroutine.close()
        entry = MagicMock()
        entry.entry_id = "test_room"
        entry.data = {}
        entry.options = {}

        room_data = {
            "name": "Kueche",
            "room_name": "Kueche",
            "trv_entities": ["climate.kueche_trv"],
            "main_temp_sensor": "sensor.kueche_temp",
            "target_temp_step": 0.5,
        }

        coord = TaDIYRoomCoordinator(hass, entry, room_data)
        coord.hub_coordinator = None
        coord.schedule_engine = MagicMock()
        coord.schedule_engine.get_target_temperature.return_value = 21.0
        coord.get_hub_mode = MagicMock(return_value="normal")
        coord.get_hub_settings = MagicMock(return_value={})

        # Add overshoot manager with high compensation
        coord.overshoot_manager = OvershootManager()
        model = coord.overshoot_manager.get_or_create_model("Kueche")
        model.sample_count = 10
        model.compensation = 0.5

        # get_scheduled_target must return pure 21.0, not 20.5!
        target = coord.get_scheduled_target()
        self.assertEqual(target, 21.0)

    def test_energy_savings_tracks_interventions_and_overshoot(self):
        """TaDIYEnergySavingsSensor tracks intervention counts and overshoot savings."""
        import sys
        import types
        from datetime import datetime, timedelta, timezone
        from types import SimpleNamespace
        from unittest.mock import patch
        import homeassistant.util.dt as dt_util

        if "homeassistant.components.sensor" not in sys.modules:
            sensor_mod = types.ModuleType("homeassistant.components.sensor")
            sensor_mod.SensorEntity = type("SensorEntity", (), {})
            from dataclasses import dataclass

            @dataclass(frozen=False)
            class _SensorEntityDescription:
                key: str = ""
                name: str | None = None
                icon: str | None = None
                device_class: object = None
                state_class: object = None
                native_unit_of_measurement: object = None
                entity_category: object = None
                translation_key: str | None = None

            sensor_mod.SensorEntityDescription = _SensorEntityDescription
            sensor_mod.SensorDeviceClass = SimpleNamespace(
                TEMPERATURE="temperature", HUMIDITY="humidity"
            )
            sensor_mod.SensorStateClass = SimpleNamespace(
                MEASUREMENT="measurement", TOTAL_INCREASING="total_increasing"
            )
            sys.modules["homeassistant.components.sensor"] = sensor_mod

        import homeassistant.helpers.entity as ha_entity

        if not hasattr(ha_entity, "EntityCategory"):
            ha_entity.EntityCategory = SimpleNamespace(DIAGNOSTIC="diagnostic")

        import homeassistant.const as ha_const

        if not hasattr(ha_const, "UnitOfTemperature"):
            ha_const.UnitOfTemperature = SimpleNamespace(CELSIUS="°C")

        from custom_components.tadiy.sensor import TaDIYEnergySavingsSensor

        coord = MagicMock()
        coord.hass = MagicMock()
        coord.hub_coordinator = None
        coord.savings_stats = {}
        coord.room_config = SimpleNamespace(
            name="Wohnzimmer", heating_power_kw=2.0, energy_price=0.3
        )
        coord.async_save_savings_stats = MagicMock(return_value=None)
        coord._last_overshoot_compensated = False
        coord.data = SimpleNamespace(
            window_state=SimpleNamespace(heating_should_stop=False),
            heating_active=False,
            outdoor_temperature=5.0,
            target_temperature=21.0,
            current_temperature=20.7,
        )
        entry = MagicMock()
        entry.entry_id = "room_energy_1"

        sensor = TaDIYEnergySavingsSensor(coord, entry)
        sensor.async_write_ha_state = MagicMock()
        t0 = datetime(2026, 11, 30, 12, 0, 0, tzinfo=timezone.utc)
        with patch.object(dt_util, "now", return_value=t0):
            sensor._handle_coordinator_update()

        # Window open intervention
        coord.data.window_state.heating_should_stop = True
        with patch.object(dt_util, "now", return_value=t0 + timedelta(seconds=120)):
            sensor._handle_coordinator_update()

        # Overshoot pre-shutoff intervention
        coord.data.window_state.heating_should_stop = False
        coord._last_overshoot_compensated = True
        with patch.object(dt_util, "now", return_value=t0 + timedelta(seconds=240)):
            sensor._handle_coordinator_update()

        attrs = sensor.extra_state_attributes
        self.assertEqual(attrs["window_interventions"], 1)
        self.assertEqual(attrs["overshoot_interventions"], 1)
        self.assertEqual(attrs["total_interventions_today"], 2)
        self.assertGreater(attrs["overshoot_hours"], 0.0)

    def test_decision_time_stable_across_unchanged_polls(self):
        """decision_time stays unchanged while decision key is unchanged, updating on change."""
        from unittest.mock import patch

        import homeassistant.util.dt as dt_util
        from custom_components.tadiy.coordinator import TaDIYRoomCoordinator

        hass = MagicMock()
        entry = MagicMock()
        entry.entry_id = "test_decision_time"
        entry.data = {}
        entry.options = {}
        room_data = {
            "name": "Wohnzimmer",
            "trv_entities": ["climate.wohnzimmer"],
            "main_temp_sensor": "sensor.wohnzimmer",
        }
        coord = TaDIYRoomCoordinator(hass, entry, room_data)
        coord.get_hub_mode = MagicMock(return_value="normal")
        coord.get_scheduled_target = MagicMock(return_value=21.0)
        coord.sensor_manager.get_fused_temperature = MagicMock(return_value=21.0)
        coord.valve_protection.should_cycle_now = MagicMock(return_value=False)
        coord.trv_manager.apply_target = AsyncMock()
        coord.override_manager.get_active_override = MagicMock(return_value=None)

        t0 = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
        t1 = t0 + timedelta(seconds=5)
        t2 = t0 + timedelta(seconds=10)

        with patch.object(dt_util, "utcnow", return_value=t0):
            d0 = asyncio.run(coord._async_update_data())
        self.assertEqual(d0.decision_time, t0)

        with patch.object(dt_util, "utcnow", return_value=t1):
            d1 = asyncio.run(coord._async_update_data())
        self.assertEqual(d1.decision_time, t0)

        coord.get_scheduled_target.return_value = 23.0
        with patch.object(dt_util, "utcnow", return_value=t2):
            d2 = asyncio.run(coord._async_update_data())
        self.assertEqual(d2.decision_time, t2)

    def test_trv_manager_damped_boost_and_firm_shutoff(self):
        """Temperature-controlled TRVs use damped heating boost (+2.0/+1.2/+0.8) and firm shutoff (-2.0)."""
        from custom_components.tadiy.core.room import RoomConfig
        from custom_components.tadiy.core.trv_manager import TrvManager

        cases = [
            # (target, room_temp, trv_temp, should_heat, raw_cal, expected_temp)
            (21.0, 20.7, 23.0, True, 21.0, 23.8),  # deficit 0.3 -> +0.8
            (21.0, 20.0, 23.0, True, 21.0, 24.2),  # deficit 1.0 -> +1.2
            (22.0, 20.0, 23.0, True, 22.0, 25.0),  # deficit 2.0 -> +2.0
            (21.0, 21.5, 24.0, False, 24.0, 22.0),  # shutoff -> trv_temp - 2.0
        ]
        for target, room_temp, trv_temp, should_heat, raw_cal, expected in cases:
            with self.subTest(
                target=target,
                room_temp=room_temp,
                trv_temp=trv_temp,
                should_heat=should_heat,
            ):
                coord = MagicMock()
                coord.room_config = RoomConfig(
                    name="Test",
                    trv_entity_ids=["climate.trv_test"],
                    main_temp_sensor_id="sensor.room_test",
                    use_hvac_off_for_low_temp=False,
                    trv_min_temp=5.0,
                    trv_max_temp=30.0,
                    target_temp_step=0.1,
                )
                coord.get_current_temperature.return_value = room_temp
                coord.calibration_manager.get_calibrated_target.return_value = raw_cal
                coord.hass = MagicMock()
                trv_state = MagicMock()
                trv_state.state = "heat"
                trv_state.attributes = {
                    "current_temperature": trv_temp,
                    "temperature": 20.0,
                    "hvac_modes": ["heat", "off"],
                }
                coord.hass.states.get.return_value = trv_state
                coord.hass.services.async_call = AsyncMock()

                mgr = TrvManager(coord)
                asyncio.run(
                    mgr._apply_target_locked(target=target, should_heat=should_heat)
                )

                last_cmd = mgr.get_last_commanded("climate.trv_test")
                self.assertIsNotNone(last_cmd)
                self.assertEqual(last_cmd["hvac_mode"], "heat")
                self.assertAlmostEqual(last_cmd["temperature"], expected, places=1)

    def test_room_inherits_sonoff_pid_from_hub_default_trv_mode(self):
        """Room without explicit trv_mode inherits sonoff_pid controller from hub global_settings."""
        from custom_components.tadiy.const import CONF_DEFAULT_TRV_MODE
        from custom_components.tadiy.coordinator import TaDIYRoomCoordinator
        from custom_components.tadiy.core.control import PIDHeatingController

        hass = MagicMock()
        hub = MagicMock()
        hub.global_settings = {CONF_DEFAULT_TRV_MODE: "sonoff_pid"}
        room_data = {
            "name": "Wohnzimmer",
            "trv_entities": ["climate.wohnzimmer_heizung"],
            "main_temp_sensor": "sensor.wohnzimmer_temperature",
        }
        coord = TaDIYRoomCoordinator(hass, "room_wz", room_data, hub)
        self.assertTrue(coord.room_config.use_pid_control)
        self.assertFalse(coord.room_config.use_hvac_off_for_low_temp)
        self.assertIsInstance(coord.heating_controller, PIDHeatingController)

    def test_room_explicit_moes_hvac_overrides_hub_sonoff_pid(self):
        """Room with explicit moes_hvac (e.g. WC) overrides hub sonoff_pid default."""
        from custom_components.tadiy.const import (
            CONF_DEFAULT_TRV_MODE,
            CONF_USE_HVAC_OFF_FOR_LOW_TEMP,
            CONF_USE_PID_CONTROL,
        )
        from custom_components.tadiy.coordinator import TaDIYRoomCoordinator
        from custom_components.tadiy.core.control import (
            HeatingController,
            PIDHeatingController,
        )

        hass = MagicMock()
        hub = MagicMock()
        hub.global_settings = {CONF_DEFAULT_TRV_MODE: "sonoff_pid"}
        room_data = {
            "name": "WC",
            "trv_entities": ["climate.wc_heizung"],
            "main_temp_sensor": "sensor.wc_temperature",
            "trv_mode": "moes_hvac",
            CONF_USE_PID_CONTROL: False,
            CONF_USE_HVAC_OFF_FOR_LOW_TEMP: True,
        }
        coord = TaDIYRoomCoordinator(hass, "room_wc", room_data, hub)
        self.assertFalse(coord.room_config.use_pid_control)
        self.assertTrue(coord.room_config.use_hvac_off_for_low_temp)
        self.assertIsInstance(coord.heating_controller, HeatingController)
        self.assertNotIsInstance(coord.heating_controller, PIDHeatingController)


if __name__ == "__main__":
    unittest.main()
