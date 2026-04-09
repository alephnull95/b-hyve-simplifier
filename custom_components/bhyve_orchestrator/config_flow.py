from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, DATA_API, DATA_COORDINATOR
from .coordinator import BHyveCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
):
    """Set up zone switches from config entry."""
    data = hass.data[DOMAIN][entry.entry_id]

    api = data[DATA_API]
    coordinator: BHyveCoordinator = data[DATA_COORDINATOR]

    await coordinator.async_config_entry_first_refresh()

    entities = []

    for zone in coordinator.data["zones"]:
        entities.append(BHyveZoneSwitch(api, coordinator, zone))

    async_add_entities(entities)


class BHyveZoneSwitch(SwitchEntity):
    """Representation of a B-Hyve irrigation zone."""

    def __init__(self, api, coordinator, zone: Dict[str, Any]):
        self._api = api
        self._coordinator = coordinator
        self._zone = zone
        self._zone_id = zone["id"]
        self._controller_id = zone["controller_id"]
        self._attr_name = zone.get("name", f"Zone {self._zone_id}")
        self._attr_unique_id = f"{self._controller_id}_{self._zone_id}"

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool:
        """Return True if the zone is currently watering."""
        # B-Hyve API doesn't expose real-time zone state directly,
        # so we infer from coordinator data if available.
        # Placeholder for now — will refine in Phase 5.
        return False

    @property
    def device_info(self) -> DeviceInfo:
        """Group zones under their controller."""
        controller = next(
            (
                c
                for c in self._coordinator.data["controllers"]
                if c["id"] == self._controller_id
            ),
            None,
        )

        return DeviceInfo(
            identifiers={(DOMAIN, self._controller_id)},
            name=controller.get("name", "B-Hyve Controller"),
            manufacturer="Orbit",
            model=controller.get("type", "sprinkler_timer"),
        )

    async def async_turn_on(self, **kwargs):
        """Start watering this zone."""
        duration = kwargs.get("duration", 60)  # default 1 minute
        _LOGGER.debug(
            "Turning on zone %s for %s seconds", self._zone_id, duration
        )
        await self._api.start_watering(self._controller_id, self._zone_id, duration)
        await self._coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs):
        """Stop watering this zone."""
        _LOGGER.debug("Turning off zone %s", self._zone_id)
        await self._api.stop_watering(self._controller_id, self._zone_id)
        await self._coordinator.async_request_refresh()

    async def async_update(self):
        """Manual update."""
        await self._coordinator.async_request_refresh()
