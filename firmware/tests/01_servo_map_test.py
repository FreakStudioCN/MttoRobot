"""Print the complete servo map without creating PWM channels."""

from mtto_robot import SERVO_MAP
from mtto_robot.config import SERVO_PROFILES

print("ID | name | position | GPIO | center | offset | direction | safe | home")
for profile in SERVO_PROFILES:
    servo_id, name, position, pin, center, offset, direction, low, high, home = profile
    print(
        servo_id, name, position, pin, center, offset, direction,
        "{}..{}".format(low, high), home,
    )
print("[SERVO MAP] PASS", SERVO_MAP)

