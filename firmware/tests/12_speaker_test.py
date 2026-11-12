"""Play a raw 16 kHz mono PCM file already present on the device."""

from mtto_robot.audio import play_pcm

PCM_PATH = "/speaker_test.pcm"

try:
    play_pcm(PCM_PATH, volume=0.10)
    print("[SPEAKER] PASS", PCM_PATH)
except OSError as error:
    print("[SPEAKER] SKIP", error)
    raise

