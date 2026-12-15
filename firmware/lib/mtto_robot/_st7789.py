"""Minimal write-only ST7789 driver for the onboard 240x320 LCD."""

import math
import time
from machine import Pin, SPI


def rgb565(red, green, blue):
    return ((red & 0xF8) << 8) | ((green & 0xFC) << 3) | (blue >> 3)


class ST7789:
    def __init__(self, spi_id, sclk, mosi, miso, dc, cs, backlight, rotation=0):
        if rotation not in (0, 90, 180, 270):
            raise ValueError("rotation must be 0, 90, 180, or 270")
        self.rotation = rotation
        self.width = 320 if rotation in (90, 270) else 240
        self.height = 240 if rotation in (90, 270) else 320
        self.spi = SPI(
            spi_id,
            baudrate=40_000_000,
            polarity=0,
            phase=0,
            sck=Pin(sclk),
            mosi=Pin(mosi),
            miso=Pin(miso),
        )
        self.dc = Pin(dc, Pin.OUT, value=1)
        self.cs = Pin(cs, Pin.OUT, value=1)
        self.backlight = Pin(backlight, Pin.OUT, value=0)
        self._init_panel()

    def _write(self, command, data=None):
        self.cs.value(0)
        try:
            self.dc.value(0)
            self.spi.write(bytes((command,)))
            if data is not None:
                self.dc.value(1)
                self.spi.write(data)
        finally:
            self.cs.value(1)

    def _init_panel(self):
        self._write(0x01)  # software reset
        time.sleep_ms(150)
        self._write(0x11)  # sleep out
        time.sleep_ms(120)
        self._write(0x3A, b"\x55")  # RGB565
        madctl = {0: 0x00, 90: 0x60, 180: 0xC0, 270: 0xA0}[self.rotation]
        self._write(0x36, bytes((madctl,)))
        self._write(0x21)  # display inversion on
        self._write(0x13)  # normal mode
        self._write(0x29)  # display on
        time.sleep_ms(20)
        self.backlight.value(1)

    def _window(self, x0, y0, x1, y1):
        self._write(0x2A, bytes((x0 >> 8, x0 & 255, x1 >> 8, x1 & 255)))
        self._write(0x2B, bytes((y0 >> 8, y0 & 255, y1 >> 8, y1 & 255)))
        self._write(0x2C)

    def fill_rect(self, x, y, width, height, color):
        x = max(0, x)
        y = max(0, y)
        width = min(width, self.width - x)
        height = min(height, self.height - y)
        if width <= 0 or height <= 0:
            return
        self._window(x, y, x + width - 1, y + height - 1)
        pixel = bytes((color >> 8, color & 255))
        row = pixel * width
        self.cs.value(0)
        try:
            self.dc.value(1)
            for _ in range(height):
                self.spi.write(row)
        finally:
            self.cs.value(1)

    def fill(self, color):
        self.fill_rect(0, 0, self.width, self.height, color)

    def blit_rgb565(self, data, x=0, y=0, width=None, height=None):
        """Draw big-endian RGB565 pixels directly to a rectangular window."""
        width = self.width if width is None else width
        height = self.height if height is None else height
        if len(data) != width * height * 2:
            raise ValueError("RGB565 data length does not match dimensions")
        self._window(x, y, x + width - 1, y + height - 1)
        self.cs.value(0)
        try:
            self.dc.value(1)
            self.spi.write(data)
        finally:
            self.cs.value(1)

    def fill_circle(self, center_x, center_y, radius, color):
        radius2 = radius * radius
        for dy in range(-radius, radius + 1):
            half = int(math.sqrt(radius2 - dy * dy))
            self.fill_rect(center_x - half, center_y + dy, half * 2 + 1, 1, color)
