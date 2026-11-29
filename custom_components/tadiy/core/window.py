"""Window detection logic for TaDIY."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from ..const import (
    DEFAULT_WINDOW_CLOSE_TIMEOUT,
    DEFAULT_WINDOW_OPEN_TIMEOUT,
    MAX_WINDOW_TIMEOUT,
    MIN_WINDOW_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class WindowState:
    """State of a window with timeout logic."""

    is_open: bool
    reason: str = "unknown"
    last_change: datetime | None = None
    heating_should_stop: bool = False
    timeout_active: bool = False
    timeout_ends_at: datetime | None = None
    raw_is_open: bool | None = None
    detection_method: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "is_open": self.is_open,
            "reason": self.reason,
            "last_change": self.last_change.isoformat() if self.last_change else None,
            "heating_should_stop": self.heating_should_stop,
            "timeout_active": self.timeout_active,
            "timeout_ends_at": (
                self.timeout_ends_at.isoformat() if self.timeout_ends_at else None
            ),
        }


class WindowDetector:
    """Detects window open/close events with configurable timeouts."""

    def __init__(
        self,
        open_timeout_seconds: int = DEFAULT_WINDOW_OPEN_TIMEOUT,
        close_timeout_seconds: int = DEFAULT_WINDOW_CLOSE_TIMEOUT,
    ) -> None:
        """Initialize window detector."""
        if not MIN_WINDOW_TIMEOUT <= open_timeout_seconds <= MAX_WINDOW_TIMEOUT:
            raise ValueError(
                f"open_timeout_seconds must be between {MIN_WINDOW_TIMEOUT} "
                f"and {MAX_WINDOW_TIMEOUT}"
            )
        if not MIN_WINDOW_TIMEOUT <= close_timeout_seconds <= MAX_WINDOW_TIMEOUT:
            raise ValueError(
                f"close_timeout_seconds must be between {MIN_WINDOW_TIMEOUT} "
                f"and {MAX_WINDOW_TIMEOUT}"
            )

        self._open_timeout = timedelta(seconds=open_timeout_seconds)
        self._close_timeout = timedelta(seconds=close_timeout_seconds)
        self._current_state: WindowState | None = None
        self._last_raw_is_open: bool | None = None
        self._state_changed_at: datetime | None = None
        self._timeout_started_at: datetime | None = None

        _LOGGER.debug(
            "WindowDetector initialized: open_timeout=%ds, close_timeout=%ds",
            open_timeout_seconds,
            close_timeout_seconds,
        )

    @property
    def is_open(self) -> bool:
        """Return True if window is currently evaluated as open (heating stopped)."""
        # Fehleranalyse: AttributeError 'WindowDetector' object has no attribute 'is_open'
        # Vorher fehlte die Property is_open auf WindowDetector, was beim Raum-Setup zum Absturz führte.
        return self._current_state.is_open if self._current_state else False

    @property
    def heating_should_stop(self) -> bool:
        """Return True if heating should stop due to open window."""
        return self._current_state.heating_should_stop if self._current_state else False

    def update_timeouts(
        self,
        open_timeout_seconds: int | None = None,
        close_timeout_seconds: int | None = None,
    ) -> None:
        """Update open and close timeout durations dynamically."""
        if open_timeout_seconds is None:
            open_timeout_seconds = DEFAULT_WINDOW_OPEN_TIMEOUT
        if close_timeout_seconds is None:
            close_timeout_seconds = DEFAULT_WINDOW_CLOSE_TIMEOUT
        open_clamped = max(
            MIN_WINDOW_TIMEOUT, min(open_timeout_seconds, MAX_WINDOW_TIMEOUT)
        )
        close_clamped = max(
            MIN_WINDOW_TIMEOUT, min(close_timeout_seconds, MAX_WINDOW_TIMEOUT)
        )
        self._open_timeout = timedelta(seconds=open_clamped)
        self._close_timeout = timedelta(seconds=close_clamped)

    def update(self, raw_state: WindowState) -> WindowState:
        """Update window state with timeout logic."""
        now = dt_util.utcnow()

        if self._current_state is None:
            self._current_state = WindowState(
                is_open=raw_state.is_open,
                reason=raw_state.reason,
                last_change=now,
                heating_should_stop=raw_state.is_open,
                timeout_active=False,
                raw_is_open=raw_state.is_open,
                detection_method=raw_state.detection_method,
            )
            self._last_raw_is_open = raw_state.is_open
            self._state_changed_at = now
            _LOGGER.info(
                "Window state initialized: %s (%s)",
                "OPEN" if raw_state.is_open else "CLOSED",
                raw_state.reason,
            )
            return self._current_state

        # Only reset timer when the raw physical sensor/drop state actually transitions,
        # not on every 5-second coordinator poll while waiting for open/close timeout.
        if raw_state.is_open != self._last_raw_is_open:
            _LOGGER.info(
                "Window raw state change detected: %s -> %s (%s)",
                "OPEN" if self._last_raw_is_open else "CLOSED",
                "OPEN" if raw_state.is_open else "CLOSED",
                raw_state.reason,
            )
            self._last_raw_is_open = raw_state.is_open
            self._state_changed_at = now
            self._timeout_started_at = now

        if self._state_changed_at is None:
            self._state_changed_at = now

        time_since_change = now - self._state_changed_at

        if raw_state.is_open and not self._current_state.is_open:
            if time_since_change >= self._open_timeout:
                self._current_state = WindowState(
                    is_open=True,
                    reason=raw_state.reason,
                    last_change=now,
                    heating_should_stop=True,
                    timeout_active=True,
                    timeout_ends_at=None,
                )
                _LOGGER.info(
                    "Window OPEN timeout exceeded (%ds) - Heating STOPPED",
                    self._open_timeout.total_seconds(),
                )
            else:
                remaining = (self._open_timeout - time_since_change).total_seconds()
                _LOGGER.debug("Window opening detected, timeout in %.0fs", remaining)
                timeout_end = self._state_changed_at + self._open_timeout
                self._current_state.timeout_active = True
                self._current_state.heating_should_stop = False
                self._current_state.timeout_ends_at = timeout_end

        elif not raw_state.is_open and self._current_state.is_open:
            if time_since_change >= self._close_timeout:
                self._current_state = WindowState(
                    is_open=False,
                    reason=raw_state.reason,
                    last_change=now,
                    heating_should_stop=False,
                    timeout_active=False,
                    timeout_ends_at=None,
                )
                _LOGGER.info(
                    "Window CLOSED timeout exceeded (%ds) - Heating RESUMED",
                    self._close_timeout.total_seconds(),
                )
                self._timeout_started_at = None
            else:
                remaining = (self._close_timeout - time_since_change).total_seconds()
                _LOGGER.debug(
                    "Window closing detected, cooldown remaining: %.0fs", remaining
                )
                timeout_end = self._state_changed_at + self._close_timeout
                self._current_state.timeout_active = True
                self._current_state.heating_should_stop = True
                self._current_state.timeout_ends_at = timeout_end

        elif not raw_state.is_open and not self._current_state.is_open:
            # Window was closed before open_timeout expired -> cancel grace period
            if self._current_state.timeout_active:
                self._current_state.timeout_active = False
                self._current_state.heating_should_stop = False
                self._current_state.timeout_ends_at = None
                self._timeout_started_at = None
                _LOGGER.info("Window closed within grace period - Heating continues")

        elif raw_state.is_open and self._current_state.is_open:
            # Window remains open (or reopened during cooldown) -> keep heating stopped
            self._current_state.heating_should_stop = True
            self._current_state.timeout_active = True
            self._current_state.timeout_ends_at = None

        self._current_state.raw_is_open = raw_state.is_open
        self._current_state.detection_method = raw_state.detection_method
        return self._current_state

    def reset(self) -> None:
        """Reset detector state."""
        self._current_state = None
        self._last_raw_is_open = None
        self._state_changed_at = None
        self._timeout_started_at = None
        _LOGGER.info("Window detector reset")
