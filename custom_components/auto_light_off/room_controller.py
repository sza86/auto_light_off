"""Room controller for Auto Gaszenie Świateł."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DIAGNOSTICS_ENABLED,
    CONF_LIGHTS,
    CONF_MANUAL_BLOCK_TIMEOUT_SECONDS,
    CONF_MODE,
    CONF_PIR_1,
    CONF_PIR_2,
    CONF_ROOM_ID,
    CONF_ROOM_NAME,
    CONF_TIMEOUT_SECONDS,
    DOMAIN,
    MODE_MOTION,
    MODE_TIMER,
    STATE_BLOCKED,
    STATE_COUNTDOWN,
    STATE_DISABLED,
    STATE_IDLE,
    STATE_LIGHTS_OFF,
    STATE_MOTION,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class RoomRuntimeState:
    """In-memory runtime state for a room."""

    auto_off_enabled: bool = True
    manual_block_enabled: bool = False
    room_state: str = STATE_IDLE
    countdown_remaining: str = "00:00"
    last_motion_ts: datetime | None = None
    manual_block_until: datetime | None = None
    countdown_deadline: datetime | None = None


class RoomController:
    """Handle runtime logic for one room/config entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.data = dict(entry.data)

        self.room_id: str = self.data[CONF_ROOM_ID]
        self.room_name: str = self.data[CONF_ROOM_NAME]
        self.mode: str = self.data.get(CONF_MODE, MODE_MOTION)
        self.pir_1: str | None = self.data.get(CONF_PIR_1)
        self.pir_2: str | None = self.data.get(CONF_PIR_2)
        self.lights: list[str] = list(self.data[CONF_LIGHTS])
        self.timeout_seconds: int = int(self.data[CONF_TIMEOUT_SECONDS])
        self.manual_block_timeout_seconds: int = int(
            self.data[CONF_MANUAL_BLOCK_TIMEOUT_SECONDS]
        )
        self.diagnostics_enabled: bool = bool(
            self.data.get(CONF_DIAGNOSTICS_ENABLED, False)
        )

        self.state = RoomRuntimeState()

        self._listeners: list[Callable[[], None]] = []
        self._unsubs: list[CALLBACK_TYPE] = []
        self._countdown_task: asyncio.Task | None = None
        self._manual_block_unsub: CALLBACK_TYPE | None = None

    async def async_setup(self) -> None:
        """Set up the controller listeners."""
        self._register_listeners()
        await self.async_recompute_state()
        self._log_debug("Controller setup complete (mode=%s)", self.mode)

    async def async_unload(self) -> None:
        """Unload listeners and timers."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

        if self._manual_block_unsub:
            self._manual_block_unsub()
            self._manual_block_unsub = None

        await self.async_cancel_countdown()
        self._log_debug("Controller unloaded")

    @property
    def device_info(self) -> DeviceInfo:
        """Return device registry info for the room."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.room_id)},
            name=self.room_name,
            manufacturer="sza86",
            model="Auto Gaszenie Świateł - Pokój",
            entry_type=DeviceEntryType.SERVICE,
        )

    @callback
    def async_add_listener(self, update_callback: Callable[[], None]) -> CALLBACK_TYPE:
        """Register an entity update callback."""
        self._listeners.append(update_callback)

        @callback
        def _remove_listener() -> None:
            if update_callback in self._listeners:
                self._listeners.remove(update_callback)

        return _remove_listener

    @callback
    def _publish_state(self) -> None:
        """Notify entities that state changed."""
        for listener in list(self._listeners):
            listener()

    def _log_debug(self, message: str, *args) -> None:
        if self.diagnostics_enabled:
            _LOGGER.debug("[%s] " + message, self.room_name, *args)

    def uses_motion_mode(self) -> bool:
        return self.mode == MODE_MOTION

    def uses_timer_mode(self) -> bool:
        return self.mode == MODE_TIMER

    def is_motion_detected(self) -> bool:
        """Return True if any configured PIR currently detects motion."""
        if not self.uses_motion_mode():
            return False

        pir_1_state = self.hass.states.get(self.pir_1) if self.pir_1 else None
        pir_2_state = self.hass.states.get(self.pir_2) if self.pir_2 else None
        return bool(
            (pir_1_state and pir_1_state.state == "on")
            or (pir_2_state and pir_2_state.state == "on")
        )

    def get_controlled_entities_on(self) -> list[str]:
        """Return the configured light/switch entities that are currently on."""
        return [
            entity_id
            for entity_id in self.lights
            if (state := self.hass.states.get(entity_id)) and state.state == "on"
        ]

    def get_lights_on(self) -> list[str]:
        """Backward-compatible alias used by entity attributes."""
        return self.get_controlled_entities_on()

    def is_any_light_on(self) -> bool:
        """Return True if any configured light/switch entity is on."""
        return bool(self.get_controlled_entities_on())

    def _register_listeners(self) -> None:
        entities = [*self.lights]
        if self.pir_1:
            entities.append(self.pir_1)
        if self.pir_2:
            entities.append(self.pir_2)

        self._unsubs.append(
            async_track_state_change_event(
                self.hass,
                entities,
                self._handle_state_change,
            )
        )

    async def _handle_state_change(self, event) -> None:
        entity_id = event.data.get("entity_id")
        new_state = event.data.get("new_state")
        old_state = event.data.get("old_state")

        pir_entities = {eid for eid in (self.pir_1, self.pir_2) if eid}
        if entity_id in pir_entities and new_state and new_state.state == "on":
            self.state.last_motion_ts = dt_util.utcnow()
            self._log_debug("Motion detected by %s", entity_id)
            if self.state.room_state == STATE_COUNTDOWN:
                await self.async_reset_countdown()

        if self.uses_timer_mode() and entity_id in self.lights:
            old_val = old_state.state if old_state else None
            new_val = new_state.state if new_state else None
            if old_val != "on" and new_val == "on":
                self._log_debug("Timer mode: light %s turned on, resetting countdown", entity_id)
                await self.async_reset_countdown(force_start=True)

        await self.async_recompute_state()

    async def async_recompute_state(self) -> None:
        """Recompute the room state based on lights, mode, motion, and switches."""
        await self._check_manual_block_expiry()

        if not self.state.auto_off_enabled:
            if self.state.room_state != STATE_DISABLED:
                self._log_debug("State -> disabled")
            self.state.room_state = STATE_DISABLED
            await self.async_cancel_countdown()
            self._publish_state()
            return

        if self.state.manual_block_enabled:
            if self.state.room_state != STATE_BLOCKED:
                self._log_debug("State -> blocked")
            self.state.room_state = STATE_BLOCKED
            await self.async_cancel_countdown()
            self._publish_state()
            return

        if not self.is_any_light_on():
            if self.state.room_state != STATE_IDLE:
                self._log_debug("State -> idle")
            self.state.room_state = STATE_IDLE
            await self.async_cancel_countdown()
            self.state.countdown_remaining = "00:00"
            self._publish_state()
            return

        if self.uses_timer_mode():
            if self.state.room_state != STATE_COUNTDOWN:
                self._log_debug("State -> countdown (timer mode)")
            self.state.room_state = STATE_COUNTDOWN
            await self.async_start_countdown()
            self._publish_state()
            return

        if self.is_motion_detected():
            if self.state.room_state != STATE_MOTION:
                self._log_debug("State -> motion")
            self.state.room_state = STATE_MOTION
            await self.async_cancel_countdown()
            self.state.countdown_remaining = "00:00"
            self._publish_state()
            return

        if self.state.room_state != STATE_COUNTDOWN:
            self._log_debug("State -> countdown (motion mode)")
        self.state.room_state = STATE_COUNTDOWN
        await self.async_start_countdown()
        self._publish_state()

    async def async_start_countdown(self) -> None:
        """Start the countdown if it is not already running."""
        now = dt_util.utcnow()
        if self.state.countdown_deadline is None:
            self.state.countdown_deadline = now + timedelta(seconds=self.timeout_seconds)
            self._log_debug("Countdown started for %s seconds", self.timeout_seconds)

        if self._countdown_task is None or self._countdown_task.done():
            self._countdown_task = self.hass.async_create_task(self._countdown_loop())

    async def async_reset_countdown(self, force_start: bool = False) -> None:
        """Reset the countdown to the full timeout."""
        self.state.countdown_deadline = dt_util.utcnow() + timedelta(seconds=self.timeout_seconds)
        self.state.countdown_remaining = f"{self.timeout_seconds // 60:02d}:{self.timeout_seconds % 60:02d}"
        self._log_debug("Countdown reset to %s seconds", self.timeout_seconds)
        if force_start:
            self.state.room_state = STATE_COUNTDOWN
            if self._countdown_task is None or self._countdown_task.done():
                self._countdown_task = self.hass.async_create_task(self._countdown_loop())
        self._publish_state()

    async def async_cancel_countdown(self) -> None:
        """Cancel the countdown task."""
        self.state.countdown_deadline = None
        self.state.countdown_remaining = "00:00"
        if self._countdown_task and not self._countdown_task.done():
            self._countdown_task.cancel()
        self._countdown_task = None

    async def _countdown_loop(self) -> None:
        """Update countdown and turn off lights when it expires."""
        try:
            while self.state.room_state == STATE_COUNTDOWN and self.state.countdown_deadline:
                now = dt_util.utcnow()
                remaining = int((self.state.countdown_deadline - now).total_seconds())

                if remaining <= 0:
                    self._log_debug("Countdown finished, turning off lights")
                    await self.async_turn_off_lights()
                    self.state.room_state = STATE_LIGHTS_OFF
                    self.state.countdown_remaining = "00:00"
                    self._publish_state()
                    await self.async_recompute_state()
                    return

                minutes = remaining // 60
                seconds = remaining % 60
                self.state.countdown_remaining = f"{minutes:02d}:{seconds:02d}"
                self._publish_state()
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            self._log_debug("Countdown task cancelled")

    async def async_enable_manual_block(self) -> None:
        """Enable the manual block and schedule auto-expiry."""
        self.state.manual_block_enabled = True
        self.state.manual_block_until = dt_util.utcnow() + timedelta(
            seconds=self.manual_block_timeout_seconds
        )
        self._log_debug(
            "Manual block enabled for %s seconds", self.manual_block_timeout_seconds
        )

        if self._manual_block_unsub:
            self._manual_block_unsub()

        self._manual_block_unsub = async_call_later(
            self.hass,
            self.manual_block_timeout_seconds,
            self._handle_manual_block_expired,
        )

        await self.async_recompute_state()

    async def async_disable_manual_block(self) -> None:
        """Disable the manual block."""
        self.state.manual_block_enabled = False
        self.state.manual_block_until = None
        self._log_debug("Manual block disabled")

        if self._manual_block_unsub:
            self._manual_block_unsub()
            self._manual_block_unsub = None

        await self.async_recompute_state()

    @callback
    def _handle_manual_block_expired(self, _now) -> None:
        """Handle the scheduled expiry of the manual block."""
        self._manual_block_unsub = None
        self.hass.async_create_task(self._async_handle_manual_block_expired())

    async def _async_handle_manual_block_expired(self) -> None:
        self._log_debug("Manual block expired automatically")
        self.state.manual_block_enabled = False
        self.state.manual_block_until = None
        await self.async_recompute_state()

    async def _check_manual_block_expiry(self) -> None:
        """Clear expired manual block when recomputing state."""
        if (
            self.state.manual_block_enabled
            and self.state.manual_block_until
            and dt_util.utcnow() >= self.state.manual_block_until
        ):
            self._log_debug("Manual block expired during recompute")
            self.state.manual_block_enabled = False
            self.state.manual_block_until = None
            if self._manual_block_unsub:
                self._manual_block_unsub()
                self._manual_block_unsub = None

    async def async_turn_off_lights(self) -> None:
        """Turn off all currently-on configured light/switch entities."""
        entities_on = self.get_controlled_entities_on()
        if not entities_on:
            return

        light_entities = [entity_id for entity_id in entities_on if entity_id.startswith("light.")]
        switch_entities = [entity_id for entity_id in entities_on if entity_id.startswith("switch.")]

        if light_entities:
            await self.hass.services.async_call(
                "light",
                "turn_off",
                {"entity_id": light_entities},
                blocking=True,
            )

        if switch_entities:
            await self.hass.services.async_call(
                "switch",
                "turn_off",
                {"entity_id": switch_entities},
                blocking=True,
            )

        self._log_debug(
            "Turned off entities - lights: %s, switches: %s",
            light_entities,
            switch_entities,
        )
