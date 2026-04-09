from __future__ import annotations

import logging
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    DOMAIN,
    DATA_API,
    DATA_COORDINATOR,
    DATA_ROUTINE_MANAGER,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: dict):
    """Set up the integration via YAML (not supported)."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Set up B-Hyve Orchestrator from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    _LOGGER.debug("Setting up B-Hyve Orchestrator entry: %s", entry.entry_id)

    # ---------------------------------------------------------
    # Phase 2: API client (will be replaced with real instance)
    # ---------------------------------------------------------
    api = None  # placeholder until we wire in the real API instance

    # ---------------------------------------------------------
    # Phase 3: Coordinator (will be created in coordinator.py)
    # ---------------------------------------------------------
    coordinator = None  # placeholder until Phase 3 wiring

    # Store base integration data
    hass.data[DOMAIN][entry.entry_id] = {
        DATA_API: api,
        DATA_COORDINATOR: coordinator,
        DATA_ROUTINE_MANAGER: None,
    }

    # ---------------------------------------------------------
    # Phase 5: Routine Manager + Services
    # ---------------------------------------------------------
    from .routine_manager import RoutineManager

    routine_manager = RoutineManager(hass, entry.data)
    hass.data[DOMAIN][entry.entry_id][DATA_ROUTINE_MANAGER] = routine_manager

    async def handle_start(call):
        rid = call.data.get("routine_id")
        await routine_manager.executor.start_routine(rid)

    async def handle_stop(call):
        await routine_manager.executor.stop_routine()

    hass.services.async_register(DOMAIN, "start_routine", handle_start)
    hass.services.async_register(DOMAIN, "stop_routine", handle_stop)

    # ---------------------------------------------------------
    # Forward platforms (switches for zones)
    # ---------------------------------------------------------
    await hass.config_entries.async_forward_entry_setups(entry, ["switch"])

    return True



async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Unload a config entry."""
    _LOGGER.debug("Unloading B-Hyve Orchestrator entry: %s", entry.entry_id)

    unload_ok = await hass.config_entries.async_unload_platforms(entry, ["switch"])

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)

    return unload_ok
