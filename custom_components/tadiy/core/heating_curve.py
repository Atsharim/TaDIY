"""Weather-compensated heating curve for TaDIY."""

from __future__ import annotations

import logging
from dataclasses import dataclass

_LOGGER = logging.getLogger(__name__)


@dataclass
class HeatingCurveConfig:
    """Configuration for weather-compensated room comfort curve."""

    outdoor_reference_temp: float = 10.0
    indoor_target_temp: float = 21.0
    curve_slope: float = 0.5
    min_indoor_target: float = 15.0
    max_indoor_target: float = 24.0
    max_positive_boost: float = 1.0
    max_negative_setback: float = 0.5


class HeatingCurve:
    """Weather-compensated heating curve calculator."""

    def __init__(self, config: HeatingCurveConfig | None = None) -> None:
        """Initialize heating curve.

        Args:
            config: Heating curve configuration
        """
        self.config = config or HeatingCurveConfig()

    def calculate_target(
        self,
        outdoor_temp: float,
        base_target: float,
    ) -> float:
        """Calculate weather-compensated target temperature.

        Args:
            outdoor_temp: Current outdoor temperature (°C)
            base_target: Base target from schedule (°C)

        Returns:
            Adjusted target temperature (°C)
        """
        # Room-side weather compensation (DIN EN 12831 comfort correction):
        # Scales curve_slope (0.1..2.0, default 0.5) to ~0.03 °C per °C below 10 °C
        # and clamps to [-0.5, +1.0] °C so winter frost adds subtle wall-radiation
        # compensation without overheating or underheating in mild weather.
        outdoor_delta = outdoor_temp - self.config.outdoor_reference_temp
        raw_adjustment = -0.06 * self.config.curve_slope * outdoor_delta
        target_adjustment = max(
            -self.config.max_negative_setback,
            min(self.config.max_positive_boost, raw_adjustment),
        )

        adjusted_target = base_target + target_adjustment

        adjusted_target = max(
            self.config.min_indoor_target,
            min(self.config.max_indoor_target, adjusted_target),
        )

        _LOGGER.debug(
            "Heating curve: outdoor=%.1f°C, base_target=%.1f°C, "
            "adjustment=%.1f°C, final=%.1f°C",
            outdoor_temp,
            base_target,
            target_adjustment,
            adjusted_target,
        )

        return round(adjusted_target, 1)

    def get_curve_points(
        self, outdoor_range: tuple[float, float]
    ) -> list[tuple[float, float]]:
        """Generate heating curve points for visualization.

        Args:
            outdoor_range: (min_outdoor, max_outdoor) in °C

        Returns:
            List of (outdoor_temp, indoor_target) tuples
        """
        min_outdoor, max_outdoor = outdoor_range
        points = []

        for outdoor in range(int(min_outdoor), int(max_outdoor) + 1):
            indoor = self.calculate_target(
                float(outdoor),
                self.config.indoor_target_temp,
            )
            points.append((outdoor, indoor))

        return points
