"""Visual primitives shared between projects. Positions are fractions of the canvas."""

from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps
from functools import lru_cache
import math

STYLES = {
    "clean": ("#111419", "#f6f3eb", "#aeef82", "fade", 0.025),
    "punch": ("#161215", "#fff8e9", "#ff5533", "wipe", 0.07),
    "cinema": ("#10191d", "#efe8d8", "#d2ab76", "fade", 0.005),
}


@lru_cache(64)
def font(path, size):
    if path == "builtin":
        return ImageFont.load_default(size=size)
    return ImageFont.truetype(path, size)


def lettering(im, text, path, size, y, color, stroke=0):
    draw = ImageDraw.Draw(im)
    while True:
        face = font(path, size)
        x0, y0, x1, y1 = draw.multiline_textbbox(
            (0, 0), text, font=face, align="center"
        )
        ratio = min(
            im.width * 0.88 / max(1, x1 - x0), im.height * 0.76 / max(1, y1 - y0)
        )
        if ratio >= 1 or size <= 1:
            break
        size = max(1, int(size * ratio))
    draw.multiline_text(
        ((im.width - x0 - x1) / 2, im.height * y - (y0 + y1) / 2),
        text,
        font=face,
        align="center",
        fill=color,
        stroke_width=stroke,
        stroke_fill="#101118",
    )


def graphics(im, t, pulse, accent):
    w, h = im.size
    d = ImageDraw.Draw(im)
    for i in range(45):
        x = w * (0.08 + 0.84 * i / 44)
        length = h * (0.006 + (0.018 + 0.045 * pulse) * math.sin(i * 0.23 + t * 4) ** 4)
        d.line(
            (x, h * 0.71 - length, x, h * 0.71 + length),
            fill=accent,
            width=max(1, w // 360),
        )


def grade(im, effect, pulse):
    if effect == "mono":
        return ImageOps.grayscale(im).convert("RGB")
    if effect == "flash":
        return ImageEnhance.Brightness(im).enhance(1 + 0.38 * pulse)
    if effect == "none":
        return im
    raise ValueError("Unknown effect " + effect)


def transition(old, new, name, u):
    u = u * u * (3 - 2 * u)
    if name == "fade":
        return Image.blend(old, new, u)
    if name == "wipe":
        x = round(new.width * u)
        old.paste(new.crop((0, 0, x, new.height)), (0, 0))
        return old
    if name == "push":
        x = round(new.width * u)
        old.paste(old.copy(), (-x, 0))
        old.paste(new, (new.width - x, 0))
        return old
    raise ValueError("Unknown transition " + name)
