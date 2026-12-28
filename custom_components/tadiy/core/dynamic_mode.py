"""Dynamic heating & night-routine engine for TaDIY."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

ACTIVE_STATES = frozenset({"on", "playing", "home", "open", "true", "active", "heat"})
INACTIVE_STATES = frozenset(
    {"off", "idle", "standby", "paused", "away", "not_home", "closed", "false"}
)
TRANSIENT_STATES = frozenset({"unavailable", "unknown", ""})

VALID_OPERATORS = frozenset({"active", "inactive", "above", "below"})
VALID_ACTION_TYPES = frozenset({"max_temp", "min_temp", "set_temp", "offset"})


@dataclass
class DynamicRuleCondition:
    """Single IF condition in an IFTTT dynamic rule."""

    entity_id: str
    operator: str = "active"  # active | inactive | above | below
    value: float | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DynamicRuleCondition:
        op = str(data.get("operator", "active")).strip().lower()
        if op not in VALID_OPERATORS:
            op = "active"
        raw_val = data.get("value")
        val: float | None = None
        if raw_val not in (None, ""):
            try:
                val = float(raw_val)
            except (ValueError, TypeError):
                val = None
        return cls(
            entity_id=str(data.get("entity_id", "")).strip(),
            operator=op,
            value=val,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "entity_id": self.entity_id,
            "operator": self.operator,
            "value": self.value,
        }


@dataclass
class DynamicRule:
    """IFTTT-style rule for the Dynamic hub mode."""

    id: str
    name: str
    enabled: bool = True
    logic: str = "all"  # all | any
    conditions: list[DynamicRuleCondition] = field(default_factory=list)
    target_rooms: list[str] = field(default_factory=lambda: ["all"])
    action_type: str = "max_temp"  # max_temp | min_temp | set_temp | offset
    temperature: float = 17.5
    time_start: str | None = None
    time_end: str | None = None
    hold_minutes: int = 10
    priority: int = 50

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DynamicRule:
        logic = str(data.get("logic", "all")).strip().lower()
        if logic not in ("all", "any"):
            logic = "all"
        action_type = str(data.get("action_type", "max_temp")).strip().lower()
        if action_type not in VALID_ACTION_TYPES:
            action_type = "max_temp"
        raw_conds = data.get("conditions") or []
        conds = [
            DynamicRuleCondition.from_dict(c)
            for c in raw_conds
            if isinstance(c, dict) and str(c.get("entity_id", "")).strip()
        ]
        raw_rooms = data.get("target_rooms") or ["all"]
        rooms = [str(r).strip() for r in raw_rooms if str(r).strip()] or ["all"]
        t_start = str(data.get("time_start") or "").strip() or None
        t_end = str(data.get("time_end") or "").strip() or None
        return cls(
            id=str(data.get("id") or data.get("name") or "rule").strip(),
            name=str(data.get("name") or "Regel").strip(),
            enabled=bool(data.get("enabled", True)),
            logic=logic,
            conditions=conds,
            target_rooms=rooms,
            action_type=action_type,
            temperature=float(data.get("temperature", 17.5)),
            time_start=t_start,
            time_end=t_end,
            hold_minutes=max(0, int(data.get("hold_minutes", 10))),
            priority=int(data.get("priority", 50)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "enabled": self.enabled,
            "logic": self.logic,
            "conditions": [c.to_dict() for c in self.conditions],
            "target_rooms": list(self.target_rooms),
            "action_type": self.action_type,
            "temperature": self.temperature,
            "time_start": self.time_start,
            "time_end": self.time_end,
            "hold_minutes": self.hold_minutes,
            "priority": self.priority,
        }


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
    rules: list[DynamicRule] = field(default_factory=list)


@dataclass
class DynamicRoomResult:
    """Result of dynamic evaluation for a single room."""

    target_override: float | None = None
    reason: str | None = None
    state: str = "inactive"  # inactive | rule_active | night | alarm_preheat | activity_on | activity_idle


class DynamicModeManager:
    """Evaluates IFTTT rules, device activity, night routine, and alarm pre-heating."""

    def __init__(
        self, hass: HomeAssistant, config: DynamicHubConfig | None = None
    ) -> None:
        self.hass = hass
        self.config = config or DynamicHubConfig()
        self._quiet_since: datetime | None = None
        self._room_last_active: dict[str, datetime] = {}
        self._rule_true_since: dict[str, datetime] = {}
        self._rule_last_matched: dict[str, datetime] = {}

    def evaluate_condition(self, cond: DynamicRuleCondition) -> bool:
        """Evaluate a single IFTTT condition (fail-safe False on unavailable/unknown)."""
        state = self.hass.states.get(cond.entity_id)
        if state is None:
            return False
        raw = (state.state or "").strip().lower()
        if raw in TRANSIENT_STATES:
            return False
        if cond.operator in ("above", "below"):
            if cond.value is None:
                return False
            try:
                num = float(raw)
            except (ValueError, TypeError):
                return False
            return num > cond.value if cond.operator == "above" else num < cond.value

        active = self.is_entity_active(cond.entity_id)
        if active is None:
            return False
        return active if cond.operator == "active" else not active

    @staticmethod
    def _parse_hhmm(value: str | None) -> int | None:
        if not value:
            return None
        parts = value.strip().split(":")
        if len(parts) < 2:
            return None
        try:
            hour = int(parts[0])
            minute = int(parts[1])
        except ValueError:
            return None
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None
        return hour * 60 + minute

    @classmethod
    def _is_in_time_window(
        cls, now: datetime, start_hhmm: str | None, end_hhmm: str | None
    ) -> bool:
        """Check whether now falls inside optional HH:MM start/end window."""
        start_min = cls._parse_hhmm(start_hhmm)
        end_min = cls._parse_hhmm(end_hhmm)
        if start_min is None or end_min is None:
            return True
        now_min = now.hour * 60 + now.minute
        if start_min == end_min:
            return True
        if start_min > end_min:
            return now_min >= start_min or now_min < end_min
        return start_min <= now_min < end_min

    def evaluate_rule(self, rule: DynamicRule, now: datetime) -> tuple[bool, str]:
        """Evaluate an IFTTT rule with confirmation/hold timers."""
        if not self.config.enabled or not rule.enabled:
            self._rule_true_since.pop(rule.id, None)
            self._rule_last_matched.pop(rule.id, None)
            return (False, "disabled")

        if not self._is_in_time_window(now, rule.time_start, rule.time_end):
            self._rule_true_since.pop(rule.id, None)
            return (False, "outside_window")

        if not rule.conditions:
            self._rule_true_since.pop(rule.id, None)
            return (False, "no_conditions")

        results = [self.evaluate_condition(c) for c in rule.conditions]
        matched = all(results) if rule.logic == "all" else any(results)

        if rule.action_type == "max_temp":
            # Setback rule (e.g. Sleeping): require hold_minutes of sustained match
            if not matched:
                self._rule_true_since.pop(rule.id, None)
                return (False, "inactive")
            since = self._rule_true_since.setdefault(rule.id, now)
            elapsed = (now - since).total_seconds() / 60.0
            if elapsed < rule.hold_minutes:
                return (False, "confirming")
            return (True, "active")

        # Comfort/override rule (e.g. Living room / Office): instant on, hold_minutes after off
        if matched:
            self._rule_last_matched[rule.id] = now
            return (True, "active")
        last_matched = self._rule_last_matched.get(rule.id)
        if last_matched is not None and rule.hold_minutes > 0:
            elapsed = (now - last_matched).total_seconds() / 60.0
            if elapsed < rule.hold_minutes:
                return (True, "holding")
        return (False, "inactive")

    def get_rules_status(
        self, now: datetime | None = None
    ) -> dict[str, dict[str, Any]]:
        """Return live status per configured IFTTT rule for the UI."""
        now = now or dt_util.now()
        status: dict[str, dict[str, Any]] = {}
        for rule in self.config.rules:
            active, tag = self.evaluate_rule(rule, now)
            status[rule.id] = {"active": active, "status": tag}
        return status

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

        # Evaluate IFTTT rules first (highest priority descending)
        if self.config.rules:
            room_low = room_name.strip().lower()
            matching_rules = sorted(
                (
                    r
                    for r in self.config.rules
                    if r.enabled
                    and any(
                        tr.strip().lower() in ("all", room_low) for tr in r.target_rooms
                    )
                ),
                key=lambda r: r.priority,
                reverse=True,
            )
            for rule in matching_rules:
                active, _ = self.evaluate_rule(rule, now)
                if not active:
                    continue
                if rule.action_type == "max_temp":
                    target = (
                        min(scheduled_target, rule.temperature)
                        if scheduled_target is not None
                        else rule.temperature
                    )
                elif rule.action_type == "min_temp":
                    target = (
                        max(scheduled_target, rule.temperature)
                        if scheduled_target is not None
                        else rule.temperature
                    )
                elif rule.action_type == "offset":
                    base = scheduled_target if scheduled_target is not None else 20.0
                    target = base + rule.temperature
                else:  # set_temp
                    target = rule.temperature
                target = round(target, 1)
                return DynamicRoomResult(
                    target_override=target,
                    reason=f"Regel: {rule.name} ({target:.1f}°C)",
                    state="rule_active",
                )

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
