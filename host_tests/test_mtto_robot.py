"""CPython hardware-free regression test for MttoRobot."""

import asyncio
import pathlib
import sys
import tempfile
import types


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "firmware" / "lib"))


class FakePin:
    IN = 0
    OUT = 1

    def __init__(self, pin, *args, **kwargs):
        self.pin = pin


class FakePWM:
    def __init__(self, pin, freq=50):
        self.pin = pin
        self.freq = freq
        self.last_ns = None
        self.detached = False

    def duty_ns(self, value):
        self.last_ns = value

    def deinit(self):
        self.detached = True


class FakeI2S:
    RX = 0
    TX = 1
    MONO = 0


sys.modules["machine"] = types.SimpleNamespace(
    Pin=FakePin,
    PWM=FakePWM,
    I2S=FakeI2S,
)


async def fast_sleep_ms(_delay):
    return None


asyncio.sleep_ms = fast_sleep_ms

from mtto_robot import MttoRobot, SERVO_MAP  # noqa: E402
from mtto_robot.config import (  # noqa: E402
    AUDIO_ENABLED,
    MIC_SCK,
    MIC_SD,
    MIC_WS,
    SPK_BCLK,
    SPK_DIN,
    SPK_WS,
)


EXPECTED_MAP = (
    (1, "left_hip", "左腿旋转关节", 14, 1),
    (2, "left_ankle", "左脚关节", 12, 1),
    (3, "right_hip", "右腿旋转关节", 13, 1),
    (4, "right_ankle", "右脚关节", 11, 1),
    (5, "left_arm", "左手关节", 9, -1),
    (6, "right_arm", "右手关节", 15, 1),
)


async def test_motion():
    assert SERVO_MAP == EXPECTED_MAP
    robot = MttoRobot()
    assert robot.servos.get("left_leg").pin == 14
    assert robot.servos.get("right_foot").pin == 11
    assert robot.servos.get("left_arm").shaft_angle_for(72) == 108
    assert robot.servos.get("right_arm").shaft_angle_for(72) == 72

    await robot.home(1)
    assert robot.servos.angles() == {
        "left_hip": 90.0,
        "left_ankle": 90.0,
        "right_hip": 90.0,
        "right_ankle": 90.0,
        "left_arm": 108.0,
        "right_arm": 108.0,
    }

    await robot.forward(speed=1000, amplitude=1.5, repeat=2)
    await robot.backward(speed=1000, amplitude=1.5)
    await robot.turn_left(speed=1000, amplitude=1.0)
    await robot.turn_right(speed=1000, amplitude=1.0)
    await robot.left_arm_up(speed=1000)
    assert robot.servos.angles()["left_arm"] == 72.0
    await robot.left_arm_down(speed=1000)
    assert robot.servos.angles()["left_arm"] == 108.0
    await robot.right_arm_up(speed=1000)
    assert robot.servos.angles()["right_arm"] == 72.0
    await robot.right_arm_down(speed=1000)
    assert robot.servos.angles()["right_arm"] == 108.0
    await robot.arms_up(speed=1000)
    assert robot.servos.angles()["left_arm"] == 72.0
    assert robot.servos.angles()["right_arm"] == 72.0
    await robot.arms_down(speed=1000)
    assert robot.servos.angles()["left_arm"] == 108.0
    assert robot.servos.angles()["right_arm"] == 108.0
    await robot.swing_arms(speed=1000, repeat=2)
    assert robot.servos.angles()["left_arm"] == 108.0
    assert robot.servos.angles()["right_arm"] == 108.0
    await robot.forward(speed=1000, amplitude=1.0, swing_arms=True)
    await robot.set_servo(1, 100, speed=1000)
    await robot.set_servo("left_leg", 90, speed=1000)
    await robot.center_all(1)
    robot.detach_all()


def test_audio_map():
    assert AUDIO_ENABLED is True
    assert (MIC_SCK, MIC_WS, MIC_SD) == (21, 18, 8)
    assert (SPK_BCLK, SPK_WS, SPK_DIN) == (16, 6, 17)


def test_audio_volume_scaling():
    from mtto_robot.audio import _scale_pcm16

    source = bytes((0xE8, 0x03, 0x18, 0xFC))  # +1000, -1000
    assert _scale_pcm16(source, 0.1) == bytes((100, 0, 156, 255))


def test_servo_calibration_persistence():
    from mtto_robot import ServoCalibrator, ServoController

    with tempfile.TemporaryDirectory() as directory:
        calibration_path = str(pathlib.Path(directory) / "calibration.json")
        calibrator = ServoCalibrator(calibration_path=calibration_path)
        joint = calibrator.select("left_hip")
        assert calibrator.electrical_center() == 90
        assert calibrator.jog(-3) == -3.0
        assert joint.shaft_angle_for(90) == 87.0
        assert calibrator.save() == calibration_path
        calibrator.detach_all()

        restored = ServoController(calibration_path=calibration_path)
        assert restored.get("left_hip").offset == -3.0
        assert restored.get("right_hip").offset == 0
        restored.detach_all()


if __name__ == "__main__":
    asyncio.run(test_motion())
    test_audio_map()
    test_audio_volume_scaling()
    test_servo_calibration_persistence()
    print("test_mtto_robot: PASS")

