"""Schedule storage manager for TaDIY with UI support."""

from __future__ import annotations

import re
from datetime import time
from typing import Any

from .const import (
    HUB_MODE_DYNAMIC,
    HUB_MODE_HOLIDAY,
    HUB_MODE_NORMAL,
    MODE_MANUAL,
    MODE_OFF,
    SCHEDULE_TEMP_FROST,
    SCHEDULE_TEMP_OFF,
    SCHEDULE_TYPE_DAILY,
    SCHEDULE_TYPE_WEEKDAY,
    SCHEDULE_TYPE_WEEKEND,
)
from .core.schedule_model import ScheduleBlock


def _time_minutes(value: str, *, end: bool = False) -> int:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,2}:[0-9]{2}", value):
        raise ValueError(f"Invalid schedule time: {value!r}")
    hour, minute = map(int, value.split(":"))
    if end and (hour, minute) == (24, 0):
        return 1440
    if not (0 <= hour < 24 and 0 <= minute < 60):
        raise ValueError(f"Invalid schedule time: {value!r}")
    return hour * 60 + minute


def _temperature(value: float | str) -> float | str:
    if isinstance(value, str):
        value = value.strip().lower()
        if value in (SCHEDULE_TEMP_FROST, SCHEDULE_TEMP_OFF):
            return value
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
            return float(value)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    raise ValueError(f"Invalid schedule temperature: {value!r}")


class ScheduleUIBlock:
    """UI representation of a schedule block with explicit start and end times."""

    def __init__(
        self,
        start_time: str,  # HH:MM format
        end_time: str,  # HH:MM format (23:59 for end of day)
        temperature: float | str,  # float or "off"
    ):
        """Initialize UI block."""
        self.start_time = start_time
        self.end_time = end_time
        self.temperature = temperature

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "start_time": self.start_time,
            "end_time": self.end_time,
            "temperature": self.temperature,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScheduleUIBlock:
        """Create from dictionary."""
        return cls(
            start_time=data["start_time"],
            end_time=data["end_time"],
            temperature=data["temperature"],
        )


class ScheduleStorageManager:
    """Manager for schedule storage with UI support."""

    @staticmethod
    def ui_blocks_to_schedule_blocks(
        ui_blocks: list[ScheduleUIBlock],
    ) -> list[ScheduleBlock]:
        """
        Convert UI blocks (with start+end) to ScheduleBlocks (start only).

        The end_time is validated but not stored - it becomes the start_time
        of the next block.
        """
        blocks = []
        for ui_block in ui_blocks:
            start = _time_minutes(ui_block.start_time)
            blocks.append(
                ScheduleBlock(
                    time(*divmod(start, 60)), _temperature(ui_block.temperature)
                )
            )
        return blocks

    @staticmethod
    def schedule_blocks_to_ui_blocks(
        blocks: list[ScheduleBlock],
    ) -> list[ScheduleUIBlock]:
        """
        Convert ScheduleBlocks to UI blocks by calculating end times.

        End time is derived from the start of the next block,
        or 24:00 for the last block (end of day).
        """
        if not blocks:
            return []

        ui_blocks = []
        for i, block in enumerate(blocks):
            start_time = block.start_time.strftime("%H:%M")

            # Calculate end time
            if i < len(blocks) - 1:
                # End is start of next block
                end_time = blocks[i + 1].start_time.strftime("%H:%M")
            else:
                # Last block ends at 24:00 (end of day)
                end_time = "24:00"

            ui_blocks.append(
                ScheduleUIBlock(
                    start_time=start_time,
                    end_time=end_time,
                    temperature=block.temperature,
                )
            )

        return ui_blocks

    @staticmethod
    def validate_ui_blocks(
        ui_blocks: list[ScheduleUIBlock],
    ) -> tuple[bool, str | None]:
        """
        Validate UI blocks for gaps, overlaps, and 24h coverage.

        Returns:
            (is_valid, error_message)
        """
        if not ui_blocks:
            return False, "At least one block is required"

        try:
            blocks = sorted(
                (
                    _time_minutes(block.start_time),
                    _time_minutes(block.end_time, end=True),
                )
                for block in ui_blocks
            )
            ScheduleStorageManager.ui_blocks_to_schedule_blocks(ui_blocks)
        except (TypeError, ValueError) as exc:
            return False, str(exc)

        # Older editors used 23:59 for the final end of day.
        if blocks[-1][1] == 1439:
            blocks[-1] = (blocks[-1][0], 1440)
        if blocks[0][0] != 0 or blocks[-1][1] != 1440:
            return False, "Schedule must cover 00:00 to 24:00"

        previous_end = 0
        for start, end in blocks:
            if start >= end or start != previous_end:
                return False, "Schedule contains an invalid range, gap or overlap"
            previous_end = end

        return True, None

    @staticmethod
    def create_default_schedule(
        schedule_type: str = SCHEDULE_TYPE_WEEKDAY,
    ) -> list[ScheduleUIBlock]:
        """Create a default schedule for initial setup."""
        if schedule_type == SCHEDULE_TYPE_WEEKDAY:
            return [
                ScheduleUIBlock("00:00", "06:00", 18.0),
                ScheduleUIBlock("06:00", "08:00", 21.0),
                ScheduleUIBlock("08:00", "16:00", 18.0),
                ScheduleUIBlock("16:00", "22:00", 21.0),
                ScheduleUIBlock("22:00", "24:00", 18.0),
            ]
        elif schedule_type == SCHEDULE_TYPE_WEEKEND:
            return [
                ScheduleUIBlock("00:00", "08:00", 18.0),
                ScheduleUIBlock("08:00", "23:00", 21.0),
                ScheduleUIBlock("23:00", "24:00", 18.0),
            ]
        else:  # SCHEDULE_TYPE_DAILY
            return [
                ScheduleUIBlock("00:00", "06:00", 18.0),
                ScheduleUIBlock("06:00", "22:00", 21.0),
                ScheduleUIBlock("22:00", "24:00", 18.0),
            ]

    @staticmethod
    def get_mode_schedule_types(mode: str) -> list[str]:
        """
        Get schedule types available for a given mode.

        Returns:
            List of schedule types (weekday/weekend for normal, daily for others)
        """
        if mode in (MODE_MANUAL, MODE_OFF, HUB_MODE_HOLIDAY, HUB_MODE_DYNAMIC):
            return []  # No separate schedules needed for these modes

        if mode == HUB_MODE_NORMAL:
            return [SCHEDULE_TYPE_WEEKDAY, SCHEDULE_TYPE_WEEKEND]

        # All other modes (homeoffice, custom modes) use daily schedule
        return [SCHEDULE_TYPE_DAILY]

    @staticmethod
    def mode_requires_schedule(mode: str) -> bool:
        """Check if a mode requires schedule configuration."""
        return mode not in (MODE_MANUAL, MODE_OFF, HUB_MODE_HOLIDAY, HUB_MODE_DYNAMIC)

    @staticmethod
    def get_mode_display_name(mode: str, schedule_type: str | None = None) -> str:
        """Get display name for mode and schedule type."""
        mode_names = {
            "normal": "Normal",
            "homeoffice": "Homeoffice",
            "holiday": "Holiday (Weekend Schedule)",
            "dynamic": "Dynamic",
            "manual": "Manual",
            "off": "Off",
        }

        base_name = mode_names.get(mode, mode.capitalize())

        if schedule_type == SCHEDULE_TYPE_WEEKDAY:
            return f"{base_name} - Weekday (Mon-Fri)"
        elif schedule_type == SCHEDULE_TYPE_WEEKEND:
            return f"{base_name} - Weekend (Sat-Sun)"
        elif schedule_type == SCHEDULE_TYPE_DAILY:
            return f"{base_name} (daily)"

        return base_name
