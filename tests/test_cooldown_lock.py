"""Tests for pre-setback cool-down lock logic."""

from __future__ import annotations

import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def _install_stubs() -> None:
    if "homeassistant" in sys.modules:
        return
    sys.modules["homeassistant"] = types.ModuleType("homeassistant")
    sys.modules["homeassistant.util"] = types.ModuleType("homeassistant.util")
    ha_dt = types.ModuleType("homeassistant.util.dt")
    ha_dt.now = lambda: datetime(2026, 12, 2, 21, 45, 0, tzinfo=timezone.utc)
    sys.modules["homeassistant.util.dt"] = ha_dt


_install_stubs()

from custom_components.tadiy.core.control import evaluate_cooldown_lock  # noqa: E402


class TestCooldownLock(unittest.TestCase):
    """Unit tests for evaluate_cooldown_lock."""

    def setUp(self) -> None:
        self.now = datetime(2026, 12, 2, 21, 45, 0, tzinfo=timezone.utc)

    def test_locks_within_20_min_before_setback(self) -> None:
        reason = evaluate_cooldown_lock(
            fused_temp=20.5,
            final_target=21.5,
            next_change=(self.now + timedelta(minutes=15), 17.5),
            now_local=self.now,
        )
        self.assertIsNotNone(reason)
        self.assertIn("Cool-down-Sperre", reason)
        self.assertIn("22:00", reason)

    def test_does_not_lock_more_than_20_min_before_setback(self) -> None:
        reason = evaluate_cooldown_lock(
            fused_temp=20.5,
            final_target=21.5,
            next_change=(self.now + timedelta(minutes=25), 17.5),
            now_local=self.now,
        )
        self.assertIsNone(reason)

    def test_does_not_lock_when_room_below_upcoming_target(self) -> None:
        reason = evaluate_cooldown_lock(
            fused_temp=17.0,
            final_target=21.5,
            next_change=(self.now + timedelta(minutes=10), 17.5),
            now_local=self.now,
        )
        self.assertIsNone(reason)

    def test_does_not_lock_when_next_block_is_warmer(self) -> None:
        reason = evaluate_cooldown_lock(
            fused_temp=19.0,
            final_target=20.0,
            next_change=(self.now + timedelta(minutes=10), 22.0),
            now_local=self.now,
        )
        self.assertIsNone(reason)


if __name__ == "__main__":
    unittest.main()
