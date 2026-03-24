"""Sensor platform for Auto Gaszenie Świateł."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    MODE_MOTION,
    RUNTIME_CONTROLLER,
    SENSOR_COUNTDOWN,
    SENSOR_LAST_MOTION,
    SENSOR_ROOM_STATE,
)
from .room_controller import RoomController


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensor entities."""
    controller: RoomController = entry.runtime_data[RUNTIME_CONTROLLER]

    entities: list[SensorEntity] = [
        CountdownSensor(controller),
        RoomStateSensor(controller),
    ]

    if controller.mode == MODE_MOTION:
        entities.insert(1, LastMotionSensor(controller))
    else:
        ent_reg = er.async_get(hass)
        entity_id = ent_reg.async_get_entity_id(
            "sensor", DOMAIN, f"{DOMAIN}_{controller.room_id}_{SENSOR_LAST_MOTION}"
        )
        if entity_id:
            ent_reg.async_remove(entity_id)

    async_add_entities(entities)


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


class CountdownSensor(AutoLightOffBaseEntity, SensorEntity):
    """Show countdown in MM:SS."""

    def __init__(self, controller: RoomController) -> None:
        super().__init__(controller)
        self._attr_unique_id = f"{DOMAIN}_{controller.room_id}_{SENSOR_COUNTDOWN}"
        self._attr_name = "Odliczanie do wyłączenia"
        self._attr_icon = "mdi:timer-outline"

    @property
    def native_value(self):
        return self.controller.state.countdown_remaining

    @property
    def extra_state_attributes(self):
        attrs = {
            "room_name": self.controller.room_name,
            "mode": self.controller.mode,
            "lights_on_count": len(self.controller.get_lights_on()),
            "timeout_seconds": self.controller.timeout_seconds,
        }
        if self.controller.uses_motion_mode():
            attrs["motion_detected"] = self.controller.is_motion_detected()
        return attrs


class LastMotionSensor(AutoLightOffBaseEntity, SensorEntity):
    """Show timestamp of last detected motion."""

    def __init__(self, controller: RoomController) -> None:
        super().__init__(controller)
        self._attr_unique_id = f"{DOMAIN}_{controller.room_id}_{SENSOR_LAST_MOTION}"
        self._attr_name = "Ostatni ruch"
        self._attr_device_class = SensorDeviceClass.TIMESTAMP
        self._attr_icon = "mdi:motion-sensor"

    @property
    def native_value(self):
        return self.controller.state.last_motion_ts


class RoomStateSensor(AutoLightOffBaseEntity, SensorEntity):
    """Expose the current internal room state."""

    def __init__(self, controller: RoomController) -> None:
        super().__init__(controller)
        self._attr_unique_id = f"{DOMAIN}_{controller.room_id}_{SENSOR_ROOM_STATE}"
        self._attr_name = "Stan auto gaszenia"
        self._attr_icon = "mdi:state-machine"

    @property
    def native_value(self):
        return self.controller.state.room_state

    @property
    def extra_state_attributes(self):
        attrs = {
            "room_name": self.controller.room_name,
            "mode": self.controller.mode,
            "auto_off_enabled": self.controller.state.auto_off_enabled,
            "manual_block_enabled": self.controller.state.manual_block_enabled,
            "manual_block_until": self.controller.state.manual_block_until,
            "lights_on_count": len(self.controller.get_lights_on()),
            "configured_lights_count": len(self.controller.lights),
        }
        if self.controller.uses_motion_mode():
            attrs["motion_detected"] = self.controller.is_motion_detected()
        return attrs
