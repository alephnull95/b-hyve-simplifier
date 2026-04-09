from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any, Dict, List, Optional

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later

from .const import DOMAIN, DATA_API, DATA_COORDINATOR

_LOGGER = logging.getLogger(__name__)


class RoutineExecutor:
    """Executes routines sequentially."""

    def __init__(self, hass: HomeAssistant, manager):
        self.hass = hass
        self.manager = manager
        self._current_task = None
        self._cancel_requested = False

    # ---------------------------------------------------------
    # Public API
    # ---------------------------------------------------------

    async def start_routine(self, routine_id: str):
        """Start a routine."""
        routine = self.manager.get_routine(routine_id)
        if not routine:
            _LOGGER.error("Routine not found: %s", routine_id)
            return

        if self._current_task:
            _LOGGER.warning("A routine is already running")
            return

        _LOGGER.info("Starting routine: %s", routine["name"])
        self._cancel_requested = False

        self._current_task = asyncio.create_task(self._run_routine(routine))

    async def stop_routine(self):
        """Stop the currently running routine."""
        if not self._current_task:
            return

        _LOGGER.info("Routine cancellation requested")
        self._cancel_requested = True

    # ---------------------------------------------------------
    # Internal Execution Logic
    # ---------------------------------------------------------

    async def _run_routine(self, routine: Dict[str, Any]):
        """Run all zones in sequence."""
        api = self.hass.data[DOMAIN][next(iter(self.hass.data[DOMAIN]))][DATA_API]
        coordinator = self.hass.data[DOMAIN][next(iter(self.hass.data[DOMAIN]))][
            DATA_COORDINATOR
        ]

        # Fire event
        self.hass.bus.async_fire(
            f"{DOMAIN}.routine_started", {"routine": routine["name"]}
        )

        for zone_id in routine["zones"]:
            if self._cancel_requested:
                break

            zone = next(
                (z for z in coordinator.data["zones"] if z["id"] == zone_id), None
            )
            if not zone:
                continue

            controller_id = zone["controller_id"]
            duration = 60  # default 1 minute — will be configurable later

            # Smart watering logic placeholder
            skip = False

            if skip:
                _LOGGER.info("Skipping zone %s due to smart watering", zone["name"])
                continue

            # Fire event
            self.hass.bus.async_fire(
                f"{DOMAIN}.zone_started",
                {"routine": routine["name"], "zone": zone["name"]},
            )

            # Start watering
            await api.start_watering(controller_id, zone_id, duration)

            # Wait for duration
            await asyncio.sleep(duration)

            # Stop watering
            await api.stop_watering(controller_id, zone_id)

            # Fire event
            self.hass.bus.async_fire(
                f"{DOMAIN}.zone_completed",
                {"routine": routine["name"], "zone": zone["name"]},
            )

        # Fire completion event
        self.hass.bus.async_fire(
            f"{DOMAIN}.routine_completed", {"routine": routine["name"]}
        )

        self._current_task = None
