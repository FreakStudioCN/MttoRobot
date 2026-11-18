"""Start Wi-Fi debugging when configured, otherwise leave the actuators idle."""

import sys

if "/lib" not in sys.path:
    sys.path.append("/lib")

from mtto_robot import SERVO_MAP, MttoRobot, VERSION


if __name__ == "__main__":
    import asyncio

    from mtto_robot.wifi_debug import load_settings, serve_wifi_debug

    print("[MttoRobot] version", VERSION)
    print("[MttoRobot] servo map", SERVO_MAP)
    settings = load_settings()
    if settings is None:
        print("[MttoRobot] safe idle; run an individual test script")
    else:
        robot = MttoRobot()
        try:
            asyncio.run(serve_wifi_debug(robot, settings))
        finally:
            robot.detach_all()
