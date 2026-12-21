"""Checks shared by both timeline types, before a long render starts."""

import itertools
import re
import subprocess

import numpy as np
from PIL import Image, ImageColor

from .audio import FF
from .encode import FPS
from .rig import number, validate, vector
from .stage import SIZES, STYLES, VIDEO


def window(args, cfg):
    count = cfg["frames"]
    if type(count) is not int or count < 1:
        raise ValueError("frames must be a positive integer")
    lo = round(number(args.start, "start") * FPS)
    hi = count if args.end is None else min(count, round(number(args.end, "end") * FPS))
    if not 0 <= lo < hi <= count:
        raise ValueError("Choose a nonempty time range inside the project")
    return lo, hi


def target(args, folder, lo, hi):
    suffix = ""
    if args.tag:
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.tag):
            raise ValueError("Use letters, numbers, dash or underscore in a tag")
        suffix = "-" + args.tag
    if args.action == "board":
        return folder / f"board{suffix}.jpg"
    return folder / f"{args.action}-{lo}-{hi}{suffix}.mp4"


def check_audio(p, cfg):
    # Run only on explicit validate. The start offset is relative to the song.
    samples = subprocess.check_output(
        [
            FF,
            "-v",
            "error",
            "-nostdin",
            "-ss",
            str(cfg["offset"]),
            "-i",
            str(p / cfg["audio"]),
            "-t",
            str(cfg["frames"] / FPS),
            "-map",
            "0:a:0",
            "-ar",
            "12000",
            "-ac",
            "1",
            "-f",
            "s16le",
            "-",
        ]
    )
    if len(samples) // 2 < cfg["frames"] * 200 - 200:
        raise ValueError("Audio ends more than one frame before the timeline")


def check_studio(cfg, p, deep):
    from brand import MARK

    from .effects import font

    if cfg["style"] not in STYLES:
        raise ValueError("Unknown style")
    if (
        cfg.get("watermark") is not None
        and not (p / cfg["watermark"].get("path", MARK)).is_file()
    ):
        raise ValueError("Signature missing. Supply its path or set watermark to null")
    rows = cfg["shots"]
    if not rows:
        raise ValueError("Add a first shot at zero seconds")
    starts = [round(number(r["at"], "shot time") * FPS) for r in rows] + [cfg["frames"]]
    if starts[0] or any(a >= b for a, b in itertools.pairwise(starts)):
        raise ValueError(
            "Start at zero and place every shot at a later frame inside the edit"
        )
    bass = np.load(p / "bass.npy", mmap_mode="r", allow_pickle=False)
    if bass.ndim != 1 or len(bass) < cfg["frames"] * 2 or not np.isfinite(bass).all():
        raise ValueError("bass.npy needs two finite samples per frame")
    if cfg.get("captions") or any(r.get("text") for r in rows):
        face = cfg["font"]
        font(str(p / face) if (p / face).is_file() else face, 24)
    for l, r, s in cfg.get("captions", []):
        if not 0 <= l < r or not isinstance(s, str):
            raise ValueError("Captions need start, end and text")
    inputs = {p / "bass.npy"}
    if cfg.get("watermark") is not None:
        inputs.add((p / cfg["watermark"].get("path", MARK)).resolve())
    if (p / cfg["font"]).is_file():
        inputs.add((p / cfg["font"]).resolve())
    for i, row in enumerate(rows):
        if row.get("transition", "cut") not in ("cut", "fade", "wipe", "push"):
            raise ValueError(f"Shot {i + 1} has an unknown transition")
        if row.get("effect", "none") not in ("none", "mono", "flash"):
            raise ValueError(f"Shot {i + 1} has an unknown effect")
        for layer in ([row] if row.get("media") else []) + row.get("layers", []):
            f = (p / layer["media"]).resolve(strict=True)
            inputs.add(f)
            for field in ("pan", "travel"):
                vector(layer.get(field, [0, 0]), 2, field)
            if layer.get("fit", "contain") not in ("cover", "contain"):
                raise ValueError(f"Shot {i + 1} needs cover or contain")
            if number(layer.get("zoom", 1), "zoom") <= 0 or layer.get("drift", 0) <= -1:
                raise ValueError(f"Shot {i + 1} has an invalid scale")
            if f.suffix.lower() in VIDEO:
                first = number(layer.get("in", 0), "in")
                speed = number(layer.get("speed", 1), "speed")
                last = first + (starts[i + 1] - 1 - starts[i]) * speed / FPS
                if min(first, last) < 0:
                    raise ValueError(f"Shot {i + 1} needs a nonnegative clip time")
                if deep:
                    from .stage import Clip

                    clip = Clip(f)
                    try:
                        clip.get(round(max(first, last) * FPS))
                    finally:
                        clip.close()
            elif deep:
                with Image.open(f) as im:
                    im.verify()
    return inputs


def preflight(args, p, cfg):
    lo, hi = window(args, cfg)
    deep = args.action == "validate"
    if cfg["format"] not in SIZES or number(cfg["offset"], "offset") < 0:
        raise ValueError("Check format and audio offset")
    inputs = {(p / cfg["audio"]).resolve(strict=True), p / "edit.json"}
    if cfg["engine"] == "rig":
        validate(cfg, p)
        ImageColor.getrgb(cfg.get("background", "#111419"))
        inputs.update((p / layer["media"]).resolve() for layer in cfg["layers"])
    elif cfg["engine"] == "studio":
        inputs.update(check_studio(cfg, p, deep))
    else:
        raise ValueError("Unknown engine")
    if deep:
        check_audio(p, cfg)
        if cfg["engine"] == "rig":
            from .rig_draw import context

            ctx = context()
            print("Graphics:", ctx.info["GL_RENDERER"])
            ctx.release()
        print(
            "Validated", cfg["engine"], p.name, cfg["frames"], "frames", cfg["format"]
        )
    else:
        args.target = target(args, p, lo, hi)
        for file in (args.target, args.target.with_suffix(".part.mp4")):
            if file.resolve() in inputs or file.is_symlink():
                raise ValueError("Output would overwrite a source or link")
            if args.tag and file.exists():
                raise FileExistsError("Choose another --tag to preserve this version")
    return lo, hi
