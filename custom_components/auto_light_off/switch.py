"""Switch platform for Auto Gaszenie Świateł."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, RUNTIME_CONTROLLER, SWITCH_AUTO_OFF, SWITCH_MANUAL_BLOCK
from .room_controller import RoomController


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up switch entities."""
    controller: RoomController = entry.runtime_data[RUNTIME_CONTROLLER]
    async_add_entities(
        [
            AutoOffSwitch(controller),
            ManualBlockSwitch(controller),
        ]
    )


class AutoLightOffBaseEntity:
    """Shared base behavior for controller-driven entities."""

    _attr_has_entity_name = True

    def __init__(self, controller: RoomController) -> None:
        self.controller = controller

    @property
    def available(self) -> bool:
        return True

    @property
    def device_info(self):
        return self.controller.device_info

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.controller.async_add_listener(self.async_write_ha_state)
        )


class AutoOffSwitch(AutoLightOffBaseEntity, SwitchEntity):
    """Enable/disable automatic light off logic."""

    def __init__(self, controller: RoomController) -> None:
        super().__init__(controller)
        self._attr_unique_id = f"{DOMAIN}_{controller.room_id}_{SWITCH_AUTO_OFF}"
        self._attr_name = "Auto gaszenie"

    @property
    def is_on(self) -> bool:
        return self.controller.state.auto_off_enabled

    async def async_turn_on(self, **kwargs) -> None:
        self.controller.state.auto_off_enabled = True
        await self.controller.async_recompute_state()

    async def async_turn_off(self, **kwargs) -> None:
        self.controller.state.auto_off_enabled = False
        await self.controller.async_recompute_state()


class ManualBlockSwitch(AutoLightOffBaseEntity, SwitchEntity):
    """Manual block for the automatic light off logic."""

    def __init__(self, controller: RoomController) -> None:
        super().__init__(controller)
        self._attr_unique_id = f"{DOMAIN}_{controller.room_id}_{SWITCH_MANUAL_BLOCK}"
        self._attr_name = "Blokada auto gaszenia"

    @property
    def is_on(self) -> bool:
        return self.controller.state.manual_block_enabled

    async def async_turn_on(self, **kwargs) -> None:
        await self.controller.async_enable_manual_block()

    async def async_turn_off(self, **kwargs) -> None:
        await self.controller.async_disable_manual_block()
