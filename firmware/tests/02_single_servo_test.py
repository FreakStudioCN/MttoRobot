"""Move one selected servo to a target and return it home."""

import asyncio
from mtto_robot import MttoRobot

SERVO = "left_arm"  # ID 1..6, canonical name, or left_leg/left_foot alias
TARGET_ANGLE = 90
SPEED = 0.6


async def main():
    robot = MttoRobot()
    try:
        joint = robot.servos.get(SERVO)
        print("[SINGLE]", joint.name, "GPIO", joint.pin, "target", TARGET_ANGLE)
        await robot.set_servo(SERVO, TARGET_ANGLE, SPEED)
        await asyncio.sleep_ms(1500)
        await robot.set_servo(SERVO, joint.home_angle, SPEED)
        print("[SINGLE] PASS")
    finally:
        robot.detach_all()


asyncio.run(main())

