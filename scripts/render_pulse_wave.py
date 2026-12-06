"""Render the illustrated LCD update sequence for the repository README."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ASSETS = Path(__file__).resolve().parents[1] / "assets"
SIZE = (960, 320)


def font(size: int, bold: bool = False):
    windows_name = "arialbd.ttf" if bold else "arial.ttf"
    linux_name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for name in [str(Path("C:/Windows/Fonts") / windows_name), linux_name]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def frame(stage: int) -> Image.Image:
    image = Image.new("RGB", SIZE, "#0d192a")
    draw = ImageDraw.Draw(image)
    title = font(34, True)
    label = font(22, True)
    description = font(19)
    detail = font(17)

    draw.text((40, 30), "STM32 MAX30100 monitor", font=title, fill="#f7fafc")
    draw.text((40, 78), "Illustrated startup and reporting sequence", font=description, fill="#bbd0e4")

    draw.rounded_rectangle((40, 130, 385, 270), radius=16, fill="#dcefd9")
    draw.text((64, 150), "Example LCD output", font=detail, fill="#31493c")
    rows = [("Heart and SpO2", "Starting..."), ("Ready", ""), ("BPM : 76", "SpO2: 98%")]
    for i, value in enumerate(rows[stage]):
        draw.text((64, 188 + 34 * i), value, font=label, fill="#13291d")

    sequence = ["Initialize sensor", "Service sensor updates", "Report to LCD and Serial1"]
    for i, step in enumerate(sequence):
        top = 130 + 50 * i
        draw.rounded_rectangle(
            (418, top, 920, top + 40), radius=10,
            fill="#24695d" if i == stage else "#25374c",
        )
        draw.text((440, top + 8), step, font=detail, fill="#f7fafc")

    draw.text((40, 288), "Illustrative values. See the recorded demo for the hardware setup.", font=detail, fill="#bbd0e4")
    return image


def main() -> None:
    frames = [frame(stage) for stage in range(3)]
    frames[2].save(ASSETS / "pulse-wave-preview.png", optimize=True)
    frames[0].save(
        ASSETS / "pulse-wave.gif", save_all=True, append_images=frames[1:],
        duration=[1000, 1000, 1800], loop=0, optimize=True,
    )


if __name__ == "__main__":
    main()
