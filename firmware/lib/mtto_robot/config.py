"""Central hardware and motion configuration for MttoRobot."""

VERSION = "0.1.6"

# Servo PWM
SERVO_FREQUENCY_HZ = 50
SERVO_MIN_US = 500
SERVO_MAX_US = 2500
SERVO_STEP_MS = 20
SERVO_STARTUP_STAGGER_MS = 150
MAX_GAIT_AMPLITUDE = 1.5
CALIBRATION_FILE = "/mtto_servo_calibration.json"

# id, name, position, GPIO, center, offset, direction, safe min, safe max, home
# Full logical range is enabled per the assembled-robot test requirement.
SERVO_PROFILES = (
    (1, "left_hip", "左腿旋转关节", 14, 90, 0, 1, 0, 180, 90),
    (2, "left_ankle", "左脚关节", 12, 90, 0, 1, 0, 180, 90),
    (3, "right_hip", "右腿旋转关节", 13, 90, 0, 1, 0, 180, 90),
    (4, "right_ankle", "右脚关节", 11, 90, 0, 1, 0, 180, 90),
    (5, "left_arm", "左手关节", 9, 90, 0, -1, 0, 180, 108),
    (6, "right_arm", "右手关节", 15, 90, 0, 1, 0, 180, 108),
)

SERVO_ALIASES = {
    "left_leg": "left_hip",
    "left_foot": "left_ankle",
    "right_leg": "right_hip",
    "right_foot": "right_ankle",
}

ARM_UP_ANGLE = 72
ARM_DOWN_ANGLE = 108

# Gait defaults confirmed during supported bench testing.
DEFAULT_GAIT_SPEED = 0.7
DEFAULT_GAIT_AMPLITUDE = 1.5
DEFAULT_TURN_AMPLITUDE = 1.0

# (logical angle deltas from home, transition_ms, hold_ms)
GAIT_SEQUENCES = {
    "forward": (
        ({"left_ankle": -10, "right_ankle": -10}, 220, 60),
        ({"left_hip": 16, "right_hip": -8}, 320, 80),
        ({"left_ankle": 10, "right_ankle": 10}, 220, 60),
        ({"left_hip": -8, "right_hip": 16}, 320, 80),
        ({}, 280, 100),
    ),
    "backward": (
        ({"left_ankle": -10, "right_ankle": -10}, 220, 60),
        ({"left_hip": -16, "right_hip": 8}, 320, 80),
        ({"left_ankle": 10, "right_ankle": 10}, 220, 60),
        ({"left_hip": 8, "right_hip": -16}, 320, 80),
        ({}, 280, 100),
    ),
    "left": (
        ({"left_ankle": -12, "right_ankle": -12}, 240, 60),
        ({"left_hip": -12, "right_hip": 18}, 360, 100),
        ({"left_ankle": 12, "right_ankle": 12}, 240, 60),
        ({"left_hip": 6, "right_hip": -8}, 300, 80),
        ({}, 300, 100),
    ),
    "right": (
        ({"left_ankle": -12, "right_ankle": -12}, 240, 60),
        ({"left_hip": 18, "right_hip": -12}, 360, 100),
        ({"left_ankle": 12, "right_ankle": 12}, 240, 60),
        ({"left_hip": -8, "right_hip": 6}, 300, 80),
        ({}, 300, 100),
    ),
}

# Audio pin map confirmed from the PCB schematic crop supplied on 2026-11-12.
# GPIO9/14/12/11/13/15 remain reserved exclusively for servos.
AUDIO_ENABLED = True
AUDIO_RATE = 16000
AUDIO_BITS = 16
AUDIO_BUFFER_BYTES = 32000

MIC_I2S_ID = 0
MIC_SCK = 21
MIC_WS = 18
MIC_SD = 8

SPK_I2S_ID = 1
SPK_BCLK = 16
SPK_WS = 6  # LRCLK in the schematic
SPK_DIN = 17
SPK_ENABLE = None
SPK_ENABLE_LEVEL = 1

