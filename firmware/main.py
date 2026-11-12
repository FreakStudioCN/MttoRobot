"""MttoRobot safe device entry point.

The default entry point performs no actuator movement. Run the scripts in
firmware/tests individually during hardware verification, then place the
desired application startup logic here.
"""

import sys

if "/lib" not in sys.path:
    sys.path.append("/lib")

from mtto_robot import SERVO_MAP, VERSION

print("[MttoRobot] version", VERSION)
print("[MttoRobot] servo map", SERVO_MAP)
print("[MttoRobot] safe idle; run an individual test script")

