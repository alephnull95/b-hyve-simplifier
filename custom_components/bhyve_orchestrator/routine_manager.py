from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from homeassistant.core import HomeAssistant

from .routine_executor import RoutineExecutor
from .const import CONF_ROUTINES, CONF_ZONES

_LOGGER = logging.getLogger(__name__)


class RoutineManager:
    """Manages routines and provides access to the executor."""

    def __init__(self, hass: HomeAssistant, config: Dict[str, Any]):
        self.hass = hass
        self.config = config

        self.routines = self._load_routines()
        self.executor = RoutineExecutor(hass, self)

    # ---------------------------------------------------------
    # Routine Loading
    # ---------------------------------------------------------

    def _load_routines(self) -> List[Dict[str, Any]]:
        """Load routines from config entry."""
        raw = self.config.get(CONF_ROUTINES, [])
        routines = []

        for idx, name in enumerate(raw):
            routines.append(
                {
                    "id": f"routine_{idx}",
                    "name": name,
                    "zones": self.config.get(CONF_ZONES, []),
                    "smart_override": None,  # future option
                }
            )

        _LOGGER.debug("Loaded routines: %s", routines)
        return routines

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------

    def get_routine(self, routine_id: str) -> Optional[Dict[str, Any]]:
        return next((r for r in self.routines if r["id"] == routine_id), None)

    def list_routines(self) -> List[Dict[str, Any]]:
        return self.routines
