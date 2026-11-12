"""Forward gait combined with alternating arm motion."""

import asyncio
from mtto_robot import MttoRobot


async def main(robot):
    try:
        await robot.forward(
            speed=0.7,
            amplitude=1.4,
            repeat=1,
            swing_arms=True,
        )
    except BaseException:
        robot.detach_all()
        raise
    print("[WALK + ARMS] PASS; holding home with PWM")


# Keep the controller alive after the test; release explicitly with
# walk_test_robot.detach_all() from the REPL when done.
walk_test_robot = MttoRobot()
asyncio.run(main(walk_test_robot))

