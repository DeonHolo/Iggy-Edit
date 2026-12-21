"""Apply a reusable straight-alpha signature to an RGB frame before encoding."""

from pathlib import Path

import numpy as np
from PIL import Image

BRAND = Path(__file__).parent / "Brand"
MARK = BRAND / "signature.png"


class Signature:
    def __init__(
        self, width, height, path=MARK, opacity=0.45, scale=0.16, left=0.023, top=0.032
    ):
        image = Image.open(path).convert("RGBA")
        w = round(width * scale)
        h = round(w * image.height / image.width)
        rgba = np.array(
            image.resize((w, h), Image.Resampling.LANCZOS), dtype=np.float32
        )
        self.a = rgba[:, :, 3:] * (opacity / 255)
        self.ink = rgba[:, :, :3] * self.a
        x, y = round(left * width), round(top * height)
        if x < 0 or y < 0 or x + w > width or y + h > height:
            raise ValueError("Signature outside frame")
        self.box = np.s_[y : y + h, x : x + w]
        self.shape = (height, width, 3)

    def paint(self, data, strength=1):
        frame = np.frombuffer(data, np.uint8).reshape(self.shape).copy()
        patch = frame[self.box]
        patch[:] = np.clip(
            self.ink * strength + patch * (1 - self.a * strength) + 0.5, 0, 255
        )
        return frame.tobytes()
