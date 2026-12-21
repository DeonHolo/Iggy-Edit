"""Independent offline compositor for timed clips, transparent layers and type."""

import itertools
import math
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

import numpy as np
from brand import Signature
from imageio_ffmpeg import read_frames
from PIL import Image, ImageDraw, ImageOps

from .effects import STYLES, grade, graphics, lettering, transition
from .encode import FPS, encode

SIZES = {"vertical": (1080, 1920), "square": (1080, 1080), "landscape": (1920, 1080)}
VIDEO = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".m4v", ".gif", ".mts"}


def plan(a, assets, cuts):
    shots = []
    for i, t in enumerate(cuts):
        row = {"at": t, "transition": STYLES[a.style][3] if i else "cut"}
        if assets:
            media = assets[i % len(assets)]
            video = Path(media).suffix.lower() in VIDEO
            row.update(
                media=media,
                fit="cover" if video else "contain",
                zoom=1,
                drift=0 if video else 0.07,
            )
            if video:
                row["in"] = t if len(assets) == 1 else 0
        if not assets or (i == 0 and a.title):
            row["text"] = a.title or a.name.replace("-", " ").upper()
        shots.append(row)
    return shots


@lru_cache(5)
def still(path):
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert("RGBA")


class Clip:
    def __init__(self, path):
        self.path = path
        self.stream = None
        self.index = -1

    def close(self):
        if self.stream:
            self.stream.close()

    def get(self, k):
        if k < 0:
            raise ValueError("Clip time must be positive")
        if self.stream is None or k < self.index or k - self.index > 90:
            self.close()
            self.stream = read_frames(
                str(self.path),
                input_params=["-ss", str(k / FPS)],
                output_params=["-vf", "fps=60"],
            )
            self.size = next(self.stream)["size"]
            self.index = k - 1
            self.raw = None
        while self.index < k:
            self.raw = next(self.stream, None)
            if self.raw is None:
                raise ValueError(
                    f"Clip ends before {k / FPS:.3f}s in {self.path}. Trim the shot or change its in point."
                )
            self.index += 1
        return Image.frombytes("RGB", self.size, self.raw)


def render(a, p, cfg):
    n = cfg["frames"]
    shots = cfg["shots"]
    starts = [round(row["at"] * FPS) for row in shots] + [n]
    if starts[0] != 0 or any(np.diff(starts) <= 0):
        raise ValueError("Start at zero and keep shots in order within the song")
    lo = round(a.start * FPS)
    hi = n if a.end is None else min(n, round(a.end * FPS))
    if not 0 <= lo < hi <= n:
        raise ValueError("Invalid time range")
    w, h = [v if a.action == "final" else v // 2 for v in SIZES[cfg["format"]]]
    small = min(w, h)

    def locate(path):
        return (p / path).resolve()

    cfg["audio"] = str(locate(cfg["audio"]))
    face = cfg["font"]
    if locate(face).is_file():
        face = str(locate(face))
    bg, ink, accent, _, gain = STYLES[cfg["style"]]
    bg, ink, accent = cfg.get("palette", [bg, ink, accent])
    mark_data = cfg.get("watermark")
    if mark_data is not None:
        mark_data = dict(mark_data)
        if "path" in mark_data:
            mark_data["path"] = locate(mark_data["path"])
    mark = Signature(w, h, **mark_data) if mark_data is not None else None
    sources = {Path(cfg["audio"])}
    for row in shots:
        for layer in [row, *row.get("layers", [])]:
            if layer.get("media"):
                sources.add(locate(layer["media"]))
    out = getattr(a, "target", p / f"{a.action}-{lo}-{hi}.mp4")
    targets = (
        [getattr(a, "target", p / "board.jpg")]
        if a.action == "board"
        else [out, out.with_suffix(".part.mp4")]
    )
    if any(f.resolve() in sources for f in targets):
        raise ValueError("Choose a different output from your source")
    clips = {}
    beats = np.asarray(cfg["beats"])
    bass = np.load(p / "bass.npy")

    def shot(j, k):
        row = shots[j]
        dt = (k - starts[j]) / FPS
        t = k / FPS
        u = (k - starts[j]) / (starts[j + 1] - starts[j])
        pulse = math.exp(-14 * float(np.min(abs(beats - t)))) if beats.size else 0
        pulse = 0.8 * pulse + 0.2 * float(bass[k * 2])
        canvas = Image.new("RGB", (w, h), row.get("background", bg))
        layers = row.get("layers", [])
        if row.get("media"):
            layers = [row] + layers
        if not layers:
            graphics(canvas, t, pulse, accent)
        for i, layer in enumerate(layers):
            path = locate(layer["media"])
            if path.suffix.lower() in VIDEO:
                key = (j, i)
                if key not in clips:
                    clips[key] = Clip(path)
                im = clips[key].get(
                    round(FPS * (layer.get("in", 0) + dt * layer.get("speed", 1)))
                )
            else:
                im = still(path)
            fit = {"cover": max, "contain": min}[layer.get("fit", "contain")]
            scale = (
                fit(w / im.width, h / im.height)
                * layer.get("zoom", 1)
                * (1 + u * layer.get("drift", 0) + layer.get("pulse", gain) * pulse)
            )
            x, y = layer.get("pan", [0, 0])
            dx, dy = layer.get("travel", [0, 0])
            x = w * (0.5 + x + u * dx)
            y = h * (0.5 + y + u * dy)
            patch = im.transform(
                (w, h),
                Image.Transform.AFFINE,
                (
                    1 / scale,
                    0,
                    im.width / 2 - x / scale,
                    0,
                    1 / scale,
                    im.height / 2 - y / scale,
                ),
                Image.Resampling.BICUBIC,
            )
            canvas.paste(patch, (0, 0), patch if patch.mode == "RGBA" else None)
        canvas = grade(canvas, row.get("effect", "none"), pulse)
        if row.get("text"):
            rise = (1 - min(1, dt / 0.25)) ** 3
            lettering(
                canvas,
                row["text"],
                face,
                round(small * row.get("size", 0.16) * (1 + gain * pulse)),
                row.get("y", 0.5) + 0.12 * rise,
                row.get("ink", ink),
                max(1, small // 450) if layers else 0,
            )
        return canvas

    def frame(k):
        j = bisect_right(starts, k) - 1
        for key in list(clips):
            if key[0] != j:
                clips.pop(key).close()
        row = shots[j]
        canvas = shot(j, k)
        length = min(round(row.get("duration", 0.14) * FPS), starts[j + 1] - starts[j])
        mode = row.get("transition", "cut")
        if j and mode != "cut" and k - starts[j] < length:
            canvas = transition(
                previous(j).copy(), canvas, mode, (k - starts[j] + 1) / length
            )
        for l, r, s in cfg["captions"]:
            if l <= k / FPS < r:
                lettering(
                    canvas,
                    s,
                    face,
                    round(small * 0.05),
                    0.84,
                    ink,
                    max(1, small // 360),
                )
        raw = canvas.tobytes()
        return mark.paint(raw) if mark else raw

    @lru_cache(1)
    def previous(j):
        return shot(j - 1, starts[j] - 1)

    try:
        if a.action == "board":
            indices = [
                (j, max(lo, i) + int((min(b, hi) - max(lo, i)) * 0.41))
                for j, (i, b) in enumerate(itertools.pairwise(starts))
                if i < hi and b > lo
            ]
            tw, th = round(288 * w / max(w, h)), round(288 * h / max(w, h))
            cols = min(len(indices), 5 if w < h else 4)
            board = Image.new(
                "RGB",
                (cols * tw, (th + 26) * math.ceil(len(indices) / cols)),
                "#16171a",
            )
            d = ImageDraw.Draw(board)
            for j, (shot_id, k) in enumerate(indices):
                x, y = j % cols * tw, j // cols * (th + 26)
                board.paste(
                    Image.frombytes("RGB", (w, h), frame(k)).resize(
                        (tw, th), Image.Resampling.LANCZOS
                    ),
                    (x, y),
                )
                d.text(
                    (x + 6, y + th + 5),
                    f"{k / FPS:.2f}s   {shots[shot_id].get('transition', 'cut')}",
                    fill="white",
                )
            board.save(targets[0], quality=94)
            print(targets[0])
        else:
            encode(a, p, cfg, lo, hi, w, h, frame)
    finally:
        for clip in clips.values():
            clip.close()
