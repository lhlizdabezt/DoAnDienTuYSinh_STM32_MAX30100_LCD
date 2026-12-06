"""Generate the editable wiring drawings included in the Windows release."""
import argparse
from html import escape
from pathlib import Path

INK = "#212139"
SECONDARY = "#475569"
EDGE = "#cbd5e1"
USB = "#1d4ed8"
SWD = "#6d28d9"
SDA = "#087044"
SCL = "#925300"
PWR = "#b42340"
GND = "#334155"
PINK = "#a42157"


class Diagram:
    def __init__(self, title, subtitle, number, height):
        self.height = height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="{height}" '
            f'viewBox="0 0 1440 {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(subtitle)}</desc>',
            '<g font-family="Segoe UI, Arial, sans-serif">',
        ]
        self.box(0, 0, 1440, height, "#f6f7fb", "none", 0)
        self.box(0, 0, 1440, 157, "#fce7f0", "none", 0)
        self.text(56, 36, "BIOHUB  /  BIOMEDICAL ELECTRONICS", 16, PINK, True)
        self.text(56, 90, title, 43, INK, True)
        self.text(57, 125, subtitle, 21, SECONDARY)
        self.line([(56, height - 69), (1384, height - 69)], EDGE, 1)
        self.text(56, height - 36, "Faculty of Electronics and Telecommunications / University of Science, VNUHCM", 16, SECONDARY)
        self.text(1384, height - 36, f"FIGURE {number:02}", 16, PINK, True, "end")

    def box(self, x, y, width, height, fill="white", stroke=EDGE, radius=16):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>')

    def text(self, x, y, value, size=21, color=INK, bold=False, anchor="start"):
        self.parts.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(value)}</text>'
        )

    def line(self, points, color, width=4, dotted=False):
        xy = " ".join(f"{x},{y}" for x, y in points)
        dash = ' stroke-dasharray="10 8"' if dotted else ""
        self.parts.append(
            f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linejoin="round" stroke-linecap="round"{dash}/>'
        )

    def dot(self, x, y, color):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="5.5" fill="{color}"/>')

    def card(self, x, y, w, h, title, *lines):
        self.box(x, y, w, h)
        self.text(x + 24, y + 36, title, 25, INK, True)
        for index, line in enumerate(lines):
            self.text(x + 24, y + 68 + 26 * index, line, 18, SECONDARY)

    def note(self, y, title, *lines):
        self.box(56, y, 1328, 64 + 28 * len(lines), "#fff7fb", "#f2c8da")
        self.text(80, y + 36, title, 21, PINK, True)
        for index, line in enumerate(lines):
            self.text(80, y + 66 + 28 * index, line, 18, INK)

    def save(self, directory, filename):
        (directory / filename).write_text("\n".join([*self.parts, "</g>", "</svg>"]) + "\n", encoding="utf-8")


def system(out):
    d = Diagram("System connections", "SWD programming, two micro-USB data cables, and a local dashboard", 1, 942)
    d.card(507, 190, 426, 111, "Windows PC", "BioHub bridges two USB streams and logs CSV")
    d.card(56, 399, 294, 126, "ST-LINK/V2", "USB from PC to programmer", "SWD to Blue Pill")
    d.card(400, 399, 350, 126, "STM32 Blue Pill", "On-board Micro-USB", "USB CDC / 115200 bit/s")
    d.card(970, 399, 414, 126, "ESP32-S / 38-pin board", "Micro-USB port on the ESP32", "USB-UART / 115200 bit/s")
    d.line([(539,301),(539,336),(206,336),(206,399)], SWD)
    d.line([(613,301),(613,399)], USB)
    d.line([(830,301),(830,336),(1164,336),(1164,399)], USB)
    d.line([(350,462),(400,462)], SWD)
    d.text(219, 326, "ST-LINK USB", 17, SWD, True)
    d.text(625, 382, "micro-USB", 17, USB, True)
    d.text(988, 325, "Direct Micro-USB", 17, USB, True)
    d.card(400, 568, 350, 106, "MAX30100 + LCD 1602", "I2C sensor and 4-bit parallel LCD")
    d.card(970, 568, 414, 106, "38P V2 base and sensors", "AHT20 and BH1750 share I2C")
    d.line([(575,525),(575,568)], SDA)
    d.line([(1172,525),(1172,568)], SDA)
    d.card(56, 568, 294, 106, "Web browser", "http://192.168.4.1/")
    d.line([(970,486),(853,486),(853,702),(203,702),(203,674)], PINK, 3, True)
    d.text(528, 726, "ESP32 Wi-Fi to phone or PC", 18, PINK, True, "middle")
    d.note(751, "USB connections", "The Blue Pill uses SWD and USB. Connect the ESP32 USB cable to the module on the 38P V2 base.")
    d.save(out, "01-system-connections.svg")


def pin_panel(d, x, y, w, title, left, right, connections):
    height = 80 + 40 * len(connections)
    d.box(x, y, w, height)
    d.text(x + 21, y + 34, title, 23, INK, True)
    d.text(x + 21, y + 62, left, 16, SECONDARY, True)
    d.text(x + w - 21, y + 62, right, 16, SECONDARY, True, "end")
    for index, (source, target, color) in enumerate(connections):
        row = y + 86 + index * 40
        a, b = x + w // 2 - 68, x + w // 2 + 68
        d.text(x + 21, row + 6, source, 18, INK, True)
        d.text(x + w - 21, row + 6, target, 18, INK, False, "end")
        d.line([(a,row),(b,row)], color, 3)
        d.dot(a, row, color)
        d.dot(b, row, color)


def stm(out):
    d = Diagram("STM32 / MAX30100, LCD, and SWD", "Match the board labels and connect all STM32-side grounds.", 2, 968)
    pin_panel(d, 56, 184, 578, "I2C1 bus / 0x57", "BLUE PILL", "MODULE MAX30100", [
        ("3V3", "VCC / VIN (1)", PWR), ("GND", "GND", GND),
        ("PB7 / SDA", "SDA", SDA), ("PB6 / SCL", "SCL", SCL)])
    pin_panel(d, 56, 432, 578, "SWD firmware programming", "BLUE PILL", "ST-LINK/V2", [
        ("PA13 / SWDIO", "SWDIO / TMS", SWD), ("PA14 / SWCLK", "SWCLK / TCK", SWD),
        ("GND", "GND", GND)])
    pin_panel(d, 660, 184, 724, "LCD1602 / 4-bit mode", "BLUE PILL / CIRCUIT", "LCD 1602", [
        ("GND", "1 / VSS", GND), ("5 V from Blue Pill USB", "2 / VDD", PWR),
        ("10 kohm potentiometer wiper", "3 / VO", SWD), ("PB12", "4 / RS", USB),
        ("GND", "5 / R/W", GND), ("PB14", "6 / E", USB),
        ("PB15", "11 / D4", USB), ("PA8", "12 / D5", USB),
        ("PA9", "13 / D6", USB), ("PA10", "14 / D7", USB),
        ("5 V through R if needed (2)", "15 / A / LED+", PWR), ("GND", "16 / K / LED-", GND)])
    d.text(77, 663, "Wire the potentiometer ends to 5 V and ground.", 18, INK)
    d.text(77, 691, "Leave LCD D0-D3 and MAX30100 INT disconnected.", 17, INK)
    d.text(77, 716, "Connect Blue Pill Micro-USB to the PC. Set BOOT0 = 0.", 17, INK)
    d.note(758, "Power and pin checks",
           "(1) Use a MAX30100 breakout rated for a 3.3 V supply. Verify module pinout and I2C pull-ups.",
           "(2) Check LCD backlight current and resistance. Keep programmer 3.3 V OUT disconnected when the Blue Pill uses USB power.")
    d.save(out, "02-stm32-max30100-lcd-swd.svg")


def esp(out):
    d = Diagram("ESP32 / AHT20 and BH1750", "Both sensors share the 3.3 V, 100 kHz I2C bus", 3, 1045)
    d.card(56, 181, 446, 135, "ESP32-S on a 38P V2 base", "ESP32 Micro-USB to PC", "Set the base voltage jumper to 3V3")
    d.card(982, 181, 402, 135, "AHT20 / address 0x38", "Temperature (deg C)", "Relative humidity (% RH)")
    d.card(982, 508, 402, 135, "BH1750 / address 0x23", "Illuminance (lx)", "Tie ADD / ADDR to GND")
    for index, (esp_pin, aht_pin, bh_pin, color) in enumerate([
        ("3V3 / V @ 3V3", "VDD / VCC / VIN", "VCC", PWR), ("GND / G", "GND", "GND", GND),
        ("GPIO21 / D21", "SDA", "SDA", SDA), ("GPIO22 / D22", "SCL", "SCL", SCL)
    ]):
        y = 356 + index * 39
        jump = 661 + 59 * index
        lower = 677 + index * 37
        d.text(78, y + 6, esp_pin, 20, INK, True)
        d.text(1002, y + 6, aht_pin, 20, INK)
        d.text(1002, lower + 6, bh_pin, 20, INK)
        d.line([(282,y),(974,y)], color)
        # Later branches start farther to the right. No other net junction is marked.
        d.line([(jump,y),(jump,lower),(974,lower)], color, 3)
        d.dot(282, y, color)
        d.dot(jump, y, color)
        d.dot(974, y, color)
        d.dot(974, lower, color)
    d.note(828, "Address pin and pull-ups",
           "Use a shared ground. The firmware accepts BH1750 address 0x5C with ADD pulled high.",
           "Pull SDA and SCL up to 3.3 V. Follow the breakout labels and remove any old sensor at the same address.")
    d.save(out, "03-esp32-aht20-bh1750.svg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for draw in (system, stm, esp):
        draw(args.output)
