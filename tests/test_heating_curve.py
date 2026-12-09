"""Tests for room-side weather-compensated HeatingCurve."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from custom_components.tadiy.core.heating_curve import (  # noqa: E402
    HeatingCurve,
    HeatingCurveConfig,
)


class TestHeatingCurve(unittest.TestCase):
    """Unit tests for HeatingCurve."""

    def test_default_slope_gives_subtle_winter_boost(self) -> None:
        curve = HeatingCurve(HeatingCurveConfig(curve_slope=0.5))
        # At reference 10°C: no shift
        self.assertEqual(curve.calculate_target(10.0, 21.0), 21.0)
        # At 0°C: +0.3°C
        self.assertEqual(curve.calculate_target(0.0, 21.0), 21.3)
        # At -10°C: +0.6°C (never +5°C)
        self.assertEqual(curve.calculate_target(-10.0, 21.0), 21.6)

    def test_clamped_at_extreme_temperatures(self) -> None:
        curve = HeatingCurve(HeatingCurveConfig(curve_slope=2.0))
        # Positive boost capped at +1.0°C
        self.assertEqual(curve.calculate_target(-20.0, 21.0), 22.0)
        # Negative setback capped at -0.5°C
        self.assertEqual(curve.calculate_target(25.0, 21.0), 20.5)


if __name__ == "__main__":
    unittest.main()
