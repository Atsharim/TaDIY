"""Dynamic heating & night-routine engine for TaDIY."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

ACTIVE_STATES = frozenset({"on", "playing", "home", "open", "true", "active", "heat"})
INACTIVE_STATES = frozenset(
    {"off", "idle", "standby", "paused", "away", "not_home", "closed", "false"}
)
TRANSIENT_STATES = frozenset({"unavailable", "unknown", ""})


@dataclass
class DynamicHubConfig:
    """Configuration for hub-level dynamic & night-routine mode."""

    enabled: bool = False
    tv_entities: list[str] = field(default_factory=list)
    office_entities: list[str] = field(default_factory=list)
    music_entities: list[str] = field(default_factory=list)
    guest_entities: list[str] = field(default_factory=list)
    bed_entities: list[str] = field(default_factory=list)
    alarm_entity: str | None = None
    night_start_hour: int = 21
    night_end_hour: int = 6
    night_confirm_minutes: int = 10
    alarm_preheat_minutes: int = 45
    night_temp: float = 17.5
    power_threshold_watts: float = 15.0


@dataclass
class DynamicRoomResult:
    """Result of dynamic evaluation for a single room."""

    target_override: float | None = None
    reason: str | None = None
    state: str = (
        "inactive"  # inactive | night | alarm_preheat | activity_on | activity_idle
    )


class DynamicModeManager:
    """Evaluates device activity, night routine, and alarm pre-heating."""

    def __init__(
        self, hass: HomeAssistant, config: DynamicHubConfig | None = None
    ) -> None:
        self.hass = hass
        self.config = config or DynamicHubConfig()
        self._quiet_since: datetime | None = None
        self._room_last_active: dict[str, datetime] = {}

    def is_entity_active(self, entity_id: str) -> bool | None:
        """Return True if active, False if inactive, None if unavailable/unknown."""
        state = self.hass.states.get(entity_id)
        if state is None:
            return None
        raw = (state.state or "").strip().lower()
        if raw in TRANSIENT_STATES:
            return None
        if raw in ACTIVE_STATES:
            return True
        if raw in INACTIVE_STATES:
            return False
        # Numeric power/watt sensor support (e.g. PC smart plug > 15W)
        try:
            val = float(raw)
            return val >= self.config.power_threshold_watts
        except (ValueError, TypeError):
            return None

    def _any_active(self, entity_ids: list[str]) -> bool:
        for eid in entity_ids:
            res = self.is_entity_active(eid)
            if res is True:
                return True
        return False

    def _get_next_alarm_dt(self, now: datetime) -> datetime | None:
        if not self.config.alarm_entity:
            return None
        state = self.hass.states.get(self.config.alarm_entity)
        if not state or (state.state or "").strip().lower() in TRANSIENT_STATES:
            return None
        try:
            dt = datetime.fromisoformat(state.state)
            if dt.tzinfo is None and now.tzinfo is not None:
                dt = dt.replace(tzinfo=now.tzinfo)
            return dt
        except (ValueError, TypeError):
            return None

    def is_in_night_window(self, now: datetime) -> bool:
        """Check whether current local hour falls into the configured night window."""
        h = now.hour
        start = self.config.night_start_hour
        end = self.config.night_end_hour
        if start > end:
            return h >= start or h < end
        return start <= h < end

    def evaluate_night_routine(self, now: datetime | None = None) -> tuple[bool, str]:
        """Evaluate whether house-wide night setback or alarm pre-heat is active.

        Returns:
            (night_setback_active, reason_tag)
        """
        if not self.config.enabled:
            self._quiet_since = None
            return (False, "disabled")

        now = now or dt_util.now()

        # Guests present -> never force night setback
        if self._any_active(self.config.guest_entities):
            self._quiet_since = None
            return (False, "guests_active")

        # Next alarm within pre-heat window -> wake up / end night setback early
        alarm_dt = self._get_next_alarm_dt(now)
        if alarm_dt is not None:
            mins_to_alarm = (alarm_dt - now).total_seconds() / 60.0
            if 0 <= mins_to_alarm <= self.config.alarm_preheat_minutes:
                self._quiet_since = None
                return (False, "alarm_preheat")

        if not self.is_in_night_window(now):
            self._quiet_since = None
            return (False, "daytime")

        # Any evening/night activity (TV, office PC, music) -> stay awake
        if (
            self._any_active(self.config.tv_entities)
            or self._any_active(self.config.office_entities)
            or self._any_active(self.config.music_entities)
        ):
            self._quiet_since = None
            return (False, "devices_active")

        # If bed sensors are configured, require at least one bed occupied
        if self.config.bed_entities and not self._any_active(self.config.bed_entities):
            self._quiet_since = None
            return (False, "bed_empty")

        if self._quiet_since is None:
            self._quiet_since = now

        quiet_minutes = (now - self._quiet_since).total_seconds() / 60.0
        if quiet_minutes < self.config.night_confirm_minutes:
            return (False, "confirming")

        return (True, "night_routine")

    def evaluate_room(
        self,
        room_name: str,
        scheduled_target: float | None,
        *,
        activity_entities: list[str] | None = None,
        comfort_temp: float = 21.5,
        eco_temp: float = 18.0,
        idle_timeout_minutes: int = 20,
        now: datetime | None = None,
    ) -> DynamicRoomResult:
        """Compute dynamic target override for a single room."""
        if not self.config.enabled:
            return DynamicRoomResult()

        now = now or dt_util.now()
        night_active, night_reason = self.evaluate_night_routine(now)

        if night_active:
            target = (
                min(scheduled_target, self.config.night_temp)
                if scheduled_target is not None
                else self.config.night_temp
            )
            return DynamicRoomResult(
                target_override=target,
                reason=f"Dynamisch: Nacht-Routine ({target:.1f}°C)",
                state="night",
            )

        if night_reason == "alarm_preheat" and scheduled_target is not None:
            return DynamicRoomResult(
                target_override=max(scheduled_target, comfort_temp),
                reason=f"Dynamisch: Wecker-Vorheizen ({max(scheduled_target, comfort_temp):.1f}°C)",
                state="alarm_preheat",
            )

        # Room-level device-driven comfort/eco switching
        entities = activity_entities or []
        if not entities:
            return DynamicRoomResult()

        if self._any_active(entities):
            self._room_last_active[room_name] = now
            target = (
                max(scheduled_target, comfort_temp)
                if scheduled_target is not None
                else comfort_temp
            )
            return DynamicRoomResult(
                target_override=target,
                reason=f"Dynamisch: Gerät aktiv ({target:.1f}°C)",
                state="activity_on",
            )

        last_active = self._room_last_active.get(room_name)
        if last_active is not None:
            elapsed_min = (now - last_active).total_seconds() / 60.0
            if elapsed_min < idle_timeout_minutes:
                return DynamicRoomResult()

        # All room activity devices off past timeout -> eco setback (never raise above schedule)
        target = (
            min(scheduled_target, eco_temp)
            if scheduled_target is not None
            else eco_temp
        )
        return DynamicRoomResult(
            target_override=target,
            reason=f"Dynamisch: Inaktiv / Sparbetrieb ({target:.1f}°C)",
            state="activity_idle",
        )
