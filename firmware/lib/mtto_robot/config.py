"""Central hardware and motion configuration for MttoRobot."""

VERSION = "0.1.6"

# Onboard Waveshare ST7789 LCD.
LCD_SPI_ID = 2
LCD_SCLK = 39
LCD_MOSI = 38
LCD_MISO = 40
LCD_DC = 42
LCD_CS = 45
LCD_BL = 1
LCD_ROTATION = 90

# Servo PWM
SERVO_FREQUENCY_HZ = 50
SERVO_MIN_US = 500
SERVO_MAX_US = 2500
SERVO_STEP_MS = 20
SERVO_STARTUP_STAGGER_MS = 150
MAX_GAIT_AMPLITUDE = 1.8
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

def _gait_cycle(lean, first_hips, second_hips, timings):
    """Build two half-steps. Unlisted joints hold their commanded angles."""
    lean_timing, swing_timing, land_timing = timings
    frames = []
    for ankle_delta, (left_hip, right_hip) in (
        (-lean, first_hips),
        (lean, second_hips),
    ):
        frames.extend((
            ({"left_ankle": ankle_delta, "right_ankle": ankle_delta},) + lean_timing,
            ({"left_hip": left_hip, "right_hip": right_hip},) + swing_timing,
            ({"left_ankle": 0, "right_ankle": 0},) + land_timing,
        ))
    return tuple(frames)

# Side lean, hip deltas (left/right) for each half-step, then
# (transition_ms, hold_ms) for lean, swing, and landing.
_FORWARD_TIMINGS = ((320, 60), (420, 70), (280, 45))
_OTHER_GAIT_TIMINGS = ((320, 80), (420, 90), (300, 75))
GAIT_SEQUENCES = {
    # Retained as the six-frame baseline for the gait comparison plot.
    "forward": _gait_cycle(7, (18, -5), (-5, 18), _FORWARD_TIMINGS),
    "backward": _gait_cycle(10, (-16, 8), (8, -16), _OTHER_GAIT_TIMINGS),
    "left": _gait_cycle(12, (-12, 18), (6, -8), _OTHER_GAIT_TIMINGS),
    "right": _gait_cycle(12, (18, -12), (-8, 6), _OTHER_GAIT_TIMINGS),
}

# Fixed gait reference: 1600 ms/cycle.
# Deltas from calibrated home, ordered left hip, right hip, left ankle, right ankle.
FIXED_GAIT_PERIOD_MS = 1600
FORWARD_ANGLE_FRAMES = (
    (0, 0, -15, -21),
    (12.727922, 12.727922, -9.727922, -15.727922),
    (18, 18, 3, -3),
    (12.727922, 12.727922, 15.727922, 9.727922),
    (0, 0, 21, 15),
    (-12.727922, -12.727922, 15.727922, 9.727922),
    (-18, -18, 3, -3),
    (-12.727922, -12.727922, -9.727922, -15.727922),
)

# Backward shifts only the ankle sequence by half a cycle.
_REVERSED_ANKLE_PHASE = FORWARD_ANGLE_FRAMES[4:] + FORWARD_ANGLE_FRAMES[:4]

# During a turn, change the active hip only once the ankles have reached
# their side-lean targets. Hold the hip while the ankles transfer weight.
_TURN_HIP_DELTAS = (0, 20, 20, 20, 0, -20, -20, -20)
_LEFT_TURN_ANKLE_DELTAS = (
    (-15, -21),
    (-15, -21),
    (3, -3),
    (21, 15),
    (21, 15),
    (21, 15),
    (3, -3),
    (-15, -21),
)
# Mirrored ankle timing with a 5% reduction of the ankle swing, retaining
# the +3/-3 degree offsets. Directions are relative to the robot's body.
_RIGHT_TURN_ANKLE_DELTAS = (
    (20.1, 14.1),
    (20.1, 14.1),
    (3, -3),
    (-14.1, -20.1),
    (-14.1, -20.1),
    (-14.1, -20.1),
    (3, -3),
    (20.1, 14.1),
)
FIXED_GAIT_FRAMES = {
    "forward": FORWARD_ANGLE_FRAMES,
    "backward": tuple(hips[:2] + ankles[2:]
                      for hips, ankles in zip(FORWARD_ANGLE_FRAMES, _REVERSED_ANKLE_PHASE)),
    "left": tuple((0, hip) + ankles
                  for hip, ankles in zip(_TURN_HIP_DELTAS, _LEFT_TURN_ANKLE_DELTAS)),
    "right": tuple((hip, 0) + ankles
                   for hip, ankles in zip(_TURN_HIP_DELTAS, _RIGHT_TURN_ANKLE_DELTAS)),
}

# Joint order is left hip, right hip, left ankle, right ankle.
OTTO_GAIT_AMPLITUDES = {
    "forward": (30, 30, 30, 30),
    "backward": (30, 30, 30, 30),
    "left": (30, 0, 30, 30),
    "right": (0, 30, 30, 30),
}
OTTO_GAIT_OFFSETS = (0, 0, 5, -5)
OTTO_GAIT_FRAMES = 8
OTTO_GAIT_PERIOD_MS = 1600
OTTO_GAIT_SCALE = 0.6
OTTO_GAIT_ENTRY_MS = 600
SEQUENCE_HOME_MS = 600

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

