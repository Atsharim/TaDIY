"""Tests for holiday mode (weekend schedule) and post-window house setback."""

from __future__ import annotations

import asyncio
import sys
import types
import unittest
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def _ensure_ha_stubs() -> None:
    try:
        import homeassistant.util.dt  # noqa: F401
    except ImportError:
        sys.modules.setdefault("homeassistant", types.ModuleType("homeassistant"))
        sys.modules.setdefault("homeassistant.util", types.ModuleType("homeassistant.util"))
        dt_mod = types.ModuleType("homeassistant.util.dt")
        dt_mod.now = lambda: datetime(2026, 12, 28, 10, 0, 0, tzinfo=timezone.utc)
        dt_mod.utcnow = lambda: datetime(2026, 12, 28, 10, 0, 0, tzinfo=timezone.utc)
        dt_mod.as_utc = lambda d: d
        dt_mod.as_local = lambda d: d
        sys.modules["homeassistant.util.dt"] = dt_mod


_ensure_ha_stubs()

from custom_components.tadiy.const import (  # noqa: E402
    DEFAULT_HUB_MODES,
    HUB_MODE_HOLIDAY,
    HUB_MODE_NORMAL,
)
from custom_components.tadiy.core.schedule_model import (  # noqa: E402
    DaySchedule,
    RoomSchedule,
    ScheduleBlock,
)
from custom_components.tadiy.schedule_storage import ScheduleStorageManager  # noqa: E402


class TestHolidayAndPostWindowSetback(unittest.TestCase):
    """Unit tests for HUB_MODE_HOLIDAY and post-ventilation house setback."""

    def test_holiday_mode_in_defaults_and_uses_weekend_schedule(self) -> None:
        self.assertIn(HUB_MODE_HOLIDAY, DEFAULT_HUB_MODES)
        self.assertEqual(ScheduleStorageManager.get_mode_schedule_types(HUB_MODE_HOLIDAY), [])
        self.assertFalse(ScheduleStorageManager.mode_requires_schedule(HUB_MODE_HOLIDAY))

        weekday = DaySchedule(
            schedule_type="weekday",
            blocks=[
                ScheduleBlock(time(0, 0), 18.0),
                ScheduleBlock(time(17, 0), 21.5),
            ],
        )
        weekend = DaySchedule(
            schedule_type="weekend",
            blocks=[
                ScheduleBlock(time(0, 0), 18.0),
                ScheduleBlock(time(9, 0), 22.0),
            ],
        )
        sched = RoomSchedule(
            room_name="Wohnzimmer",
            normal_weekday=weekday,
            normal_weekend=weekend,
        )
        # Monday 10:00 in holiday mode must select weekend schedule
        monday = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
        chosen = sched.get_schedule_for_mode(HUB_MODE_HOLIDAY, monday)
        self.assertIs(chosen, weekend)
        self.assertEqual(chosen.get_temperature(monday.time(), 12.0), 22.0)

    def test_holiday_set_and_auto_reset_and_post_window_setback(self) -> None:
        from custom_components.tadiy.coordinator import TaDIYHubCoordinator

        hub = object.__new__(TaDIYHubCoordinator)
        hub.custom_modes = list(DEFAULT_HUB_MODES)
        hub.hub_mode = HUB_MODE_NORMAL
        hub.data = {}
        hub._homeoffice_started_date = None
        hub._homeoffice_started_time = None
        hub._holiday_until = None
        hub.mode_changed_at = None
        hub._hub_mode_set_at = None
        hub._clear_all_room_overrides = MagicMock()
        hub.async_update_listeners = MagicMock()
        hub.async_save_schedules = AsyncMock()
        hub.window_neighbor_setback_enabled = True
        hub.window_post_close_setback_minutes = 15
        hub._last_window_closed_at = None

        now_utc = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
        with patch("custom_components.tadiy.coordinator.dt_util.now", return_value=now_utc), patch(
            "custom_components.tadiy.coordinator.dt_util.utcnow", return_value=now_utc
        ):
            # 1-day holiday ends today
            asyncio.run(hub.async_set_holiday(enabled=True, days=1))
            self.assertEqual(hub.hub_mode, HUB_MODE_HOLIDAY)
            self.assertEqual(hub._holiday_until, date(2026, 12, 28))

            # 3-day holiday ends 2026-12-30
            asyncio.run(hub.async_set_holiday(enabled=True, days=3))
            self.assertEqual(hub._holiday_until, date(2026, 12, 30))

            # Disable holiday resets to normal
            asyncio.run(hub.async_set_holiday(enabled=False))
            self.assertEqual(hub.hub_mode, HUB_MODE_NORMAL)
            self.assertIsNone(hub._holiday_until)

            # Post-window setback active for 15 min after window closes
            hub.record_window_closed("Buero")
            self.assertTrue(hub.is_post_window_setback_active())

        later = now_utc + timedelta(minutes=16)
        with patch("custom_components.tadiy.coordinator.dt_util.utcnow", return_value=later):
            self.assertFalse(hub.is_post_window_setback_active())


if __name__ == "__main__":
    unittest.main()
