---
trigger: always_on
description: Home Assistant Integration Quality Scale & HACS Compliance Rules for TaDIY
---

# HA & HACS Quality Scale Vorgaben (TaDIY)

Alle Änderungen an `custom_components/tadiy/` und `hacs.json` müssen den Home Assistant **Integration Quality Scale** (Bronze, Silver, Gold) und **HACS**-Richtlinien entsprechen:

1. **HACS & Manifest**:
   - `hacs.json` (`name`, `content_in_root: false`, `filename`, `render_readme`, `homeassistant` Min-Version) und `custom_components/tadiy/manifest.json` (`domain`, `name`, `codeowners`, `config_flow: true`, `dependencies`, `documentation`, `integration_type`, `iot_class`, `issue_tracker`, `requirements`, `version`) stets aktuell und konsistent mit `const.py` (`VERSION`) halten.
   - `README.md` und `info.md` aktuell halten; keine nicht deklarierten PyPI-Abhängigkeiten verwenden.

2. **Config Flow, Setup & Lifecycle (Bronze / Silver)**:
   - `config_flow.py` & `options_flow.py`: `async_set_unique_id` + `_abort_if_unique_id_configured`, vollständige Übersetzungen in `strings.json`, `translations/en.json` und `translations/de.json`.
   - `__init__.py`: `async_forward_entry_setups` (nicht `async_forward_entry_setup`), `ConfigEntryNotReady` bei Startfehlern, vollständiges `async_unload_entry` inkl. Platform-Unload und Service-Cleanup.
   - Kein blockierendes synchrones I/O (`open()`, `json.load()`, `requests`) im Event-Loop — immer `hass.async_add_executor_job` oder `aiohttp` nutzen.

3. **Entities & Coordinators (Silver / Gold)**:
   - Jede Plattform (`binary_sensor.py`, `button.py`, `climate.py`, `number.py`, `select.py`, `sensor.py`, `switch.py`) definiert `PARALLEL_UPDATES = 0` (bei Coordinator-Steuerung) oder passenden Wert.
   - `_attr_has_entity_name = True`, eindeutige `unique_id`, saubere `DeviceInfo` und `EntityCategory` (`DIAGNOSTIC` / `CONFIG`) verwenden.
   - Moderne HA-Konstanten nutzen (`UnitOfTemperature.CELSIUS`, `ClimateEntityFeature`, `HVACMode`, `HVACAction`, `SensorStateClass`), keine veralteten HA-APIs.
   - Schnelle UI-Rückmeldung bei User-Aktionen (`async_write_ha_state()` vor langsamer Geräte-I/O).

4. **Diagnostics & Datenschutz (Gold)**:
   - `diagnostics.py` (`async_get_config_entry_diagnostics`) pflegen und personenbezogene/sensible Felder (z. B. `person_entities`, Koordinaten) über `async_redact_data` redigieren.

5. **Qualitätssicherung & Git**:
   - Vor Abschluss jeder Änderung: `ruff format`, `ruff check`, `unittest` (`-W error::RuntimeWarning`) und `node -c` für JS-Dateien ausführen.
   - Niemals ohne ausdrückliche Aufforderung auf GitHub oder Forgejo committen/pushen.
