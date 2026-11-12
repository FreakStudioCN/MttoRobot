"""Interactive and programmatic servo-center calibration for MttoRobot."""

from .config import CALIBRATION_FILE
from .servo import ServoController, save_offset_overrides


HELP = """Commands:
  list                    show servo IDs, names, GPIOs, and offsets
  select <id|name>        select one joint (no movement)
  center                  send raw electrical center; offset is unchanged
  logical                 preview logical 90 degrees with current offset
  +10 | -10 | +1 | -1    adjust offset and preview logical 90 degrees
  set <degrees>           set offset and preview logical 90 degrees
  home                    preview the selected joint's home angle
  show                    show selected joint and generated config row
  save                    persist all offsets to the calibration JSON file
  help                    show this command list
  quit                    detach all servos and exit
"""


class ServoCalibrator:
    def __init__(self, controller=None, calibration_path=CALIBRATION_FILE):
        self.calibration_path = calibration_path
        self.controller = controller or ServoController(
            calibration_path=calibration_path
        )
        self.selected = None

    def select(self, servo):
        if isinstance(servo, str) and servo.isdigit():
            servo = int(servo)
        self.selected = self.controller.get(servo)
        return self.selected

    def _joint(self):
        if self.selected is None:
            raise ValueError("select a joint first")
        return self.selected

    def electrical_center(self):
        joint = self._joint()
        joint._servo.write(joint.center)
        return joint.center

    def logical_center(self):
        joint = self._joint()
        joint.write(90)
        return joint.shaft_angle_for(90)

    def set_offset(self, offset):
        joint = self._joint()
        previous = joint.offset
        joint.offset = float(offset)
        try:
            shaft_angle = joint.shaft_angle_for(90)
            if not 0 <= shaft_angle <= 180:
                raise ValueError("offset maps logical center outside 0..180")
            joint.write(90)
            return joint.offset
        except Exception:
            joint.offset = previous
            raise

    def jog(self, degrees):
        joint = self._joint()
        return self.set_offset(joint.offset + float(degrees))

    def preview_home(self):
        joint = self._joint()
        joint.home()
        return joint.shaft_angle_for(joint.home_angle)

    def save(self):
        return save_offset_overrides(
            self.controller.offsets(), self.calibration_path
        )

    def profile(self, joint=None):
        joint = joint or self._joint()
        return (
            joint.servo_id,
            joint.name,
            joint.position,
            joint.pin,
            joint.center,
            joint.offset,
            joint.direction,
            joint.min_angle,
            joint.max_angle,
            joint.home_angle,
        )

    def profile_line(self, joint=None):
        return "    {!r},".format(self.profile(joint))

    def status(self, joint=None):
        joint = joint or self._joint()
        return {
            "id": joint.servo_id,
            "name": joint.name,
            "position": joint.position,
            "gpio": joint.pin,
            "center": joint.center,
            "offset": joint.offset,
            "direction": joint.direction,
            "home": joint.home_angle,
        }

    def print_list(self):
        print("ID | name | position | GPIO | offset | home")
        for joint in self.controller.joints:
            print(
                joint.servo_id,
                joint.name,
                joint.position,
                joint.pin,
                joint.offset,
                joint.home_angle,
            )

    def detach_all(self):
        self.controller.detach_all()


def run_calibration(calibration_path=CALIBRATION_FILE):
    """Run a serial-REPL command loop. No servo moves until a command requests it."""
    calibrator = ServoCalibrator(calibration_path=calibration_path)
    print("[CAL] MttoRobot servo calibration")
    print("[CAL] No movement occurs until center/logical/jog/home is entered.")
    print(HELP)
    calibrator.print_list()
    try:
        while True:
            command = input("cal> ").strip()
            if not command:
                continue
            parts = command.split()
            action = parts[0].lower()
            try:
                if action in ("quit", "exit", "q"):
                    break
                if action in ("help", "?"):
                    print(HELP)
                elif action == "list":
                    calibrator.print_list()
                elif action == "select" and len(parts) == 2:
                    joint = calibrator.select(parts[1])
                    print("[CAL] selected", calibrator.status(joint))
                elif action == "center":
                    print("[CAL] electrical center", calibrator.electrical_center())
                elif action == "logical":
                    print("[CAL] logical center shaft", calibrator.logical_center())
                elif action in ("+10", "-10", "+1", "-1"):
                    print("[CAL] offset", calibrator.jog(float(action)))
                elif action == "set" and len(parts) == 2:
                    print("[CAL] offset", calibrator.set_offset(float(parts[1])))
                elif action == "home":
                    print("[CAL] home shaft", calibrator.preview_home())
                elif action == "show":
                    print("[CAL]", calibrator.status())
                    print(calibrator.profile_line())
                elif action == "save":
                    path = calibrator.save()
                    print("[CAL] saved", path)
                    for joint in calibrator.controller.joints:
                        print(calibrator.profile_line(joint))
                else:
                    print("[CAL] unknown or incomplete command; enter help")
            except Exception as error:
                print("[CAL] error:", error)
    finally:
        calibrator.detach_all()
        print("[CAL] servos detached")
    return calibrator
