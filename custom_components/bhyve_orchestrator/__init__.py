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

    # Placeholder: API client will be created in Phase 2
    api = None
    hass.data[DOMAIN][entry.entry_id] = {
        DATA_API: api,
        DATA_COORDINATOR: None,  # Will be created in Phase 3
        DATA_ROUTINE_MANAGER: None,  # Will be created in Phase 5
    }

    # Forward platforms (switches for zones)
    await hass.config_entries.async_forward_entry_setups(entry, ["switch"])

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Unload a config entry."""
    _LOGGER.debug("Unloading B-Hyve Orchestrator entry: %s", entry.entry_id)

    unload_ok = await hass.config_entries.async_unload_platforms(entry, ["switch"])

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)

    return unload_ok
