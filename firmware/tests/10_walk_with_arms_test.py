"""Forward gait combined with alternating arm motion."""

import asyncio
from mtto_robot import MttoRobot


async def main():
    robot = MttoRobot()
    try:
        await robot.forward(
            speed=0.7,
            amplitude=1.5,
            repeat=2,
            swing_arms=True,
        )
        print("[WALK + ARMS] PASS")
    finally:
        robot.detach_all()


asyncio.run(main())

