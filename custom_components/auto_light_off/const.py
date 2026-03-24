"""Constants for Auto Gaszenie Świateł."""

DOMAIN = "auto_light_off"
PLATFORMS = ["switch", "sensor"]

CONF_ROOM_ID = "room_id"
CONF_ROOM_NAME = "room_name"
CONF_MODE = "mode"
CONF_PIR_1 = "pir_1"
CONF_PIR_2 = "pir_2"
CONF_LIGHTS = "lights"
CONF_TIMEOUT_SECONDS = "timeout_seconds"
CONF_MANUAL_BLOCK_TIMEOUT_SECONDS = "manual_block_timeout_seconds"
CONF_DIAGNOSTICS_ENABLED = "diagnostics_enabled"

CONF_TIMEOUT_MINUTES = "timeout_minutes"
CONF_MANUAL_BLOCK_TIMEOUT_HOURS = "manual_block_timeout_hours"

MODE_MOTION = "motion"
MODE_TIMER = "timer"
MODE_OPTIONS = [MODE_MOTION, MODE_TIMER]

DEFAULT_MODE = MODE_MOTION
DEFAULT_TIMEOUT_SECONDS = 1800  # 30 minutes
DEFAULT_MANUAL_BLOCK_TIMEOUT_SECONDS = 28800  # 8 hours
DEFAULT_DIAGNOSTICS_ENABLED = False

STATE_IDLE = "idle"
STATE_MOTION = "motion"
STATE_COUNTDOWN = "countdown"
STATE_BLOCKED = "blocked"
STATE_DISABLED = "disabled"
STATE_LIGHTS_OFF = "lights_off"

SWITCH_AUTO_OFF = "auto_off"
SWITCH_MANUAL_BLOCK = "manual_block"

SENSOR_COUNTDOWN = "countdown"
SENSOR_LAST_MOTION = "last_motion"
SENSOR_ROOM_STATE = "room_state"

RUNTIME_CONTROLLER = "controller"
