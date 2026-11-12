"""One-cycle left turn test."""

import asyncio
from mtto_robot import MttoRobot


async def main():
    robot = MttoRobot()
    try:
        await robot.turn_left(speed=0.7, amplitude=1.0, repeat=1)
        print("[TURN LEFT] PASS")
    finally:
        robot.detach_all()


asyncio.run(main())

