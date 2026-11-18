"""Show the robot face on the onboard LCD."""

from ._st7789 import ST7789, rgb565
from .config import LCD_BL, LCD_CS, LCD_DC, LCD_MISO, LCD_MOSI, LCD_ROTATION, LCD_SCLK, LCD_SPI_ID


def show_robot_face():
    """Draw the startup face and leave the panel on."""
    lcd = ST7789(
        LCD_SPI_ID, LCD_SCLK, LCD_MOSI, LCD_MISO,
        LCD_DC, LCD_CS, LCD_BL, LCD_ROTATION,
    )
    navy = rgb565(5, 12, 32)
    cyan = rgb565(40, 220, 235)
    white = rgb565(255, 255, 255)
    lcd.fill(navy)
    lcd.fill_rect(24, 20, lcd.width - 48, 3, cyan)
    lcd.fill_rect(24, lcd.height - 23, lcd.width - 48, 3, cyan)
    lcd.fill_rect(24, 20, 3, lcd.height - 40, cyan)
    lcd.fill_rect(lcd.width - 27, 20, 3, lcd.height - 40, cyan)

    for eye_x in (105, 215):
        lcd.fill_circle(eye_x, 92, 34, white)
        lcd.fill_circle(eye_x, 92, 14, cyan)
        lcd.fill_circle(eye_x + 5, 87, 5, white)

    lcd.fill_rect(128, 158, 64, 5, cyan)
    lcd.fill_rect(138, 163, 44, 5, cyan)
    lcd.fill_rect(150, 168, 20, 5, cyan)
    return lcd
