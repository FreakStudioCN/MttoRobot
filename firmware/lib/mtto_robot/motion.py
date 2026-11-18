"""Keyframe gait and arm motion controller for MttoRobot."""

import asyncio
import math

from .config import (
    ARM_DOWN_ANGLE,
    ARM_UP_ANGLE,
    DEFAULT_GAIT_AMPLITUDE,
    DEFAULT_GAIT_SPEED,
    DEFAULT_TURN_AMPLITUDE,
    FIXED_GAIT_FRAMES,
    FIXED_GAIT_PERIOD_MS,
    MAX_GAIT_AMPLITUDE,
    OTTO_GAIT_AMPLITUDES,
    OTTO_GAIT_ENTRY_MS,
    OTTO_GAIT_FRAMES,
    OTTO_GAIT_OFFSETS,
    OTTO_GAIT_PERIOD_MS,
    OTTO_GAIT_SCALE,
    SEQUENCE_HOME_MS,
    SERVO_STARTUP_STAGGER_MS,
    SERVO_STEP_MS,
)
from .servo import ServoController


GAIT_JOINTS = ("left_hip", "right_hip", "left_ankle", "right_ankle")


def _cycle_frames(targets, period_ms):
    ticks = period_ms // SERVO_STEP_MS
    previous_tick = 0
    for index, pose in enumerate(targets, 1):
        end_tick = index * ticks // len(targets)
        yield pose, (end_tick - previous_tick) * SERVO_STEP_MS, 0
        previous_tick = end_tick


class MttoRobot:
    def __init__(self):
        self.servos = ServoController()
        self.initialized = False
        self.moving = False
        self._gait_profiles = {}

    def gait_profile(self, action):
        """Return (frames, period_ms) for an internal gait name."""
        return self._gait_profiles.get(action, (FIXED_GAIT_FRAMES[action], FIXED_GAIT_PERIOD_MS))

    def set_gait_profile(self, action, frames, period_ms):
        """Replace an eight-frame profile in RAM after validating every target."""
        if self.moving:
            raise ValueError("Robot is moving")
        defaults = FIXED_GAIT_FRAMES[action]
        if type(period_ms) is not int or not 800 <= period_ms <= 3000:
            raise ValueError("period_ms must be an integer from 800 to 3000")
        if not isinstance(frames, (tuple, list)) or len(frames) != len(defaults):
            raise ValueError("Provide exactly eight gait frames")
        normalized = []
        for frame in frames:
            if not isinstance(frame, (list, tuple)) or len(frame) != len(GAIT_JOINTS):
                raise ValueError("Each frame needs four joint offsets")
            if any(type(value) not in (int, float) or not -28 <= value <= 28 for value in frame):
                raise ValueError("Each offset must be between -28 and 28 degrees")
            # Check the calibrated targets at the maximum Wi-Fi amplitude.
            targets = self._targets(dict(zip(GAIT_JOINTS, frame)), 1.2)
            self._prepare_frame((targets, SERVO_STEP_MS, 0))
            normalized.append(tuple(frame))
        self._gait_profiles[action] = (tuple(normalized), period_ms)

    def reset_gait_profile(self, action):
        if self.moving:
            raise ValueError("Robot is moving")
        self._gait_profiles.pop(action, None)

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

    async def play_servo_sequence(self, frames, repeat=1):
        """Play (logical targets, transition_ms, hold_ms) frames and return home once."""
        await self._play_sequence(frames, repeat)

    async def _play_sequence(self, frames, repeat, entry=None):
        if self.moving:
            raise OSError("robot is already moving")
        if not isinstance(repeat, int) or repeat < 1:
            raise ValueError("repeat must be a positive integer")
        prepared = tuple(self._prepare_frame(frame) for frame in frames)
        if not prepared:
            raise ValueError("sequence needs at least one frame")
        if entry is not None:
            entry = self._prepare_frame(entry)

        self.moving = True
        try:
            await self.initialize()
            if entry is not None:
                await self._move(entry[0], entry[1])
            for _ in range(repeat):
                for targets, transition_ms, hold_ms in prepared:
                    await self._move(targets, transition_ms)
                    if hold_ms:
                        await asyncio.sleep_ms(hold_ms)
            await self.home(SEQUENCE_HOME_MS)
        finally:
            self.moving = False

    def _prepare_frame(self, frame):
        targets, transition_ms, hold_ms = frame
        if not isinstance(transition_ms, int) or transition_ms < SERVO_STEP_MS:
            raise ValueError("transition_ms must be an integer of at least {}".format(
                SERVO_STEP_MS
            ))
        if not isinstance(hold_ms, int) or hold_ms < 0:
            raise ValueError("hold_ms must be a nonnegative integer")
        normalized = {}
        for servo, angle in targets.items():
            joint = self.servos.get(servo)
            angle = float(angle)
            if not (joint.min_angle <= angle <= joint.max_angle
                    and 0 <= joint.shaft_angle_for(angle) <= 180):
                raise ValueError("{} target outside its calibrated range".format(joint.name))
            normalized[joint.name] = angle
        if not normalized:
            raise ValueError("frame needs at least one servo target")
        return normalized, transition_ms, hold_ms

    async def otto_gait(self, action, period_ms=OTTO_GAIT_PERIOD_MS,
                        repeat=1, scale=OTTO_GAIT_SCALE):
        """Sample an Otto-style cycle into eight angle transitions."""
        if action not in OTTO_GAIT_AMPLITUDES:
            raise ValueError("action must be forward, backward, left or right")
        if not isinstance(period_ms, int) or period_ms < OTTO_GAIT_FRAMES * SERVO_STEP_MS:
            raise ValueError("period_ms is too short for eight servo frames")
        if not 0 < scale <= 1:
            raise ValueError("scale must be > 0 and <= 1")

        amplitudes = OTTO_GAIT_AMPLITUDES[action]
        ankle_phase = math.pi / 2 if action == "backward" else -math.pi / 2
        phases = (0, 0, ankle_phase, ankle_phase)
        homes = tuple(self.servos.get(name).home_angle for name in GAIT_JOINTS)
        poses = []
        for sample in range(OTTO_GAIT_FRAMES):
            phase = 2 * math.pi * sample / OTTO_GAIT_FRAMES
            targets = {}
            for index, name in enumerate(GAIT_JOINTS):
                delta = amplitudes[index] * math.sin(phase + phases[index])
                targets[name] = homes[index] + scale * (OTTO_GAIT_OFFSETS[index] + delta)
            poses.append(targets)

        frames = _cycle_frames(poses[1:] + poses[:1], period_ms)
        await self._play_sequence(frames, repeat, (poses[0], OTTO_GAIT_ENTRY_MS, 0))

    def _targets(self, deltas, amplitude, arm_phase=None):
        targets = {}
        for name, delta in deltas.items():
            joint = self.servos.get(name)
            targets[name] = joint.home_angle + delta * amplitude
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

        angles, nominal_period_ms = self.gait_profile(action)
        base_amplitude = (DEFAULT_TURN_AMPLITUDE if action in ("left", "right")
                          else DEFAULT_GAIT_AMPLITUDE)
        scale = amplitude / base_amplitude
        period_ms = max(len(angles) * SERVO_STEP_MS,
                        int(nominal_period_ms * (DEFAULT_GAIT_SPEED / speed)))
        initial_deltas = angles[0]
        entry = self._targets(dict(zip(GAIT_JOINTS, initial_deltas)), scale,
                              -1 if swing_arms else None)
        targets = []
        ordered_deltas = angles[1:] + angles[:1]
        for index, deltas in enumerate(ordered_deltas):
            arm_phase = None
            if swing_arms:
                arm_phase = -1 if index < len(ordered_deltas) // 2 else 1
            targets.append(self._targets(dict(zip(GAIT_JOINTS, deltas)), scale, arm_phase))
        await self._play_sequence(_cycle_frames(targets, period_ms), int(repeat),
                                  (entry, OTTO_GAIT_ENTRY_MS, 0))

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

