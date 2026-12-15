"""Calibrated six-servo driver for MttoRobot."""

import json
import os

from machine import Pin, PWM

from .config import (
    CALIBRATION_FILE,
    SERVO_ALIASES,
    SERVO_FREQUENCY_HZ,
    SERVO_MAX_US,
    SERVO_MIN_US,
    SERVO_PROFILES,
)


def load_offset_overrides(path=CALIBRATION_FILE):
    """Load persisted ``{joint_name: offset}`` values; missing file is valid."""
    if not path:
        return {}
    try:
        try:
            source = open(path, "r")
        except OSError as exc:
            if exc.args[0] != 2:
                raise
            source = open(path + ".bak", "r")
        with source:
            payload = json.load(source)
        offsets = payload.get("offsets", payload)
        if not isinstance(offsets, dict):
            raise ValueError("calibration offsets must be a mapping")
        return {str(name): float(value) for name, value in offsets.items()}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def save_offset_overrides(offsets, path=CALIBRATION_FILE):
    """Keep the previous offsets available until the new file is in place."""
    if not path:
        raise ValueError("calibration path is required")
    temporary = path + ".tmp"
    payload = {
        "version": 1,
        "offsets": {str(name): float(value) for name, value in offsets.items()},
    }
    try:
        os.remove(temporary)
    except OSError:
        pass
    with open(temporary, "w") as output:
        json.dump(payload, output)
    backup = path + ".bak"
    try:
        os.rename(path, backup)
    except OSError as exc:
        if exc.args[0] != 2:
            raise
    os.rename(temporary, path)
    try:
        os.remove(backup)
    except OSError:
        pass
    return path


class RawServo:
    def __init__(self, pin):
        self.pin = int(pin)
        self._angle = None
        self._pwm = PWM(Pin(self.pin, Pin.OUT), freq=SERVO_FREQUENCY_HZ, duty_u16=0)

    @staticmethod
    def angle_to_us(angle):
        angle = float(angle)
        if not 0 <= angle <= 180:
            raise ValueError("shaft angle must be between 0 and 180")
        return round(SERVO_MIN_US + (SERVO_MAX_US - SERVO_MIN_US) * angle / 180)

    def write(self, angle):
        angle = float(angle)
        self._pwm.duty_ns(self.angle_to_us(angle) * 1000)
        self._angle = angle

    def commanded_angle(self):
        return self._angle

    def detach(self):
        self._pwm.deinit()
        Pin(self.pin, Pin.IN)


class Joint:
    def __init__(self, profile):
        (
            self.servo_id,
            self.name,
            self.position,
            self.pin,
            self.center,
            self.offset,
            self.direction,
            self.min_angle,
            self.max_angle,
            self.home_angle,
        ) = profile
        self._logical_angle = None
        self._servo = RawServo(self.pin)

    def shaft_angle_for(self, logical_angle):
        return self.center + self.offset + self.direction * (logical_angle - 90)

    def write(self, logical_angle):
        logical_angle = float(logical_angle)
        if not self.min_angle <= logical_angle <= self.max_angle:
            raise ValueError(
                "{} angle {} outside configured range {}..{}".format(
                    self.name, logical_angle, self.min_angle, self.max_angle
                )
            )
        shaft_angle = self.shaft_angle_for(logical_angle)
        if not 0 <= shaft_angle <= 180:
            raise ValueError("{} mapped shaft angle is invalid".format(self.name))
        self._servo.write(shaft_angle)
        self._logical_angle = logical_angle

    def commanded_angle(self):
        return self._logical_angle

    def home(self):
        self.write(self.home_angle)

    def detach(self):
        self._servo.detach()


class ServoController:
    def __init__(self, profiles=SERVO_PROFILES, calibration_path=CALIBRATION_FILE):
        self.joints = []
        self._by_id = {}
        self._by_name = {}
        offsets = load_offset_overrides(calibration_path)
        try:
            for profile in profiles:
                if profile[1] in offsets:
                    values = list(profile)
                    values[5] = offsets[profile[1]]
                    profile = tuple(values)
                joint = Joint(profile)
                self.joints.append(joint)
                self._by_id[joint.servo_id] = joint
                self._by_name[joint.name] = joint
        except BaseException:
            self.detach_all()
            raise

    def get(self, servo):
        if isinstance(servo, int):
            joint = self._by_id.get(servo)
        else:
            name = SERVO_ALIASES.get(servo, servo)
            joint = self._by_name.get(name)
        if joint is None:
            raise ValueError("unknown servo: {}".format(servo))
        return joint

    def write(self, servo, angle):
        self.get(servo).write(angle)

    def angles(self):
        return {joint.name: joint.commanded_angle() for joint in self.joints}

    def offsets(self):
        return {joint.name: joint.offset for joint in self.joints}

    def detach_all(self):
        for joint in self.joints:
            joint.detach()

