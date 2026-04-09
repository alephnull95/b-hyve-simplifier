from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

import aiohttp

_LOGGER = logging.getLogger(__name__)

API_BASE = "https://api.orbitbhyve.com/v1"


class BHyveApiError(Exception):
    """General API error."""


class BHyveAuthError(BHyveApiError):
    """Authentication failed."""


class BHyveAPI:
    """Async client for the Orbit B-Hyve cloud API."""

    def __init__(self, email: str, password: str, session: aiohttp.ClientSession):
        self._email = email
        self._password = password
        self._session = session
        self._token: Optional[str] = None
        self._user_id: Optional[str] = None

    # ---------------------------------------------------------
    # Authentication
    # ---------------------------------------------------------

    async def login(self) -> None:
        """Authenticate and store token."""
        url = f"{API_BASE}/session"

        payload = {
            "email": self._email,
            "password": self._password,
        }

        _LOGGER.debug("Authenticating with B-Hyve API")

        async with self._session.post(url, json=payload) as resp:
            if resp.status == 401:
                raise BHyveAuthError("Invalid email or password")

            if resp.status != 200:
                text = await resp.text()
                raise BHyveApiError(f"Login failed: {resp.status} - {text}")

            data = await resp.json()

        self._token = data.get("token")
        self._user_id = data.get("user_id")

        if not self._token:
            raise BHyveAuthError("Authentication succeeded but no token returned")

        _LOGGER.debug("B-Hyve authentication successful")

    # ---------------------------------------------------------
    # Internal request helper
    # ---------------------------------------------------------

    async def _request(self, method: str, path: str, **kwargs) -> Any:
        """Make an authenticated request."""
        if not self._token:
            raise BHyveAuthError("Not authenticated")

        url = f"{API_BASE}{path}"
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self._token}"

        async with self._session.request(method, url, headers=headers, **kwargs) as resp:
            if resp.status == 401:
                raise BHyveAuthError("Token expired or invalid")

            if resp.status >= 400:
                text = await resp.text()
                raise BHyveApiError(f"API error {resp.status}: {text}")

            if resp.status == 204:
                return None

            return await resp.json()

    # ---------------------------------------------------------
    # Device & Zone Discovery
    # ---------------------------------------------------------

    async def get_devices(self) -> List[Dict[str, Any]]:
        """Return all B-Hyve devices for the authenticated user."""
        _LOGGER.debug("Fetching B-Hyve devices")
        return await self._request("GET", f"/devices?user_id={self._user_id}")

    async def get_zones(self, device_id: str) -> List[Dict[str, Any]]:
        """Return zones for a specific controller."""
        _LOGGER.debug("Fetching zones for device %s", device_id)
        return await self._request("GET", f"/devices/{device_id}/zones")

    # ---------------------------------------------------------
    # Weather / Smart Watering Data
    # ---------------------------------------------------------

    async def get_weather(self, device_id: str) -> Dict[str, Any]:
        """Return weather and smart watering data for a controller."""
        _LOGGER.debug("Fetching weather data for device %s", device_id)
        return await self._request("GET", f"/devices/{device_id}/weather")

    # ---------------------------------------------------------
    # Zone Control
    # ---------------------------------------------------------

    async def start_watering(self, device_id: str, zone_id: str, duration: int) -> None:
        """Start watering a zone for a given duration (seconds)."""
        _LOGGER.debug(
            "Starting watering: device=%s zone=%s duration=%s",
            device_id,
            zone_id,
            duration,
        )

        payload = {
            "device_id": device_id,
            "zone_id": zone_id,
            "duration": duration,
        }

        await self._request("POST", "/watering/start", json=payload)

    async def stop_watering(self, device_id: str, zone_id: str) -> None:
        """Stop watering a zone."""
        _LOGGER.debug("Stopping watering: device=%s zone=%s", device_id, zone_id)

        payload = {
            "device_id": device_id,
            "zone_id": zone_id,
        }

        await self._request("POST", "/watering/stop", json=payload)

    # ---------------------------------------------------------
    # Convenience Helpers
    # ---------------------------------------------------------

    async def get_all_controllers_and_zones(self) -> Dict[str, Any]:
        """Return a normalized structure of all controllers and zones."""
        devices = await self.get_devices()

        controllers = []
        zones = []

        for dev in devices:
            if dev.get("type") != "sprinkler_timer":
                continue

            controller_id = dev["id"]
            controllers.append(dev)

            dev_zones = await self.get_zones(controller_id)
            for z in dev_zones:
                z["controller_id"] = controller_id
                zones.append(z)

        return {
            "controllers": controllers,
            "zones": zones,
        }
