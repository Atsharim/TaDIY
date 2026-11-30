"""Long-running thermal room + TRV heating simulation tests for TaDIY."""

from __future__ import annotations

import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def _install_stubs() -> None:
    if "homeassistant" in sys.modules:
        return
    ha = types.ModuleType("homeassistant")
    sys.modules["homeassistant"] = ha

    ha_core = types.ModuleType("homeassistant.core")
    ha_core.HomeAssistant = object
    ha_core.Context = type("Context", (), {"__init__": lambda self, **kw: None})
    ha_core.callback = lambda fn: fn
    sys.modules["homeassistant.core"] = ha_core

    ha_util = types.ModuleType("homeassistant.util")
    sys.modules["homeassistant.util"] = ha_util

    ha_dt = types.ModuleType("homeassistant.util.dt")
    _now = [datetime(2026, 11, 30, 14, 0, 0, tzinfo=timezone.utc)]
    ha_dt.utcnow = lambda: _now[0]
    ha_dt.now = lambda: _now[0]
    ha_dt.as_local = lambda dt: dt
    ha_dt._set_now = lambda dt: _now.__setitem__(0, dt)
    sys.modules["homeassistant.util.dt"] = ha_dt

    for mod_name in (
        "homeassistant.config_entries",
        "homeassistant.const",
        "homeassistant.exceptions",
        "homeassistant.helpers",
        "homeassistant.helpers.event",
        "homeassistant.helpers.storage",
        "homeassistant.helpers.update_coordinator",
    ):
        sys.modules[mod_name] = types.ModuleType(mod_name)

    sys.modules["homeassistant.helpers.update_coordinator"].DataUpdateCoordinator = object
    sys.modules["homeassistant.helpers.update_coordinator"].UpdateFailed = Exception


_install_stubs()

import homeassistant.util.dt as dt_util
from custom_components.tadiy.core.calibration import CalibrationManager
from custom_components.tadiy.core.control import HeatingController
from custom_components.tadiy.core.sensor_manager import SensorManager
from custom_components.tadiy.core.trv_manager import TrvManager


class TestHeatingSimulation(unittest.IsolatedAsyncioTestCase):
    """Simulate a 4-hour heating cycle with radiator heat-up, TRV PID, and sensor dropout."""

    async def test_4h_room_heatup_and_hold_no_starvation_no_spikes(self) -> None:
        """Room heats up reliably to 21.0°C without TRV starving in idle or dropping to uncalibrated spikes."""
        room_temp = 18.0
        trv_temp = 18.4
        outdoor_temp = 2.0
        trv_target = 18.0
        trv_hvac = "heat"
        radiator_power = 0.0  # 0..1 valve opening

        cal_mgr = CalibrationManager()
        controller = HeatingController(hysteresis=0.4)

        sent_targets: list[float] = []

        hass = MagicMock()
        hass.services = MagicMock()

        async def _fake_call(domain, service, data, **kwargs):
            nonlocal trv_target, trv_hvac
            if service == "set_temperature":
                trv_target = float(data["temperature"])
                sent_targets.append(trv_target)
            elif service == "set_hvac_mode":
                trv_hvac = data["hvac_mode"]

        hass.services.async_call = AsyncMock(side_effect=_fake_call)

        def _get_state(entity_id):
            s = MagicMock()
            s.state = trv_hvac
            s.attributes = {
                "temperature": trv_target,
                "current_temperature": None if trv_temp is None else round(trv_temp, 1),
                "hvac_modes": ["heat", "off"],
            }
            return s

        hass.states.get = _get_state

        coord = MagicMock()
        coord.hass = hass
        coord.room_config = MagicMock()
        coord.room_config.trv_entity_ids = ["climate.sim_trv"]
        coord.room_config.trv_hvac_modes = ["heat", "off"]
        coord.room_config.use_hvac_off_for_low_temp = False
        coord.room_config.target_temp_step = 0.5
        coord.room_config.trv_min_temp = 5.0
        coord.room_config.trv_max_temp = 35.0
        coord.room_config.max_temp = 35.0
        coord.hub_coordinator = MagicMock()
        coord.hub_coordinator.get_frost_protection_temp.return_value = 12.0
        coord.calibration_manager = cal_mgr
        coord.get_current_temperature = lambda: round(room_temp, 2)
        coord._last_trv_targets = {}

        trv_mgr = TrvManager(coord)

        start = datetime(2026, 11, 30, 14, 0, 0, tzinfo=timezone.utc)
        target_room = 21.0
        sim_now = [start]
        room_temps: list[float] = []

        with (
            patch.object(dt_util, "utcnow", side_effect=lambda: sim_now[0]),
            patch.object(dt_util, "now", side_effect=lambda: sim_now[0]),
        ):
            # Simulate 240 steps of 1 minute (4 hours)
            for step in range(240):
                sim_now[0] = start + timedelta(minutes=step)

                # Inject a 2-minute TRV sensor dropout at minute 90-91
                saved_trv_temp = trv_temp
                if step in (90, 91):
                    trv_temp = None

                should_heat, _ = controller.should_heat(room_temp, target_room)
                await trv_mgr.apply_target(target_room, should_heat=should_heat)

                if step in (90, 91):
                    trv_temp = saved_trv_temp

                # Simulated Sonoff TRV internal PID valve behavior:
                # Opens proportionally when trv_target > trv_temp; closes when trv_target <= trv_temp
                diff_trv = trv_target - trv_temp
                if diff_trv <= 0.0:
                    valve = 0.0
                elif diff_trv < 1.0:
                    valve = diff_trv * 0.4
                else:
                    valve = min(1.0, 0.4 + (diff_trv - 1.0) * 0.4)

                radiator_power = 0.7 * radiator_power + 0.3 * valve

                # Thermal physics per minute:
                # Heat loss to outside + heat gain from radiator
                room_temp += radiator_power * 0.065 - (room_temp - outdoor_temp) * 0.0012
                # TRV sits next to radiator so it heats up much faster (+8°C over room at full power)
                trv_equilibrium = room_temp + radiator_power * 8.0
                trv_temp += (trv_equilibrium - trv_temp) * 0.25

                room_temps.append(room_temp)

        # 1. Room must reach target 21.0°C well within 4 hours and stay comfortable
        self.assertGreaterEqual(max(room_temps), 20.9)
        self.assertGreaterEqual(room_temps[-1], 20.5)
        self.assertLessEqual(max(room_temps), 21.8)

        # 2. During the sensor dropout at step 90-91 (when offset is already ~+6°C),
        # TRV target must NOT spike down to uncalibrated 21.0°C!
        self.assertTrue(
            all(t >= 23.0 for t in sent_targets[10:]),
            f"Unexpected downward spike in TRV targets: {sent_targets[10:]}",
        )

    def test_sensor_manager_holds_ema_during_brief_dropout(self) -> None:
        """Brief main sensor unavailable (<60s) holds EMA instead of jumping to hot TRV fallback."""
        coord = MagicMock()
        coord.room_config.main_temp_sensor_id = "sensor.room_temp"
        coord.room_config.trv_entity_ids = ["climate.hot_trv"]
        coord.room_config.window_sensor_ids = []

        states = {
            "sensor.room_temp": types.SimpleNamespace(state="20.0", attributes={}),
            "climate.hot_trv": types.SimpleNamespace(
                state="heat", attributes={"current_temperature": 27.6}
            ),
        }
        coord.hass = MagicMock()
        coord.hass.states.get.side_effect = states.get

        mgr = SensorManager(coord)
        first = mgr.get_fused_temperature()
        self.assertIsNotNone(first)
        self.assertLess(first, 21.0)

        # Simulate brief MQTT/Zigbee reconnect
        states["sensor.room_temp"] = types.SimpleNamespace(
            state="unavailable", attributes={}
        )
        during_dropout = mgr.get_fused_temperature()
        self.assertEqual(during_dropout, first)


if __name__ == "__main__":
    unittest.main()
