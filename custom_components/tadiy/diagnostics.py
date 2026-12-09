"""Diagnostics support for TaDIY."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_PERSON_ENTITIES, DOMAIN

TO_REDACT = {CONF_PERSON_ENTITIES, "latitude", "longitude", "zone_entities"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a TaDIY config entry (Hub or Room)."""
    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    coord = entry_data.get("coordinator") if isinstance(entry_data, dict) else None
    entry_type = (
        entry_data.get("type", "unknown") if isinstance(entry_data, dict) else "unknown"
    )

    payload: dict[str, Any] = {
        "entry": {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "type": entry_type,
            "data": dict(entry.data),
            "options": dict(entry.options),
        }
    }

    if coord is not None and entry_type == "hub":
        payload["hub"] = {
            "mode": getattr(coord, "hub_mode", None),
            "global_settings": getattr(coord, "global_settings", {}),
            "room_count": len(getattr(coord, "_room_coordinators", {}) or {}),
            "away_active": (
                coord.is_away_mode_active()
                if hasattr(coord, "is_away_mode_active")
                else None
            ),
        }
    elif coord is not None and entry_type == "room":
        data = getattr(coord, "data", None)
        payload["room"] = {
            "name": getattr(getattr(coord, "room_config", None), "name", None),
            "commanded_target": getattr(coord, "_commanded_target", None),
            "last_trv_targets": getattr(coord, "_last_trv_targets", {}),
            "savings_stats": getattr(coord, "savings_stats", {}),
            "heating_active": getattr(data, "heating_active", None),
            "current_temperature": getattr(data, "current_temperature", None),
            "target_temperature": getattr(data, "target_temperature", None),
            "window_open": getattr(
                getattr(data, "window_state", None), "is_open", None
            ),
        }

    return async_redact_data(payload, TO_REDACT)
