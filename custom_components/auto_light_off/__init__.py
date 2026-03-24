"""Auto Gaszenie Świateł integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PLATFORMS, RUNTIME_CONTROLLER
from .room_controller import RoomController

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the integration from yaml (not used)."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Auto Gaszenie Świateł from a config entry."""
    controller = RoomController(hass, entry)
    entry.runtime_data = {RUNTIME_CONTROLLER: controller}

    await controller.async_setup()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    _LOGGER.debug("Setup entry %s (%s)", entry.title, entry.entry_id)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    controller: RoomController = entry.runtime_data[RUNTIME_CONTROLLER]
    await controller.async_unload()

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        _LOGGER.debug("Unloaded entry %s (%s)", entry.title, entry.entry_id)

    return unload_ok
