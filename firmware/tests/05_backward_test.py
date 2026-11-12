"""One-cycle backward gait test."""

import asyncio
from mtto_robot import MttoRobot


async def main():
    robot = MttoRobot()
    try:
        await robot.backward(speed=0.7, amplitude=1.5, repeat=1)
        print("[BACKWARD] PASS")
    finally:
        robot.detach_all()


asyncio.run(main())

