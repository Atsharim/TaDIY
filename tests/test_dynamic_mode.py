"""Tests for DynamicModeManager (night routine, alarm preheat, room device activity)."""

from __future__ import annotations

import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def _install_stubs() -> None:
    if "homeassistant" in sys.modules:
        return
    sys.modules["homeassistant"] = types.ModuleType("homeassistant")
    ha_core = types.ModuleType("homeassistant.core")
    ha_core.HomeAssistant = object
    sys.modules["homeassistant.core"] = ha_core
    sys.modules["homeassistant.util"] = types.ModuleType("homeassistant.util")
    ha_dt = types.ModuleType("homeassistant.util.dt")
    ha_dt.now = lambda: datetime(2026, 12, 2, 22, 0, 0, tzinfo=timezone.utc)
    sys.modules["homeassistant.util.dt"] = ha_dt


_install_stubs()

from custom_components.tadiy.core.dynamic_mode import (
    DynamicHubConfig,
    DynamicModeManager,
)


class TestDynamicModeManager(unittest.TestCase):
    """Verify night routine, guest lock, alarm preheat, and room device activity."""

    def _make_hass(self, state_map: dict[str, str]) -> MagicMock:
        hass = MagicMock()
        hass.states.get.side_effect = (
            lambda eid: types.SimpleNamespace(state=state_map[eid])
            if eid in state_map
            else None
        )
        return hass

    def test_night_routine_activates_when_all_devices_off_after_confirm(self) -> None:
        states = {
            "media_player.tv": "off",
            "binary_sensor.buero_pc": "off",
            "media_player.musik": "paused",
            "input_boolean.gaeste": "off",
        }
        cfg = DynamicHubConfig(
            enabled=True,
            tv_entities=["media_player.tv"],
            office_entities=["binary_sensor.buero_pc"],
            music_entities=["media_player.musik"],
            guest_entities=["input_boolean.gaeste"],
            night_confirm_minutes=10,
            night_temp=17.5,
        )
        mgr = DynamicModeManager(self._make_hass(states), cfg)
        t0 = datetime(2026, 12, 2, 22, 0, 0, tzinfo=timezone.utc)

        # First check: confirming (0 min < 10 min)
        res1 = mgr.evaluate_room("Wohnzimmer", 22.0, now=t0)
        self.assertEqual(res1.state, "inactive")

        # After 11 minutes: night routine activates
        res2 = mgr.evaluate_room(
            "Wohnzimmer", 22.0, now=t0 + timedelta(minutes=11)
        )
        self.assertEqual(res2.state, "night")
        self.assertEqual(res2.target_override, 17.5)

    def test_guests_or_tv_prevent_night_routine(self) -> None:
        states = {
            "media_player.tv": "playing",
            "input_boolean.gaeste": "off",
        }
        cfg = DynamicHubConfig(
            enabled=True,
            tv_entities=["media_player.tv"],
            guest_entities=["input_boolean.gaeste"],
            night_confirm_minutes=0,
        )
        mgr = DynamicModeManager(self._make_hass(states), cfg)
        t0 = datetime(2026, 12, 2, 23, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(mgr.evaluate_room("Wohnzimmer", 22.0, now=t0).state, "inactive")

        states["media_player.tv"] = "off"
        states["input_boolean.gaeste"] = "on"
        self.assertEqual(mgr.evaluate_room("Wohnzimmer", 22.0, now=t0).state, "inactive")

    def test_alarm_preheat_wakes_room_before_alarm(self) -> None:
        t0 = datetime(2026, 12, 3, 5, 30, 0, tzinfo=timezone.utc)
        alarm = (t0 + timedelta(minutes=30)).isoformat()
        states = {"sensor.wecker": alarm, "media_player.tv": "off"}
        cfg = DynamicHubConfig(
            enabled=True,
            tv_entities=["media_player.tv"],
            alarm_entity="sensor.wecker",
            alarm_preheat_minutes=45,
        )
        mgr = DynamicModeManager(self._make_hass(states), cfg)
        res = mgr.evaluate_room(
            "Bad", 18.0, comfort_temp=21.5, now=t0
        )
        self.assertEqual(res.state, "alarm_preheat")
        self.assertEqual(res.target_override, 21.5)

    def test_room_device_power_sensor_boosts_and_cools_after_idle(self) -> None:
        states = {"sensor.buero_pc_watt": "65.0"}
        cfg = DynamicHubConfig(enabled=True, night_start_hour=22, night_end_hour=6)
        mgr = DynamicModeManager(self._make_hass(states), cfg)
        t0 = datetime(2026, 12, 2, 11, 0, 0, tzinfo=timezone.utc)

        # PC on (65W >= 15W) -> comfort boost
        res_on = mgr.evaluate_room(
            "Buero",
            18.0,
            activity_entities=["sensor.buero_pc_watt"],
            comfort_temp=21.5,
            eco_temp=18.0,
            idle_timeout_minutes=15,
            now=t0,
        )
        self.assertEqual(res_on.state, "activity_on")
        self.assertEqual(res_on.target_override, 21.5)

        # PC off -> still within 15 min grace
        states["sensor.buero_pc_watt"] = "2.0"
        res_grace = mgr.evaluate_room(
            "Buero",
            20.0,
            activity_entities=["sensor.buero_pc_watt"],
            comfort_temp=21.5,
            eco_temp=18.0,
            idle_timeout_minutes=15,
            now=t0 + timedelta(minutes=10),
        )
        self.assertEqual(res_grace.state, "inactive")

        # Past 15 min grace -> eco setback
        res_idle = mgr.evaluate_room(
            "Buero",
            20.0,
            activity_entities=["sensor.buero_pc_watt"],
            comfort_temp=21.5,
            eco_temp=18.0,
            idle_timeout_minutes=15,
            now=t0 + timedelta(minutes=20),
        )
        self.assertEqual(res_idle.state, "activity_idle")
        self.assertEqual(res_idle.target_override, 18.0)


if __name__ == "__main__":
    unittest.main()
