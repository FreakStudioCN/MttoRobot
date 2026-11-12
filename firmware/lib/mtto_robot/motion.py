"""Keyframe gait and arm motion controller for MttoRobot."""

import asyncio

from .config import (
    ARM_DOWN_ANGLE,
    ARM_UP_ANGLE,
    DEFAULT_GAIT_AMPLITUDE,
    DEFAULT_GAIT_SPEED,
    DEFAULT_TURN_AMPLITUDE,
    GAIT_SEQUENCES,
    MAX_GAIT_AMPLITUDE,
    SERVO_STARTUP_STAGGER_MS,
    SERVO_STEP_MS,
)
from .servo import ServoController


class MttoRobot:
    def __init__(self):
        self.servos = ServoController()
        self.initialized = False
        self.moving = False
        self._walk_names = (
            "left_hip",
            "left_ankle",
            "right_hip",
            "right_ankle",
        )

    async def initialize(self):
        if self.initialized:
            return
        for joint in self.servos.joints:
            joint.home()
            await asyncio.sleep_ms(SERVO_STARTUP_STAGGER_MS)
        self.initialized = True
        print("[MTTO] servos ready")

    async def _move(self, targets, duration_ms=400):
        resolved = {}
        starts = {}
        for servo, target in targets.items():
            joint = self.servos.get(servo)
            resolved[joint] = float(target)
            current = joint.commanded_angle()
            starts[joint] = joint.home_angle if current is None else current
        frames = max(1, int(duration_ms) // SERVO_STEP_MS)
        for frame in range(1, frames + 1):
            ratio = frame / frames
            for joint, target in resolved.items():
                joint.write(starts[joint] + (target - starts[joint]) * ratio)
            await asyncio.sleep_ms(SERVO_STEP_MS)

    async def set_servo(self, servo, angle, speed=1.0):
        if speed <= 0:
            raise ValueError("speed must be > 0")
        await self.initialize()
        joint = self.servos.get(servo)
        await self._move({joint.name: angle}, max(1, int(500 / speed)))

    async def pose(self, targets, duration_ms=500):
        await self.initialize()
        normalized = {}
        for servo, angle in targets.items():
            normalized[self.servos.get(servo).name] = angle
        await self._move(normalized, duration_ms)

    async def home(self, duration_ms=800):
        await self.initialize()
        await self._move(
            {joint.name: joint.home_angle for joint in self.servos.joints},
            duration_ms,
        )

    async def center_all(self, duration_ms=800):
        await self.initialize()
        await self._move({joint.name: 90 for joint in self.servos.joints}, duration_ms)

    def _targets(self, deltas, amplitude, arm_phase=None):
        targets = {}
        for name in self._walk_names:
            joint = self.servos.get(name)
            targets[name] = joint.home_angle + deltas.get(name, 0) * amplitude
        if arm_phase is not None:
            if arm_phase > 0:
                targets["left_arm"] = ARM_UP_ANGLE
                targets["right_arm"] = ARM_DOWN_ANGLE
            else:
                targets["left_arm"] = ARM_DOWN_ANGLE
                targets["right_arm"] = ARM_UP_ANGLE
        return targets

    async def _run_gait(self, action, speed, amplitude, repeat, swing_arms):
        if speed <= 0:
            raise ValueError("speed must be > 0")
        if not 0 < amplitude <= MAX_GAIT_AMPLITUDE:
            raise ValueError("amplitude must be > 0 and <= {}".format(MAX_GAIT_AMPLITUDE))
        repeat = int(repeat)
        if repeat < 1:
            raise ValueError("repeat must be >= 1")
        if self.moving:
            raise OSError("robot is already moving")
        await self.initialize()
        self.moving = True
        try:
            for _ in range(repeat):
                for index, frame in enumerate(GAIT_SEQUENCES[action]):
                    deltas, duration_ms, hold_ms = frame
                    arm_phase = (1 if index % 2 else -1) if swing_arms else None
                    await self._move(
                        self._targets(deltas, amplitude, arm_phase),
                        max(1, int(duration_ms / speed)),
                    )
                    await asyncio.sleep_ms(max(0, int(hold_ms / speed)))
            await self.home(max(1, int(450 / speed)))
        except Exception:
            try:
                await self.home(300)
            except Exception:
                pass
            raise
        finally:
            self.moving = False

    async def forward(self, speed=DEFAULT_GAIT_SPEED, amplitude=DEFAULT_GAIT_AMPLITUDE,
                      repeat=1, swing_arms=False):
        await self._run_gait("forward", speed, amplitude, repeat, swing_arms)

    async def backward(self, speed=DEFAULT_GAIT_SPEED, amplitude=DEFAULT_GAIT_AMPLITUDE,
                       repeat=1, swing_arms=False):
        await self._run_gait("backward", speed, amplitude, repeat, swing_arms)

    async def turn_left(self, speed=DEFAULT_GAIT_SPEED, amplitude=DEFAULT_TURN_AMPLITUDE,
                        repeat=1, swing_arms=False):
        await self._run_gait("left", speed, amplitude, repeat, swing_arms)

    async def turn_right(self, speed=DEFAULT_GAIT_SPEED, amplitude=DEFAULT_TURN_AMPLITUDE,
                         repeat=1, swing_arms=False):
        await self._run_gait("right", speed, amplitude, repeat, swing_arms)

    async def left_arm_up(self, angle=ARM_UP_ANGLE, speed=1.0):
        await self.set_servo("left_arm", angle, speed)

    async def left_arm_down(self, angle=ARM_DOWN_ANGLE, speed=1.0):
        await self.set_servo("left_arm", angle, speed)

    async def right_arm_up(self, angle=ARM_UP_ANGLE, speed=1.0):
        await self.set_servo("right_arm", angle, speed)

    async def right_arm_down(self, angle=ARM_DOWN_ANGLE, speed=1.0):
        await self.set_servo("right_arm", angle, speed)

    async def arms_up(self, angle=ARM_UP_ANGLE, speed=1.0):
        if speed <= 0:
            raise ValueError("speed must be > 0")
        await self.pose(
            {"left_arm": angle, "right_arm": angle},
            max(1, int(500 / speed)),
        )

    async def arms_down(self, angle=ARM_DOWN_ANGLE, speed=1.0):
        if speed <= 0:
            raise ValueError("speed must be > 0")
        await self.pose(
            {"left_arm": angle, "right_arm": angle},
            max(1, int(500 / speed)),
        )

    async def swing_arms(self, up_angle=ARM_UP_ANGLE, speed=1.0, repeat=3):
        if speed <= 0:
            raise ValueError("speed must be > 0")
        repeat = int(repeat)
        if repeat < 1:
            raise ValueError("repeat must be >= 1")
        for _ in range(repeat):
            await self.pose(
                {"left_arm": up_angle, "right_arm": ARM_DOWN_ANGLE},
                max(1, int(500 / speed)),
            )
            await self.pose(
                {"left_arm": ARM_DOWN_ANGLE, "right_arm": up_angle},
                max(1, int(500 / speed)),
            )
        await self.arms_down(speed=speed)

    def detach_all(self):
        self.servos.detach_all()

