"""Record three seconds of raw 16 kHz mono PCM."""

from mtto_robot.audio import record_pcm

try:
    path = record_pcm("/microphone_test.pcm", seconds=3)
    print("[MIC] PASS", path)
except OSError as error:
    print("[MIC] SKIP", error)
    raise

