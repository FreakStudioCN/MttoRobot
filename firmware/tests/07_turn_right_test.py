"""One-cycle right turn test."""

import asyncio
from mtto_robot import MttoRobot


async def main():
    robot = MttoRobot()
    try:
        await robot.turn_right(speed=0.7, amplitude=1.0, repeat=1)
        print("[TURN RIGHT] PASS")
    finally:
        robot.detach_all()


asyncio.run(main())

