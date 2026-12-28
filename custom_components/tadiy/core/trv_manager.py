"""TRV management logic for TaDIY.

Features:
- Update lock to prevent race conditions
- Context tracking for echo detection
- Last commanded state tracking
- Minimum command interval to avoid TRV flooding
- Detailed debug logging of all TRV commands
"""

from __future__ import annotations

import asyncio
from collections import deque
import logging
from datetime import datetime
from typing import Any

from homeassistant.core import Context
from homeassistant.util import dt as dt_util

from .trv_profiles import TRVProfile, detect_trv_profile, get_profile

_LOGGER = logging.getLogger(__package__)

# Minimum interval between command batches to the same TRV.
# Prevents flooding when nothing has actually changed.
MIN_COMMAND_INTERVAL_SECONDS: int = 180


def _round_to_step(value: float, step: float = 0.5) -> float:
    """Round a temperature value to the nearest TRV step.

    Prevents phantom commands from floating-point drift after calibration.
    Inspired by better_thermostat round_by_step pattern.
    """
    return round(round(value / step) * step, 1)


class TrvManager:
    """Handles communication with TRV devices for a room.

    Features:
    - _update_lock: Prevents concurrent updates to TRVs
    - _last_command_context: Context for echo detection
    - _last_commanded: Tracks what we last commanded to each TRV
    - Minimum command interval to avoid TRV flooding
    """

    def __init__(self, coordinator: Any) -> None:
        """Initialize the TRV manager."""
        self.coordinator = coordinator
        self.hass = coordinator.hass

        # Update lock prevents race conditions
        self._update_lock = asyncio.Lock()

        # Context for echo detection
        self._last_command_context: Context | None = None
        self._recent_command_context_ids: deque[str] = deque(maxlen=32)

        # Track last commanded state per TRV for drift detection
        self._last_commanded: dict[str, dict[str, Any]] = {}
        self._last_command_time: datetime | None = None

        # Track the last *applied* target/mode to skip redundant commands
        self._last_applied_target: float | None = None
        self._last_applied_should_heat: bool | None = None
        self._last_applied_safety_override = False

        # Cached TRV profiles (detected once, reused)
        self._trv_profiles: dict[str, TRVProfile] = {}

        # Firmware revert lockout: maps TRV entity_id -> target that caused the loop.
        # Only that target is suppressed; new targets (schedule/window) go through.
        self._locked_out_trvs: dict[str, float] = {}

    def _debug(self, message: str, *args: Any) -> None:
        """Log TRV debug message using coordinator's logger."""
        if hasattr(self.coordinator, "debug"):
            self.coordinator.debug("trv", message, *args)

    def is_own_context(self, context: Context | None) -> bool:
        """Recognize delayed replies to recent command batches."""
        return context is not None and (
            context.id in self._recent_command_context_ids
            or context.parent_id in self._recent_command_context_ids
        )

    def set_lockout(self, trv_id: str, target: float) -> None:
        """Lock out a TRV from re-sending the same target (firmware revert protection).

        Only the conflicting target is suppressed. If TaDIY calculates a
        different target (schedule change, window open, mode change), the
        command goes through despite the lockout.
        """
        self._locked_out_trvs[trv_id] = target
        self._debug(
            "%s: Firmware revert lockout ACTIVATED for target %.1f", trv_id, target
        )

    def clear_lockout(self, trv_id: str) -> None:
        """Clear lockout for a TRV."""
        self._locked_out_trvs.pop(trv_id, None)
        self._debug("%s: Firmware revert lockout CLEARED", trv_id)

    def clear_all_lockouts(self) -> None:
        """Clear all TRV lockouts (e.g., on mode change)."""
        if self._locked_out_trvs:
            self._debug(
                "Clearing all firmware revert lockouts: %s",
                list(self._locked_out_trvs.keys()),
            )
            self._locked_out_trvs.clear()

    def is_locked_out(self, trv_id: str) -> bool:
        """Check if a TRV is locked out from receiving commands."""
        return trv_id in self._locked_out_trvs

    def get_trv_profile(self, trv_id: str) -> TRVProfile:
        """Get (or auto-detect) the TRV profile for an entity."""
        if trv_id not in self._trv_profiles:
            state = self.hass.states.get(trv_id)
            profile_name = detect_trv_profile(trv_id, state)
            self._trv_profiles[trv_id] = get_profile(profile_name)
            self._debug(
                "%s: Detected TRV profile '%s' (%s)",
                trv_id,
                profile_name,
                self._trv_profiles[trv_id].manufacturer,
            )
        return self._trv_profiles[trv_id]

    def get_last_commanded(self, trv_id: str) -> dict[str, Any] | None:
        """Get last commanded state for a TRV."""
        return self._last_commanded.get(trv_id)

    def get_current_trv_state(self) -> dict[str, Any]:
        """Get summarized state of all TRVs in the room."""
        config = self.coordinator.room_config
        trv_entity_ids = config.trv_entity_ids

        all_targets = []
        all_modes = []

        for trv_id in trv_entity_ids:
            state = self.hass.states.get(trv_id)
            if state:
                target = state.attributes.get("temperature")
                if target is not None:
                    all_targets.append(float(target))
                all_modes.append(state.state)

        # Determine consolidated mode
        # If any TRV is in heat mode, the room is "heating"
        mode = "heat" if "heat" in all_modes else "off"

        # Primary target for display
        primary_target = all_targets[0] if all_targets else 20.0

        return {
            "mode": mode,
            "target": primary_target,
            "all_targets": all_targets,
            "all_modes": all_modes,
        }

    async def apply_target(
        self,
        target: float,
        should_heat: bool | None = None,
        *,
        safety_override: bool = False,
    ) -> None:
        """Apply target temperature and HVAC mode to all TRVs.

        Skips redundant commands when target and mode are unchanged,
        and enforces a minimum interval between command batches.
        """
        async with self._update_lock:
            # Skip if nothing changed since last apply
            if (
                self._last_applied_target is not None
                and abs(target - self._last_applied_target) < 0.1
                and self._last_applied_should_heat == should_heat
                and self._last_applied_safety_override == safety_override
            ):
                # Do not suppress if a TRV reports an implausible low target (< trv_min, e.g. Moes 1.5°C wake-up echo)
                trv_min = self.coordinator.room_config.trv_min_temp
                has_implausible_trv = False
                if isinstance(trv_min, (int, float)):
                    for trv_id in self.coordinator.room_config.trv_entity_ids:
                        st = self.hass.states.get(trv_id)
                        t_attr = st.attributes.get("temperature") if st else None
                        if isinstance(t_attr, (int, float)) and t_attr < trv_min:
                            has_implausible_trv = True
                            break

                # Enforce minimum interval even for "same" state
                if not has_implausible_trv and self._last_command_time is not None:
                    elapsed = (
                        dt_util.utcnow() - self._last_command_time
                    ).total_seconds()
                    if elapsed < MIN_COMMAND_INTERVAL_SECONDS:
                        self._debug(
                            "Skipping redundant command (target=%.1f, heat=%s, %ds ago)",
                            target,
                            should_heat,
                            int(elapsed),
                        )
                        return

            applied = await self._apply_target_locked(
                target, should_heat, safety_override=safety_override
            )
            self._last_applied_target = target if applied else None
            self._last_applied_should_heat = should_heat
            self._last_applied_safety_override = safety_override

    async def _apply_target_locked(
        self, target: float, should_heat: bool | None, *, safety_override: bool = False
    ) -> bool:
        """Apply a batch and report whether an eligible device needs a retry."""
        applied = True
        config = self.coordinator.room_config
        frost_temp = (
            self.coordinator.hub_coordinator.get_frost_protection_temp()
            if self.coordinator.hub_coordinator
            else 5.0
        )

        # Create new context for this command batch (for echo detection)
        self._last_command_context = Context()
        self._recent_command_context_ids.append(self._last_command_context.id)
        self._last_command_time = dt_util.utcnow()

        trv_count = len(config.trv_entity_ids)
        self._debug(
            "Applying target %.1f to %d TRV(s) | should_heat=%s | use_hvac_off=%s | frost=%.1f",
            target,
            trv_count,
            should_heat,
            config.use_hvac_off_for_low_temp,
            frost_temp,
        )

        for trv_id in config.trv_entity_ids:
            try:
                # Firmware revert lockout: only suppress the SAME target
                # that caused the loop. New targets (window/schedule) go through.
                if not safety_override and trv_id in self._locked_out_trvs:
                    lockout_target = self._locked_out_trvs[trv_id]
                    if abs(target - lockout_target) < 1.0:
                        self._debug(
                            "%s: SKIPPED - firmware revert lockout "
                            "(target %.1f unchanged from lockout %.1f)",
                            trv_id,
                            target,
                            lockout_target,
                        )
                        continue
                    self._debug(
                        "%s: Lockout active but target changed "
                        "(%.1f -> %.1f), allowing command",
                        trv_id,
                        lockout_target,
                        target,
                    )

                state = self.hass.states.get(trv_id)
                if not state or state.state in ("unavailable", "unknown"):
                    applied = False
                    _LOGGER.warning("TRV %s: State unavailable, skipping", trv_id)
                    self._debug("%s: SKIPPED - state unavailable", trv_id)
                    continue

                profile = self.get_trv_profile(trv_id)
                current_hvac = state.state
                current_temp = state.attributes.get("temperature")
                trv_target = target

                # Get supported HVAC modes
                # Priority: 1) User-configured modes, 2) Device state, 3) Fallback
                if config.trv_hvac_modes is not None:
                    # User has explicitly configured HVAC modes for this room
                    supported_modes = config.trv_hvac_modes
                    self._debug(
                        "%s: Using user-configured HVAC modes: %s",
                        trv_id,
                        supported_modes,
                    )
                else:
                    # Auto-detect from device state (this is the authoritative source)
                    supported_modes = state.attributes.get(
                        "hvac_modes", ["heat", "off"]
                    )
                    self._debug(
                        "%s: Using device-reported HVAC modes: %s",
                        trv_id,
                        supported_modes,
                    )

                # Determine desired HVAC mode
                if config.use_hvac_off_for_low_temp:
                    # User wants to use HVAC "off" mode to stop heating
                    if safety_override and should_heat is True:
                        desired_hvac = "heat"
                    elif trv_target <= frost_temp:
                        desired_hvac = "off"
                    elif should_heat is not None:
                        desired_hvac = "heat" if should_heat else "off"
                    else:
                        desired_hvac = "heat"
                else:
                    # User does NOT want HVAC mode changes
                    # Always stay in "heat" mode, control via temperature only
                    desired_hvac = "heat"
                    if should_heat is False:
                        # HeatingController / hysteresis / window / off-mode decided heating must stop.
                        # For TRVs controlled by temperature (e.g. Sonoff with native PID), keep genuine room target
                        # without radiator calibration boost so the TRV's native PID modulates closed
                        # while retaining the correct setpoint on the display (avoiding slam down to 5°C).
                        self._debug(
                            "%s: should_heat=False (use_hvac_off=False), "
                            "holding unboosted target %.1f (native PID valve modulation)",
                            trv_id,
                            trv_target,
                        )

                # Fallback: if TRV doesn't support the desired HVAC mode,
                # use temperature-based control instead
                if desired_hvac not in supported_modes:
                    self._debug(
                        "%s: HVAC '%s' not supported (available: %s), using temp fallback",
                        trv_id,
                        desired_hvac,
                        supported_modes,
                    )
                    if desired_hvac == "off":
                        # Can't turn off via HVAC mode — set to minimum temp
                        desired_hvac = "heat"
                        trv_target = profile.min_temp
                else:
                    self._debug(
                        "%s: HVAC mode '%s' is supported",
                        trv_id,
                        desired_hvac,
                    )

                # Get room temp from coordinator
                room_temp = self.coordinator.get_current_temperature()

                # Get TRV's internal sensor temp
                trv_temp = state.attributes.get("current_temperature")
                if trv_temp is not None:
                    try:
                        trv_temp = float(trv_temp)
                    except (ValueError, TypeError):
                        trv_temp = None

                # Calculate calibrated target
                calibrated = trv_target
                calibration_offset = 0.0

                # Get configured step size
                temp_step = config.target_temp_step

                # Apply calibration consistently to avoid spikes when sensors drop out
                # or when switching between heating and idle on temperature-controlled TRVs.
                cal_mgr = getattr(self.coordinator, "calibration_manager", None)
                if (
                    not safety_override
                    and cal_mgr is not None
                    and hasattr(cal_mgr, "get_calibrated_target")
                ):
                    raw_cal = cal_mgr.get_calibrated_target(
                        trv_id,
                        trv_target,
                        room_temp if should_heat is not False else None,
                        trv_temp if should_heat is not False else None,
                        max_temp=config.max_temp
                        if isinstance(getattr(config, "max_temp", None), (int, float))
                        else 30.0,
                        min_step=temp_step,
                    )
                    if isinstance(raw_cal, (int, float)):
                        calibrated = float(raw_cal)
                        # Fehlerursache: Im Standard-Modus schob trv_temp + 2.5/+1.5/+1.0 den
                        # TRV-Sollwert am heißen Heizkörper auf 30°C hoch (Überschwinger),
                        # während trv_temp - 1.0 beim Abschalten das Ventil nicht sicher schloss
                        # (Nachheizen / valve_stuck_open).
                        if (
                            should_heat is True
                            and isinstance(room_temp, (int, float))
                            and isinstance(trv_temp, (int, float))
                        ):
                            deficit = trv_target - room_temp
                            if deficit >= 1.5:
                                calibrated = max(calibrated, trv_temp + 2.0)
                            elif deficit >= 0.5:
                                calibrated = max(calibrated, trv_temp + 1.2)
                            elif deficit > 0.1:
                                calibrated = max(calibrated, trv_temp + 0.8)
                        elif (
                            should_heat is False
                            and desired_hvac == "heat"
                            and isinstance(trv_temp, (int, float))
                        ):
                            # Close temperature-controlled TRV firmly without dropping to uncalibrated room target
                            calibrated = min(calibrated, trv_temp - 2.0)
                        calibration_offset = calibrated - trv_target

                # Clamp calibrated target to TRV hardware limits
                trv_min = self.coordinator.room_config.trv_min_temp
                trv_max = self.coordinator.room_config.trv_max_temp
                calibrated = max(trv_min, min(calibrated, trv_max))

                # Round to TRV step to prevent phantom commands from float drift
                calibrated = _round_to_step(calibrated, step=temp_step)

                # Record commanded state BEFORE sending service calls so state-change
                # listeners triggered synchronously/immediately see the new command
                self._last_commanded[trv_id] = {
                    "hvac_mode": desired_hvac,
                    "temperature": calibrated,
                    "uncalibrated_target": target,
                    "timestamp": self._last_command_time,
                }
                if hasattr(self.coordinator, "_last_trv_targets"):
                    self.coordinator._last_trv_targets[trv_id] = calibrated

                # Apply HVAC mode if changed
                hvac_changed = current_hvac != desired_hvac
                if hvac_changed:
                    self._debug(
                        "%s: HVAC %s -> %s",
                        trv_id,
                        current_hvac,
                        desired_hvac,
                    )
                    await self.hass.services.async_call(
                        "climate",
                        "set_hvac_mode",
                        {"entity_id": trv_id, "hvac_mode": desired_hvac},
                        blocking=False,
                        context=self._last_command_context,
                    )

                # Apply temperature if changed (use configured step as threshold)
                temp_changed = (
                    current_temp is None
                    or abs(float(current_temp) - calibrated) >= temp_step
                )

                if temp_changed and desired_hvac != "off":
                    self._debug(
                        "%s: SET TEMP %.1f -> %.1f | HVAC: %s | Room: %.1f | TRV: %.1f",
                        trv_id,
                        float(current_temp) if current_temp else 0,
                        calibrated,
                        desired_hvac,
                        room_temp or 0,
                        trv_temp or 0,
                    )
                    await self.hass.services.async_call(
                        "climate",
                        "set_temperature",
                        {"entity_id": trv_id, "temperature": calibrated},
                        blocking=False,
                        context=self._last_command_context,
                    )
                    if hasattr(self.coordinator, "_last_trv_targets"):
                        self.coordinator._last_trv_targets[trv_id] = calibrated

                # Log calibration offset if significant
                if abs(calibration_offset) > 0.1:
                    self._debug(
                        "%s: Calibration applied | Target: %.1f | Calibrated: %.1f | Offset: %+.1f",
                        trv_id,
                        target,
                        calibrated,
                        calibration_offset,
                    )

                # Log if no changes needed
                if not hvac_changed and not temp_changed:
                    self._debug(
                        "%s: No change needed | HVAC: %s | Temp: %.1f",
                        trv_id,
                        current_hvac,
                        float(current_temp) if current_temp else 0,
                    )

            except Exception as err:
                applied = False
                _LOGGER.error("Failed to apply target to TRV %s: %s", trv_id, err)
                self._debug("%s: ERROR - %s", trv_id, err)

        return applied

    def check_drift(
        self, trv_id: str, current_temp: float | None, current_mode: str
    ) -> bool:
        """Check if TRV has drifted from our last command.

        Returns True if TRV state differs significantly from what we commanded.
        """
        last = self._last_commanded.get(trv_id)
        if not last:
            return False

        # Check mode drift
        if last["hvac_mode"] != current_mode:
            self._debug(
                "%s: Mode drift detected - commanded %s, actual %s",
                trv_id,
                last["hvac_mode"],
                current_mode,
            )
            return True

        # Check temperature drift (only if we commanded heat mode)
        if last["hvac_mode"] == "heat" and last["temperature"] is not None:
            if (
                current_temp is not None
                and abs(current_temp - last["temperature"]) > 0.5
            ):
                self._debug(
                    "%s: Temp drift detected - commanded %.1f, actual %.1f",
                    trv_id,
                    last["temperature"],
                    current_temp,
                )
                return True

        return False
