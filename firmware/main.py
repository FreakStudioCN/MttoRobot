"""Run the MttoRobot gait and arm demonstration once per normal boot."""

import asyncio
import sys

if "/lib" not in sys.path:
    sys.path.append("/lib")

from mtto_robot import MttoRobot, VERSION


async def run_demo(robot):
    await robot.initialize()
    await asyncio.sleep_ms(1000)
    actions = (
        ("forward_with_arms", robot.forward, 1.8, True),
        ("backward", robot.backward, 1.8, False),
        ("left", robot.turn_left, 1.2, False),
        ("right", robot.turn_right, 1.2, False),
    )
    for name, move, amplitude, swing_arms in actions:
        print("[DEMO] START", name)
        await move(speed=0.7, amplitude=amplitude, repeat=1, swing_arms=swing_arms)
        print("[DEMO] DONE", name)
        await asyncio.sleep_ms(2000)

    arm_actions = (
        ("left_arm", robot.left_arm_up, robot.left_arm_down),
        ("right_arm", robot.right_arm_up, robot.right_arm_down),
        ("both_arms", robot.arms_up, robot.arms_down),
    )
    for name, raise_arm, lower_arm in arm_actions:
        print("[DEMO] START", name)
        await raise_arm(speed=0.7)
        await asyncio.sleep_ms(700)
        await lower_arm(speed=0.7)
        print("[DEMO] DONE", name)
        await asyncio.sleep_ms(1000)

    print("[DEMO] START", "swing_arms")
    await robot.swing_arms(speed=0.8, repeat=2)
    print("[DEMO] DONE", "swing_arms")


if __name__ == "__main__":
    import time

    from mtto_robot.wifi_debug import load_settings, serve_wifi_debug

    print("[MttoRobot] version", VERSION)
    try:
        from mtto_robot.display import show_robot_face

        demo_lcd = show_robot_face()
        print("[DISPLAY] FACE READY", demo_lcd.width, demo_lcd.height)
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        print("[DISPLAY] unavailable:", error)
    settings = load_settings()
    if settings is None:
        print("[DEMO] Starting in 3 seconds")
        time.sleep_ms(3000)
        demo_robot = MttoRobot()
        try:
            asyncio.run(run_demo(demo_robot))
        except BaseException:
            demo_robot.detach_all()
            raise
        print("[DEMO] COMPLETE; holding home with PWM")
    else:
        debug_robot = MttoRobot()
        try:
            asyncio.run(serve_wifi_debug(debug_robot, settings))
        finally:
            debug_robot.detach_all()
