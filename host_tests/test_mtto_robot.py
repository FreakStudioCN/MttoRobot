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
    def __init__(self, pin, freq=50, duty_u16=0):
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


async def test_servo_sequences():
    class TracedRobot(MttoRobot):
        def __init__(self):
            super().__init__()
            self.frames = []

        async def _move(self, targets, duration_ms=400):
            await super()._move(targets, duration_ms)
            self.frames.append((self.servos.angles(), duration_ms))

    robot = TracedRobot()
    try:
        await robot.play_servo_sequence([({1: 98}, 40, 0), ({"right_hip": 200}, 40, 0)])
    except ValueError:
        assert not robot.initialized
        assert not robot.frames
    else:
        raise AssertionError("invalid second frame should prevent all motion")

    await robot.play_servo_sequence([({1: 98}, 40, 0), ({"right_leg": 82}, 60, 0)], repeat=2)
    assert len(robot.frames) == 5
    assert robot.frames[1][0]["left_hip"] == 98
    assert robot.frames[1][0]["right_hip"] == 82
    assert robot.frames[-1][0]["left_hip"] == 90

    for action, hips, entry_ankles in (
        ("forward", (120, 120), (65, 55)),
        ("backward", (120, 120), (125, 115)),
        ("left", (120, 90), (65, 55)),
        ("right", (90, 120), (65, 55)),
    ):
        robot.frames.clear()
        await robot.otto_gait(action, period_ms=700, scale=1, repeat=2)
        assert len(robot.frames) == 18  # one entry, two cycles, one home
        entry = robot.frames[0][0]
        assert (entry["left_ankle"], entry["right_ankle"]) == entry_ankles
        quarter = robot.frames[2][0]
        assert (quarter["left_hip"], quarter["right_hip"]) == hips
        assert robot.frames[8][0] == robot.frames[16][0] == entry
        assert sum(duration for _, duration in robot.frames[1:9]) == 700
        assert all(robot.frames[-1][0][joint.name] == joint.home_angle
                   for joint in robot.servos.joints)
        assert all(not joint._servo._pwm.detached for joint in robot.servos.joints)

    for action, move, amplitude in (
        ("forward", robot.forward, 1.8),
        ("backward", robot.backward, 1.8),
    ):
        robot.frames.clear()
        await robot.otto_gait(action, period_ms=1600, scale=0.72, repeat=2)
        reference = robot.frames[:]
        robot.frames.clear()
        await move(speed=0.7, amplitude=amplitude, repeat=2)
        assert len(robot.frames) == len(reference) == 18
        for (actual, elapsed), (expected, expected_elapsed) in zip(robot.frames, reference):
            assert elapsed == expected_elapsed
            assert all(abs(actual[name] - expected[name]) < 0.001 for name in expected)
        assert all(not joint._servo._pwm.detached for joint in robot.servos.joints)

    for move, active_hip, fixed_hip in (
        (robot.turn_left, "right_hip", "left_hip"),
        (robot.turn_right, "left_hip", "right_hip"),
    ):
        robot.frames.clear()
        await move(speed=0.7, amplitude=1.2, repeat=2)
        assert len(robot.frames) == 18
        assert sum(duration for _, duration in robot.frames[1:9]) == 1600
        assert robot.frames[0][0] == robot.frames[8][0] == robot.frames[16][0]
        angles = [pose for pose, _ in robot.frames[:-1]]
        assert all(pose[fixed_hip] == 90 for pose in angles)
        assert {pose[active_hip] for pose in angles} == {66, 90, 114}
        for previous, current in zip(angles, angles[1:]):
            if previous[active_hip] != current[active_hip]:
                assert all(previous[ankle] == current[ankle] for ankle in
                           ("left_ankle", "right_ankle"))
        assert all(robot.frames[-1][0][joint.name] == joint.home_angle
                   for joint in robot.servos.joints)
        assert all(not joint._servo._pwm.detached for joint in robot.servos.joints)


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
    asyncio.run(test_servo_sequences())
    test_audio_map()
    test_audio_volume_scaling()
    test_servo_calibration_persistence()
    print("test_mtto_robot: PASS")

