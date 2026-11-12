"""Configurable I2S microphone, speaker, and PCM loopback helpers."""

from machine import I2S, Pin

from .config import (
    AUDIO_BITS,
    AUDIO_BUFFER_BYTES,
    AUDIO_ENABLED,
    AUDIO_RATE,
    MIC_I2S_ID,
    MIC_SCK,
    MIC_SD,
    MIC_WS,
    SPK_BCLK,
    SPK_DIN,
    SPK_ENABLE,
    SPK_ENABLE_LEVEL,
    SPK_I2S_ID,
    SPK_WS,
)


def _require_audio():
    pins = (MIC_SCK, MIC_WS, MIC_SD, SPK_BCLK, SPK_WS, SPK_DIN)
    if not AUDIO_ENABLED or any(pin is None for pin in pins):
        raise OSError(
            "audio is not configured; set verified I2S pins in mtto_robot/config.py"
        )


def _enable_speaker():
    if SPK_ENABLE is not None:
        Pin(SPK_ENABLE, Pin.OUT, value=SPK_ENABLE_LEVEL)


def _scale_pcm16(data, volume):
    """Return little-endian signed 16-bit PCM scaled to 0.0..1.0."""
    volume = max(0.0, min(1.0, float(volume)))
    if volume >= 1.0:
        return data

    scaled = bytearray(data)
    for index in range(0, len(scaled) - 1, 2):
        sample = scaled[index] | (scaled[index + 1] << 8)
        if sample & 0x8000:
            sample -= 0x10000
        sample = int(sample * volume)
        if sample < 0:
            sample += 0x10000
        scaled[index] = sample & 0xFF
        scaled[index + 1] = (sample >> 8) & 0xFF
    return scaled


def record_pcm(path="/recording.pcm", seconds=3):
    _require_audio()
    seconds = max(1, int(seconds))
    target_bytes = seconds * AUDIO_RATE * (AUDIO_BITS // 8)
    mic = I2S(
        MIC_I2S_ID,
        sck=Pin(MIC_SCK),
        ws=Pin(MIC_WS),
        sd=Pin(MIC_SD),
        mode=I2S.RX,
        bits=AUDIO_BITS,
        format=I2S.MONO,
        rate=AUDIO_RATE,
        ibuf=AUDIO_BUFFER_BYTES,
    )
    buffer = bytearray(2048)
    view = memoryview(buffer)
    recorded = 0
    try:
        with open(path, "wb") as output:
            while recorded < target_bytes:
                remaining = target_bytes - recorded
                count = mic.readinto(view[: min(len(buffer), remaining)])
                if count:
                    output.write(view[:count])
                    recorded += count
    finally:
        mic.deinit()
    return path


def play_pcm(path="/recording.pcm", volume=1.0):
    _require_audio()
    _enable_speaker()
    speaker = I2S(
        SPK_I2S_ID,
        sck=Pin(SPK_BCLK),
        ws=Pin(SPK_WS),
        sd=Pin(SPK_DIN),
        mode=I2S.TX,
        bits=AUDIO_BITS,
        format=I2S.MONO,
        rate=AUDIO_RATE,
        ibuf=AUDIO_BUFFER_BYTES,
    )
    try:
        with open(path, "rb") as source:
            while True:
                data = source.read(2048)
                if not data:
                    break
                speaker.write(_scale_pcm16(data, volume))
    finally:
        speaker.deinit()


def record_and_play(path="/loopback.pcm", seconds=3, volume=0.15):
    record_pcm(path, seconds)
    play_pcm(path, volume=volume)
    return path

