"""Token-protected HTTP motion control on the configured Wi-Fi network."""

import asyncio
import json

from .config import (
    DEFAULT_GAIT_AMPLITUDE, DEFAULT_GAIT_SPEED, DEFAULT_TURN_AMPLITUDE, MAX_GAIT_AMPLITUDE,
)
from .motion import GAIT_JOINTS


SETTINGS_PATH = "/wifi_debug.json"
_GAITS = {
    "forward": DEFAULT_GAIT_AMPLITUDE,
    "backward": DEFAULT_GAIT_AMPLITUDE,
    "turn_left": DEFAULT_TURN_AMPLITUDE,
    "turn_right": DEFAULT_TURN_AMPLITUDE,
}
_PROFILE_NAMES = {
    "forward": "forward", "backward": "backward",
    "turn_left": "left", "turn_right": "right",
}
_ARMS = (
    "left_arm_up", "left_arm_down", "right_arm_up", "right_arm_down",
    "arms_up", "arms_down", "swing_arms",
)
_REASONS = {
    200: "OK", 202: "Accepted", 400: "Bad Request", 401: "Unauthorized",
    404: "Not Found", 409: "Conflict", 413: "Payload Too Large",
}


def load_settings(path=SETTINGS_PATH):
    try:
        with open(path) as source:
            settings = json.load(source)
    except OSError as error:
        if error.args[0] == 2:  # ENOENT: use the ordinary startup path.
            return None
        raise

    if not isinstance(settings, dict):
        raise ValueError("Wi-Fi debug settings must be a JSON object")
    ssid = settings.get("ssid")
    password = settings.get("password")
    token = settings.get("token")
    port = settings.get("port", 8080)
    if not isinstance(ssid, str) or not ssid or not isinstance(password, str):
        raise ValueError("Set the hotspot SSID and password")
    if (not isinstance(token, str) or not 24 <= len(token) <= 128
            or any(not 33 <= ord(ch) <= 126 for ch in token)):
        raise ValueError("Set a random token of 24 to 128 printable ASCII characters")
    if token == "replace-with-a-random-token":
        raise ValueError("Replace the example debug token")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Invalid debug port")
    return {"ssid": ssid, "password": password, "token": token, "port": port}


def _options(action, data):
    if action == "home":
        allowed = ()
    elif action in _GAITS:
        allowed = ("speed", "amplitude", "repeat", "swing_arms")
    elif action in _ARMS:
        allowed = ("speed", "repeat") if action == "swing_arms" else ("speed",)
    else:
        raise ValueError("Unknown action")
    if any(key != "action" and key not in allowed for key in data):
        raise ValueError("Unexpected option for this action")
    if action == "home":
        return {}
    speed = data.get("speed", DEFAULT_GAIT_SPEED)
    if type(speed) not in (int, float) or not 0.4 <= speed <= 1.0:
        raise ValueError("speed must be 0.4 to 1.0")
    options = {"speed": speed}
    if "repeat" in allowed:
        repeat = data.get("repeat", 1)
        if type(repeat) is not int or not 1 <= repeat <= 3:
            raise ValueError("repeat must be 1 to 3")
        options["repeat"] = repeat
    if action in _GAITS:
        base = _GAITS[action]
        amplitude = data.get("amplitude", base)
        limit = 1.2 if action in ("turn_left", "turn_right") else MAX_GAIT_AMPLITUDE
        if type(amplitude) not in (int, float) or not 0 < amplitude <= limit:
            raise ValueError("amplitude exceeds the Wi-Fi demo range")
        swing_arms = data.get("swing_arms", False)
        if type(swing_arms) is not bool:
            raise ValueError("swing_arms must be a boolean")
        options.update(amplitude=amplitude, swing_arms=swing_arms)
    return options


class DebugServer:
    def __init__(self, robot, token):
        self.robot = robot
        self.authorization = b"Bearer " + token.encode()
        self.task = None
        self.state = "idle"
        self.action = None
        self.error = None
        self.clients = 0

    def status(self):
        return {
            "state": self.state,
            "action": self.action,
            "error": self.error,
            "initialized": self.robot.initialized,
            "commanded_angles": self.robot.servos.angles(),
        }

    def _tuning(self):
        profiles = {}
        for action, gait in _PROFILE_NAMES.items():
            frames, period_ms = self.robot.gait_profile(gait)
            profiles[action] = {"period_ms": period_ms, "frames": frames}
        return {"joint_order": GAIT_JOINTS, "profiles": profiles}

    def _update_tuning(self, body):
        if self.task is not None or self.robot.moving:
            return 409, {"error": "Robot is busy"}
        if self.state != "idle":
            return 409, {"error": "Return home before tuning"}
        try:
            data = json.loads(body.decode("utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("action"), str):
                raise ValueError("Provide an action name")
            if any(key not in ("action", "period_ms", "frame", "frames", "reset") for key in data):
                raise ValueError("Unexpected tuning option")
            action = data["action"]
            gait = _PROFILE_NAMES.get(action)
            if gait is None:
                raise ValueError("Only the four fixed gaits can be tuned")
            if "reset" in data:
                if data["reset"] is not True or len(data) != 2:
                    raise ValueError("Use reset=true without other tuning options")
                self.robot.reset_gait_profile(gait)
            else:
                if len(data) == 1 or ("frame" in data and "frames" in data):
                    raise ValueError("Provide period_ms, frame or frames; choose one frame format")
                frames, period_ms = self.robot.gait_profile(gait)
                if "frame" in data:
                    patch = data["frame"]
                    if not isinstance(patch, dict) or len(patch) < 2:
                        raise ValueError("A frame patch needs an index and at least one joint")
                    index = patch.get("index")
                    if type(index) is not int or not 0 <= index < len(frames):
                        raise ValueError("frame.index must be 0 to 7")
                    if any(key != "index" and key not in GAIT_JOINTS for key in patch):
                        raise ValueError("Unknown joint in frame patch")
                    updated = list(frames)
                    updated[index] = tuple(patch.get(name, value)
                                           for name, value in zip(GAIT_JOINTS, frames[index]))
                    frames = updated
                elif "frames" in data:
                    frames = data["frames"]
                self.robot.set_gait_profile(gait, frames, data.get("period_ms", period_ms))
        except ValueError as error:
            return 400, {"error": str(error)}
        frames, period_ms = self.robot.gait_profile(gait)
        return 200, {"action": action, "joint_order": GAIT_JOINTS,
                     "period_ms": period_ms, "frames": frames}

    async def _run(self, move, options, previous=None):
        try:
            if previous is not None:
                try:
                    await previous
                except asyncio.CancelledError:
                    pass
            await move(**options)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            self.error = str(error)
            self.state = "error"
        else:
            self.state = "idle"
        self.task = None

    def _dispatch(self, method, path, body):
        if method == b"GET" and path == b"/status":
            return 200, self.status()
        if path == b"/tuning":
            if method == b"GET":
                return 200, self._tuning()
            if method == b"POST":
                return self._update_tuning(body)
        if method == b"POST" and path == b"/stop":
            if body:
                return 400, {"error": "Stop expects an empty body"}
            if self.state != "stopping":
                previous = self.task
                if previous is not None:
                    previous.cancel()
                self.state, self.action, self.error = "stopping", "stop", None
                self.task = asyncio.create_task(self._run(self.robot.home, {}, previous))
            return 202, self.status()
        if method != b"POST" or path != b"/action":
            return 404, {"error": "Unknown endpoint"}
        if self.task is not None:
            return 409, {"error": "Robot is busy"}
        try:
            data = json.loads(body.decode("utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("action"), str):
                raise ValueError("Provide an action name")
            action = data["action"]
            options = _options(action, data)
        except ValueError as error:
            return 400, {"error": str(error)}
        if self.state == "error" and action != "home":
            return 409, {"error": "Return home before starting another action"}

        self.state, self.action, self.error = "moving", action, None
        self.task = asyncio.create_task(self._run(getattr(self.robot, action), options))
        return 202, self.status()

    async def _request(self, reader):
        received = b""
        while b"\r\n\r\n" not in received:
            chunk = await reader.read(128)
            if not chunk:
                return 400, {"error": "Incomplete HTTP request"}
            received += chunk
            if len(received) > 2048:
                return 413, {"error": "Headers too large"}
        raw_headers, body = received.split(b"\r\n\r\n", 1)
        lines = raw_headers.split(b"\r\n")
        request = lines[0].split()
        if len(request) != 3 or request[2] not in (b"HTTP/1.0", b"HTTP/1.1"):
            return 400, {"error": "Invalid HTTP request"}
        headers = {}
        for line in lines[1:]:
            fields = line.split(b":", 1)
            if len(fields) != 2 or fields[0].lower() in headers:
                return 400, {"error": "Invalid or duplicate header"}
            headers[fields[0].lower()] = fields[1].strip()
        if headers.get(b"authorization") != self.authorization:
            return 401, {"error": "Bearer token required"}
        size = headers.get(b"content-length", b"0")
        if b"transfer-encoding" in headers or not size or any(not 48 <= ch <= 57 for ch in size):
            return 400, {"error": "Use Content-Length"}
        size = size.lstrip(b"0") or b"0"
        if len(size) > 3:
            return 413, {"error": "Body too large"}
        size = int(size)
        if size > 512:
            return 413, {"error": "Body too large"}
        if len(body) > size:
            return 400, {"error": "Unexpected request data"}
        while len(body) < size:
            chunk = await reader.read(size - len(body))
            if not chunk:
                return 400, {"error": "Incomplete request body"}
            body += chunk
        return self._dispatch(request[0], request[1], body)

    async def handle(self, reader, writer):
        if self.clients >= 4:
            writer.close()
            await writer.wait_closed()
            return
        self.clients += 1
        try:
            try:
                status, result = await asyncio.wait_for(self._request(reader), 3)
            except asyncio.TimeoutError:
                status, result = 400, {"error": "Request timed out"}
            body = json.dumps(result).encode()
            header = ("HTTP/1.1 {} {}\r\nContent-Type: application/json\r\n"
                      "Content-Length: {}\r\nConnection: close\r\n\r\n").format(
                          status, _REASONS[status], len(body))
            writer.write(header.encode() + body)
            await asyncio.wait_for(writer.drain(), 2)
        except (OSError, asyncio.TimeoutError):
            pass
        finally:
            self.clients -= 1
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass


async def serve_wifi_debug(robot, settings):
    import network

    interface = getattr(network.WLAN, "IF_STA", None)
    if interface is None:
        interface = network.STA_IF
    wlan = network.WLAN(interface)
    wlan.active(True)
    server = None
    try:
        wlan.connect(settings["ssid"], settings["password"])
        for _ in range(60):
            if wlan.isconnected():
                break
            await asyncio.sleep_ms(500)
        if not wlan.isconnected():
            raise OSError("Could not connect to the debug hotspot")
        ip = wlan.ifconfig()[0]
        debug = DebugServer(robot, settings["token"])
        server = await asyncio.start_server(debug.handle, ip, settings["port"])
        print("[WIFI] Debug ready at http://{}:{}".format(ip, settings["port"]))
        await asyncio.Event().wait()
    finally:
        if server is not None:
            server.close()
            await server.wait_closed()
        wlan.active(False)
