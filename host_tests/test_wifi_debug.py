"""Exercise the debug HTTP server with the host PWM stubs."""

import asyncio
import json

from test_mtto_robot import MttoRobot
from mtto_robot.wifi_debug import DebugServer


TOKEN = "test-only-local-token-with-enough-length"


class PausedRobot(MttoRobot):
    async def forward(self, **options):
        # Pause after the first change in posture so a client can stop it.
        await self.pose({"left_ankle": 75}, 60)
        await asyncio.Event().wait()


    async def _move(self, targets, duration_ms=400):
        self.issued_frames.append((dict(targets), duration_ms))
        await super()._move(targets, duration_ms)


async def request(port, method, path, data=None, token=TOKEN):
    body = b"" if data is None else json.dumps(data).encode()
    auth = "" if token is None else "Authorization: Bearer {}\r\n".format(token)
    header = "{} {} HTTP/1.1\r\nHost: localhost\r\n{}Content-Length: {}\r\n\r\n"
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    try:
        writer.write(header.format(method, path, auth, len(body)).encode() + body)
        await writer.drain()
        response = await asyncio.wait_for(reader.read(), 5)
    finally:
        writer.close()
        await writer.wait_closed()
    head, payload = response.split(b"\r\n\r\n", 1)
    return int(head.split()[1]), json.loads(payload)


async def test_http():
    robot = PausedRobot()
    robot.issued_frames = []
    debug = DebugServer(robot, TOKEN)
    server = await asyncio.start_server(debug.handle, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    async with server:
        assert (await request(port, "GET", "/status", token=None))[0] == 401
        assert (await request(port, "POST", "/action", {"action": "forward"}, "wrong"))[0] == 401
        assert (await request(port, "POST", "/action", {"action": "detach_all"}))[0] == 400
        assert (await request(port, "POST", "/action", {"action": "forward", "repeat": 4}))[0] == 400
        assert (await request(port, "GET", "/tuning", token=None))[0] == 401
        code, tuning = await request(port, "GET", "/tuning")
        assert code == 200 and tuning["joint_order"][1] == "right_hip"
        original = tuning["profiles"]["turn_right"]
        update = {"action": "turn_right", "period_ms": 1760,
                  "frame": {"index": 1, "right_hip": 22}}
        code, profile = await request(port, "POST", "/tuning", update)
        assert code == 200 and profile["frames"][1][1] == 22 and profile["period_ms"] == 1760
        assert (await request(port, "POST", "/tuning", {
            "action": "turn_right", "frame": {"index": 1, "right_hip": 80},
        }))[0] == 400
        assert robot.gait_profile("right")[0][1][1] == 22
        assert not robot.initialized
        code, status = await request(port, "POST", "/action", {"action": "forward", "amplitude": 1.8})
        assert code == 202 and status["state"] == "moving"
        assert (await request(port, "POST", "/action", {"action": "turn_right"}))[0] == 409
        assert (await request(port, "POST", "/tuning", update))[0] == 409
        code, status = await request(port, "GET", "/status")
        assert code == 200 and status["commanded_angles"]["left_ankle"] == 75
        code, status = await request(port, "POST", "/stop")
        assert code == 202 and status["state"] == "stopping"
        code, status = await request(port, "GET", "/status")
        assert code == 200 and status["state"] == "idle"
        assert all(status["commanded_angles"][joint.name] == joint.home_angle
                   for joint in robot.servos.joints)
        assert all(not joint._servo._pwm.detached for joint in robot.servos.joints)
        robot.issued_frames.clear()
        code, _ = await request(port, "POST", "/action", {"action": "turn_right", "amplitude": 1.2})
        assert code == 202
        _, status = await request(port, "GET", "/status")
        assert status["state"] == "idle" and status["action"] == "turn_right"
        assert robot.issued_frames[1][1] == 220
        assert abs(robot.issued_frames[1][0]["right_hip"] - 116.4) < 0.001
        code, profile = await request(port, "POST", "/tuning", {
            "action": "turn_right", "reset": True,
        })
        assert code == 200
        assert profile["frames"] == original["frames"] and profile["period_ms"] == original["period_ms"]


if __name__ == "__main__":
    asyncio.run(test_http())
    print("test_wifi_debug: PASS")
