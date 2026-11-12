"""Two-step forward gait test."""

import asyncio
from mtto_robot import MttoRobot


async def main():
    robot = MttoRobot()
    try:
        await robot.forward(speed=0.7, amplitude=1.5, repeat=2)
        print("[FORWARD] PASS")
    finally:
        robot.detach_all()


asyncio.run(main())

