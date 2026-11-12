"""Record three seconds and immediately play the captured PCM."""

from mtto_robot.audio import record_and_play

try:
    path = record_and_play("/loopback_test.pcm", seconds=3, volume=0.15)
    print("[AUDIO LOOPBACK] PASS", path)
except OSError as error:
    print("[AUDIO LOOPBACK] SKIP", error)
    raise

