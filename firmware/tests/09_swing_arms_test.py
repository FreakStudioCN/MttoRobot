"""Alternating arm swing test."""

import asyncio
from mtto_robot import MttoRobot


async def main():
    robot = MttoRobot()
    try:
        await robot.swing_arms(up_angle=72, speed=0.8, repeat=3)
        print("[SWING ARMS] PASS")
    finally:
        robot.detach_all()


asyncio.run(main())

