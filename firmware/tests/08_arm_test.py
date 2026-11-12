"""Independent and paired arm movement test."""

import asyncio
from mtto_robot import MttoRobot


async def main():
    robot = MttoRobot()
    try:
        await robot.left_arm_up(speed=0.7)
        await robot.left_arm_down(speed=0.7)
        await robot.right_arm_up(speed=0.7)
        await robot.right_arm_down(speed=0.7)
        await robot.arms_up(speed=0.7)
        await robot.arms_down(speed=0.7)
        print("[ARMS] PASS")
    finally:
        robot.detach_all()


asyncio.run(main())

