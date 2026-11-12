"""Staggered initialization and smooth standing-pose home test."""

import asyncio
from mtto_robot import MttoRobot


async def main():
    robot = MttoRobot()
    try:
        await robot.home(1200)
        print("[HOME] angles", robot.servos.angles())
        print("[HOME] PASS - confirm standing pose visually")
        await asyncio.sleep_ms(3000)
    finally:
        robot.detach_all()


asyncio.run(main())

