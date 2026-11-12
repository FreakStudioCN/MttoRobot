"""MttoRobot MicroPython motion and audio library."""

from .config import SERVO_PROFILES, VERSION
from .calibration import ServoCalibrator, run_calibration
from .motion import MttoRobot
from .servo import Joint, RawServo, ServoController

SERVO_MAP = tuple(
    (profile[0], profile[1], profile[2], profile[3], profile[6])
    for profile in SERVO_PROFILES
)

__all__ = (
    "MttoRobot",
    "RawServo",
    "Joint",
    "ServoController",
    "ServoCalibrator",
    "run_calibration",
    "SERVO_MAP",
    "VERSION",
)

