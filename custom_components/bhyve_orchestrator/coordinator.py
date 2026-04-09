from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any, Dict, List

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import BHyveAPI
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class BHyveCoordinator(DataUpdateCoordinator):
    """Coordinator to poll B-Hyve for zone + weather state."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: BHyveAPI,
        update_interval: timedelta = timedelta(seconds=30),
    ):
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_coordinator",
            update_interval=update_interval,
        )
        self.api = api

    async def _async_update_data(self) -> Dict[str, Any]:
        """Fetch latest data from B-Hyve."""
        try:
            data = await self.api.get_all_controllers_and_zones()

            controllers = data["controllers"]
            zones = data["zones"]

            # Fetch weather for each controller
            weather_data = {}
            for controller in controllers:
                cid = controller["id"]
                try:
                    weather_data[cid] = await self.api.get_weather(cid)
                except Exception as err:
                    _LOGGER.warning(
                        "Failed to fetch weather for controller %s: %s", cid, err
                    )
                    weather_data[cid] = {}

            return {
                "controllers": controllers,
                "zones": zones,
                "weather": weather_data,
            }

        except Exception as err:
            raise UpdateFailed(f"Error updating B-Hyve data: {err}") from err
