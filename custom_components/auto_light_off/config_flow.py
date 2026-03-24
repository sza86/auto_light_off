"""Config flow for Auto Gaszenie Świateł."""
from __future__ import annotations

import uuid
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    CONF_DIAGNOSTICS_ENABLED,
    CONF_LIGHTS,
    CONF_MANUAL_BLOCK_TIMEOUT_HOURS,
    CONF_MANUAL_BLOCK_TIMEOUT_SECONDS,
    CONF_MODE,
    CONF_PIR_1,
    CONF_PIR_2,
    CONF_ROOM_ID,
    CONF_ROOM_NAME,
    CONF_TIMEOUT_MINUTES,
    CONF_TIMEOUT_SECONDS,
    DEFAULT_DIAGNOSTICS_ENABLED,
    DEFAULT_MANUAL_BLOCK_TIMEOUT_SECONDS,
    DEFAULT_MODE,
    DEFAULT_TIMEOUT_SECONDS,
    DOMAIN,
    MODE_MOTION,
    MODE_TIMER,
)


class AutoLightOffConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Auto Gaszenie Świateł."""

    VERSION = 1

    def __init__(self) -> None:
        self._base_input: dict[str, Any] = {}
        self._config_entry = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Collect the shared fields first."""
        errors: dict[str, str] = {}

        if user_input is not None:
            room_name = user_input.get(CONF_ROOM_NAME, "").strip()
            if not room_name:
                errors[CONF_ROOM_NAME] = "room_name_required"
            else:
                self._base_input = {
                    CONF_ROOM_NAME: room_name,
                    CONF_MODE: user_input.get(CONF_MODE, DEFAULT_MODE),
                }
                if self._base_input[CONF_MODE] == MODE_TIMER:
                    return await self.async_step_user_timer()
                return await self.async_step_user_motion()

        defaults = {
            CONF_ROOM_NAME: self._base_input.get(CONF_ROOM_NAME, ""),
            CONF_MODE: self._base_input.get(CONF_MODE, DEFAULT_MODE),
        }
        schema = self.add_suggested_values_to_schema(_build_base_schema(), user_input or defaults)
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_user_motion(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle details for motion mode."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_motion_details(user_input)
            if not errors:
                data = {
                    CONF_ROOM_ID: uuid.uuid4().hex,
                    CONF_ROOM_NAME: self._base_input[CONF_ROOM_NAME],
                    CONF_MODE: MODE_MOTION,
                    CONF_PIR_1: user_input[CONF_PIR_1],
                    CONF_PIR_2: user_input.get(CONF_PIR_2),
                    CONF_LIGHTS: user_input[CONF_LIGHTS],
                    CONF_TIMEOUT_SECONDS: int(user_input[CONF_TIMEOUT_MINUTES]) * 60,
                    CONF_MANUAL_BLOCK_TIMEOUT_SECONDS: int(user_input[CONF_MANUAL_BLOCK_TIMEOUT_HOURS]) * 3600,
                    CONF_DIAGNOSTICS_ENABLED: user_input[CONF_DIAGNOSTICS_ENABLED],
                }
                return self.async_create_entry(title=self._base_input[CONF_ROOM_NAME], data=_clean_entry_data(data))

        defaults = {
            CONF_TIMEOUT_MINUTES: DEFAULT_TIMEOUT_SECONDS // 60,
            CONF_MANUAL_BLOCK_TIMEOUT_HOURS: DEFAULT_MANUAL_BLOCK_TIMEOUT_SECONDS // 3600,
            CONF_DIAGNOSTICS_ENABLED: DEFAULT_DIAGNOSTICS_ENABLED,
        }
        schema = self.add_suggested_values_to_schema(_build_motion_schema(), user_input or defaults)
        return self.async_show_form(step_id="user_motion", data_schema=schema, errors=errors)

    async def async_step_user_timer(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle details for timer mode."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_timer_details(user_input)
            if not errors:
                data = {
                    CONF_ROOM_ID: uuid.uuid4().hex,
                    CONF_ROOM_NAME: self._base_input[CONF_ROOM_NAME],
                    CONF_MODE: MODE_TIMER,
                    CONF_PIR_1: None,
                    CONF_PIR_2: None,
                    CONF_LIGHTS: user_input[CONF_LIGHTS],
                    CONF_TIMEOUT_SECONDS: int(user_input[CONF_TIMEOUT_MINUTES]) * 60,
                    CONF_MANUAL_BLOCK_TIMEOUT_SECONDS: int(user_input[CONF_MANUAL_BLOCK_TIMEOUT_HOURS]) * 3600,
                    CONF_DIAGNOSTICS_ENABLED: user_input[CONF_DIAGNOSTICS_ENABLED],
                }
                return self.async_create_entry(title=self._base_input[CONF_ROOM_NAME], data=_clean_entry_data(data))

        defaults = {
            CONF_TIMEOUT_MINUTES: DEFAULT_TIMEOUT_SECONDS // 60,
            CONF_MANUAL_BLOCK_TIMEOUT_HOURS: DEFAULT_MANUAL_BLOCK_TIMEOUT_SECONDS // 3600,
            CONF_DIAGNOSTICS_ENABLED: DEFAULT_DIAGNOSTICS_ENABLED,
        }
        schema = self.add_suggested_values_to_schema(_build_timer_schema(), user_input or defaults)
        return self.async_show_form(step_id="user_timer", data_schema=schema, errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Select name and mode before showing mode-specific settings."""
        self._config_entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            room_name = user_input.get(CONF_ROOM_NAME, "").strip()
            if not room_name:
                errors[CONF_ROOM_NAME] = "room_name_required"
            else:
                self._base_input = {
                    CONF_ROOM_NAME: room_name,
                    CONF_MODE: user_input.get(CONF_MODE, DEFAULT_MODE),
                }
                if self._base_input[CONF_MODE] == MODE_TIMER:
                    return await self.async_step_reconfigure_timer()
                return await self.async_step_reconfigure_motion()

        defaults = {
            CONF_ROOM_NAME: self._config_entry.data.get(CONF_ROOM_NAME, ""),
            CONF_MODE: self._config_entry.data.get(CONF_MODE, DEFAULT_MODE),
        }
        schema = self.add_suggested_values_to_schema(_build_base_schema(), user_input or defaults)
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)

    async def async_step_reconfigure_motion(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Edit details for motion mode."""
        config_entry = self._config_entry or self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_motion_details(user_input)
            if not errors:
                updates = {
                    CONF_ROOM_NAME: self._base_input[CONF_ROOM_NAME],
                    CONF_MODE: MODE_MOTION,
                    CONF_PIR_1: user_input[CONF_PIR_1],
                    CONF_PIR_2: user_input.get(CONF_PIR_2),
                    CONF_LIGHTS: user_input[CONF_LIGHTS],
                    CONF_TIMEOUT_SECONDS: int(user_input[CONF_TIMEOUT_MINUTES]) * 60,
                    CONF_MANUAL_BLOCK_TIMEOUT_SECONDS: int(user_input[CONF_MANUAL_BLOCK_TIMEOUT_HOURS]) * 3600,
                    CONF_DIAGNOSTICS_ENABLED: user_input[CONF_DIAGNOSTICS_ENABLED],
                }
                self.hass.config_entries.async_update_entry(
                    config_entry,
                    title=self._base_input[CONF_ROOM_NAME],
                )
                return self.async_update_reload_and_abort(
                    config_entry,
                    data_updates=_clean_entry_data(updates),
                )

        defaults = _entry_defaults_for_motion(config_entry)
        schema = self.add_suggested_values_to_schema(_build_motion_schema(), user_input or defaults)
        return self.async_show_form(step_id="reconfigure_motion", data_schema=schema, errors=errors)

    async def async_step_reconfigure_timer(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Edit details for timer mode."""
        config_entry = self._config_entry or self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_timer_details(user_input)
            if not errors:
                updates = {
                    CONF_ROOM_NAME: self._base_input[CONF_ROOM_NAME],
                    CONF_MODE: MODE_TIMER,
                    CONF_PIR_1: None,
                    CONF_PIR_2: None,
                    CONF_LIGHTS: user_input[CONF_LIGHTS],
                    CONF_TIMEOUT_SECONDS: int(user_input[CONF_TIMEOUT_MINUTES]) * 60,
                    CONF_MANUAL_BLOCK_TIMEOUT_SECONDS: int(user_input[CONF_MANUAL_BLOCK_TIMEOUT_HOURS]) * 3600,
                    CONF_DIAGNOSTICS_ENABLED: user_input[CONF_DIAGNOSTICS_ENABLED],
                }
                self.hass.config_entries.async_update_entry(
                    config_entry,
                    title=self._base_input[CONF_ROOM_NAME],
                )
                return self.async_update_reload_and_abort(
                    config_entry,
                    data_updates=_clean_entry_data(updates),
                )

        defaults = _entry_defaults_for_timer(config_entry)
        schema = self.add_suggested_values_to_schema(_build_timer_schema(), user_input or defaults)
        return self.async_show_form(step_id="reconfigure_timer", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow handler."""
        return AutoLightOffOptionsFlow()


class AutoLightOffOptionsFlow(config_entries.OptionsFlow):
    """Options flow used by the gear icon in the integrations UI."""

    def __init__(self) -> None:
        self._base_input: dict[str, Any] = {}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Select name and mode before showing mode-specific settings."""
        errors: dict[str, str] = {}

        if user_input is not None:
            room_name = user_input.get(CONF_ROOM_NAME, "").strip()
            if not room_name:
                errors[CONF_ROOM_NAME] = "room_name_required"
            else:
                self._base_input = {
                    CONF_ROOM_NAME: room_name,
                    CONF_MODE: user_input.get(
                        CONF_MODE,
                        self.config_entry.data.get(CONF_MODE, DEFAULT_MODE),
                    ),
                }
                if self._base_input[CONF_MODE] == MODE_TIMER:
                    return await self.async_step_timer()
                return await self.async_step_motion()

        defaults = {
            CONF_ROOM_NAME: self.config_entry.data.get(CONF_ROOM_NAME, ""),
            CONF_MODE: self.config_entry.data.get(CONF_MODE, DEFAULT_MODE),
        }
        schema = self.add_suggested_values_to_schema(_build_base_schema(), user_input or defaults)
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)

    async def async_step_motion(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Edit an entry in motion mode from the options dialog."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_motion_details(user_input)
            if not errors:
                await self._async_save_updates(
                    {
                        CONF_ROOM_NAME: self._base_input[CONF_ROOM_NAME],
                        CONF_MODE: MODE_MOTION,
                        CONF_PIR_1: user_input[CONF_PIR_1],
                        CONF_PIR_2: user_input.get(CONF_PIR_2),
                        CONF_LIGHTS: user_input[CONF_LIGHTS],
                        CONF_TIMEOUT_SECONDS: int(user_input[CONF_TIMEOUT_MINUTES]) * 60,
                        CONF_MANUAL_BLOCK_TIMEOUT_SECONDS: int(user_input[CONF_MANUAL_BLOCK_TIMEOUT_HOURS]) * 3600,
                        CONF_DIAGNOSTICS_ENABLED: user_input[CONF_DIAGNOSTICS_ENABLED],
                    }
                )
                return self.async_create_entry(title="", data={})

        defaults = _entry_defaults_for_motion(self.config_entry)
        schema = self.add_suggested_values_to_schema(_build_motion_schema(), user_input or defaults)
        return self.async_show_form(step_id="motion", data_schema=schema, errors=errors)

    async def async_step_timer(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Edit an entry in timer mode from the options dialog."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_timer_details(user_input)
            if not errors:
                await self._async_save_updates(
                    {
                        CONF_ROOM_NAME: self._base_input[CONF_ROOM_NAME],
                        CONF_MODE: MODE_TIMER,
                        CONF_PIR_1: None,
                        CONF_PIR_2: None,
                        CONF_LIGHTS: user_input[CONF_LIGHTS],
                        CONF_TIMEOUT_SECONDS: int(user_input[CONF_TIMEOUT_MINUTES]) * 60,
                        CONF_MANUAL_BLOCK_TIMEOUT_SECONDS: int(user_input[CONF_MANUAL_BLOCK_TIMEOUT_HOURS]) * 3600,
                        CONF_DIAGNOSTICS_ENABLED: user_input[CONF_DIAGNOSTICS_ENABLED],
                    }
                )
                return self.async_create_entry(title="", data={})

        defaults = _entry_defaults_for_timer(self.config_entry)
        schema = self.add_suggested_values_to_schema(_build_timer_schema(), user_input or defaults)
        return self.async_show_form(step_id="timer", data_schema=schema, errors=errors)

    async def _async_save_updates(self, updates: dict[str, Any]) -> None:
        """Persist entry changes and reload the integration."""
        current_data = dict(self.config_entry.data)
        current_data.update(_clean_entry_data(updates))

        self.hass.config_entries.async_update_entry(
            self.config_entry,
            title=self._base_input[CONF_ROOM_NAME],
            data=current_data,
        )
        await self.hass.config_entries.async_reload(self.config_entry.entry_id)


def _clean_entry_data(data: dict[str, Any]) -> dict[str, Any]:
    """Remove keys with None values from stored entry data."""
    return {key: value for key, value in data.items() if value is not None}


def _entry_defaults_for_motion(config_entry) -> dict[str, Any]:
    """Return defaults for motion mode forms."""
    return {
        CONF_PIR_1: config_entry.data.get(CONF_PIR_1),
        CONF_PIR_2: config_entry.data.get(CONF_PIR_2),
        CONF_LIGHTS: config_entry.data.get(CONF_LIGHTS, []),
        CONF_TIMEOUT_MINUTES: int(
            config_entry.data.get(CONF_TIMEOUT_SECONDS, DEFAULT_TIMEOUT_SECONDS) / 60
        ),
        CONF_MANUAL_BLOCK_TIMEOUT_HOURS: int(
            config_entry.data.get(
                CONF_MANUAL_BLOCK_TIMEOUT_SECONDS,
                DEFAULT_MANUAL_BLOCK_TIMEOUT_SECONDS,
            )
            / 3600
        ),
        CONF_DIAGNOSTICS_ENABLED: config_entry.data.get(
            CONF_DIAGNOSTICS_ENABLED,
            DEFAULT_DIAGNOSTICS_ENABLED,
        ),
    }


def _entry_defaults_for_timer(config_entry) -> dict[str, Any]:
    """Return defaults for timer mode forms."""
    return {
        CONF_LIGHTS: config_entry.data.get(CONF_LIGHTS, []),
        CONF_TIMEOUT_MINUTES: int(
            config_entry.data.get(CONF_TIMEOUT_SECONDS, DEFAULT_TIMEOUT_SECONDS) / 60
        ),
        CONF_MANUAL_BLOCK_TIMEOUT_HOURS: int(
            config_entry.data.get(
                CONF_MANUAL_BLOCK_TIMEOUT_SECONDS,
                DEFAULT_MANUAL_BLOCK_TIMEOUT_SECONDS,
            )
            / 3600
        ),
        CONF_DIAGNOSTICS_ENABLED: config_entry.data.get(
            CONF_DIAGNOSTICS_ENABLED,
            DEFAULT_DIAGNOSTICS_ENABLED,
        ),
    }


def _build_base_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_ROOM_NAME): str,
            vol.Required(CONF_MODE): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(value=MODE_MOTION, label="Ruch"),
                        selector.SelectOptionDict(value=MODE_TIMER, label="Czasowy"),
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
        }
    )


def _build_motion_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_PIR_1): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
            vol.Optional(CONF_PIR_2): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
            vol.Required(CONF_LIGHTS): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["light", "switch"], multiple=True)
            ),
            vol.Required(
                CONF_TIMEOUT_MINUTES,
                default=DEFAULT_TIMEOUT_SECONDS // 60,
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=1440,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="min",
                )
            ),
            vol.Required(
                CONF_MANUAL_BLOCK_TIMEOUT_HOURS,
                default=DEFAULT_MANUAL_BLOCK_TIMEOUT_SECONDS // 3600,
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=168,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="h",
                )
            ),
            vol.Required(
                CONF_DIAGNOSTICS_ENABLED,
                default=DEFAULT_DIAGNOSTICS_ENABLED,
            ): selector.BooleanSelector(),
        }
    )


def _build_timer_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_LIGHTS): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["light", "switch"], multiple=True)
            ),
            vol.Required(
                CONF_TIMEOUT_MINUTES,
                default=DEFAULT_TIMEOUT_SECONDS // 60,
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=1440,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="min",
                )
            ),
            vol.Required(
                CONF_MANUAL_BLOCK_TIMEOUT_HOURS,
                default=DEFAULT_MANUAL_BLOCK_TIMEOUT_SECONDS // 3600,
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=168,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="h",
                )
            ),
            vol.Required(
                CONF_DIAGNOSTICS_ENABLED,
                default=DEFAULT_DIAGNOSTICS_ENABLED,
            ): selector.BooleanSelector(),
        }
    )


def _validate_motion_details(user_input: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    pir_1 = user_input.get(CONF_PIR_1)
    pir_2 = user_input.get(CONF_PIR_2)
    lights = user_input.get(CONF_LIGHTS, [])
    timeout_minutes = user_input.get(CONF_TIMEOUT_MINUTES, 0)
    manual_block_hours = user_input.get(CONF_MANUAL_BLOCK_TIMEOUT_HOURS, 0)

    if not pir_1:
        errors[CONF_PIR_1] = "pir_required_for_motion_mode"
    if pir_2 and pir_1 == pir_2:
        errors[CONF_PIR_2] = "duplicate_pir"
    if not lights:
        errors[CONF_LIGHTS] = "at_least_one_light"
    if timeout_minutes is None or int(timeout_minutes) < 1:
        errors[CONF_TIMEOUT_MINUTES] = "invalid_timeout"
    if manual_block_hours is None or int(manual_block_hours) < 1:
        errors[CONF_MANUAL_BLOCK_TIMEOUT_HOURS] = "invalid_timeout"
    return errors


def _validate_timer_details(user_input: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    lights = user_input.get(CONF_LIGHTS, [])
    timeout_minutes = user_input.get(CONF_TIMEOUT_MINUTES, 0)
    manual_block_hours = user_input.get(CONF_MANUAL_BLOCK_TIMEOUT_HOURS, 0)

    if not lights:
        errors[CONF_LIGHTS] = "at_least_one_light"
    if timeout_minutes is None or int(timeout_minutes) < 1:
        errors[CONF_TIMEOUT_MINUTES] = "invalid_timeout"
    if manual_block_hours is None or int(manual_block_hours) < 1:
        errors[CONF_MANUAL_BLOCK_TIMEOUT_HOURS] = "invalid_timeout"
    return errors
