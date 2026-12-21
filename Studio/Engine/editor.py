"""Build a local, self-contained animation editor from a checked Rig timeline."""

import base64
import io
import json
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageOps

from .audio import FF
from .project import check_audio
from .rig import FPS, SIZES, validate

UI = Path(__file__).with_name("Editor")


def read_project(folder, take=None):
    base = json.loads((folder / "edit.json").read_text(encoding="utf-8-sig"))
    if not take:
        return base
    work = json.loads(Path(take).read_text(encoding="utf-8-sig"))
    if not isinstance(work, dict) or base.get("engine") != "rig":
        raise ValueError("A take must be a Rig project")
    # Explicitly bind the take to this project. Never read a new media path
    # merely because it appeared in downloaded keyframe data.
    for name in ("engine", "frames", "audio", "offset", "format"):
        if base[name] != work.get(name):
            raise ValueError(f"Take belongs to a different project ({name})")
    if not isinstance(work.get("layers"), list) or not all(
        isinstance(l, dict) for l in work["layers"]
    ):
        raise ValueError("Missing layers")

    def assets(cfg):
        return [(l["id"], l["media"]) for l in cfg["layers"]]

    if assets(work) != assets(base):
        raise ValueError("Take must keep the original project layers and sources")
    # Keep production metadata (notes, labels, palette and credits) in the base.
    result = {**base, "layers": work["layers"], "camera": work.get("camera", {})}
    if not isinstance(result["camera"], dict):
        raise ValueError("Invalid camera controls")
    validate(result, folder)
    return result


def uri(mime, data):
    return "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")


def excerpt(path, offset, duration):
    # Use exact PCM timing for short takes. Seekable MP3 output preserves the
    # encoder's gapless metadata on longer timelines.
    pcm = subprocess.check_output(
        [
            FF,
            "-v",
            "error",
            "-nostdin",
            "-ss",
            str(offset),
            "-i",
            str(path),
            "-t",
            str(duration),
            "-map",
            "0:a:0",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-f",
            "s16le",
            "-",
        ]
    )
    if not pcm:
        raise ValueError("The editor needs audio within the selected range")
    raw = np.frombuffer(pcm, "<i2").reshape(-1, 2).astype("f4")
    edges = np.arange(960) * len(raw) // 960
    peaks = np.maximum.reduceat(np.abs(raw).max(axis=1), edges)
    if duration <= 8:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as out:
            out.setparams((2, 2, 48000, 0, "NONE", "NONE"))
            out.writeframes(pcm)
        data = uri("audio/wav", buf.getvalue())
    else:
        with tempfile.TemporaryDirectory() as root:
            dest = Path(root) / "excerpt.mp3"
            subprocess.run(
                [
                    FF,
                    "-v",
                    "error",
                    "-nostdin",
                    "-f",
                    "s16le",
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    "-i",
                    "pipe:0",
                    "-c:a",
                    "libmp3lame",
                    "-b:a",
                    "192k",
                    str(dest),
                ],
                input=pcm,
                check=True,
            )
            data = uri("audio/mpeg", dest.read_bytes())
    return data, np.round(100 * peaks / max(float(peaks.max()), 1)).astype(int).tolist()


def reference(path):
    # Retain the full film beside the distributed example. Embed a smaller
    # playback copy for an offline editor that can travel as a single file.
    with tempfile.TemporaryDirectory() as root:
        dest = Path(root) / "reference.mp4"
        subprocess.run(
            [
                FF,
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(Path(path).resolve(strict=True)),
                "-map",
                "0:v:0",
                "-map",
                "0:a:0?",
                "-map_metadata",
                "-1",
                "-map_chapters",
                "-1",
                "-vf",
                "scale=960:960:force_original_aspect_ratio=decrease:force_divisible_by=2",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "19",
                "-threads",
                "4",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-movflags",
                "+faststart",
                str(dest),
            ],
            check=True,
        )
        return uri("video/mp4", dest.read_bytes())


def build(folder, cfg, tag=None, video=None):
    if cfg.get("engine") != "rig":
        raise ValueError(
            "The joint editor needs a Rig project. Use review for rendered films."
        )
    if tag and not re.fullmatch(r"[A-Za-z0-9_-]+", tag):
        raise ValueError("Use a simple version tag")
    out = folder / ("editor" + ("-" + tag if tag else "") + ".html")
    sources = [folder / cfg["audio"], *(folder / l["media"] for l in cfg["layers"])]
    if video:
        sources.append(Path(video))
    if out.is_symlink() or any(f.resolve() == out.resolve() for f in sources):
        raise ValueError("Choose an editor destination separate from any source")
    if tag and out.exists():
        raise FileExistsError("Choose a new tag to keep the previous editor")
    if (
        type(cfg["frames"]) is not int
        or not 1 <= cfg["frames"] <= 180 * FPS
        or cfg["offset"] < 0
    ):
        raise ValueError("Editor supports up to 180 seconds of animation")
    validate(cfg, folder)
    check_audio(folder, cfg)
    audio, peaks = excerpt(folder / cfg["audio"], cfg["offset"], cfg["frames"] / FPS)
    images = {}
    for layer in cfg["layers"]:
        path = layer["media"]
        if path in images:
            continue
        with Image.open(folder / path) as im:
            px = ImageOps.exif_transpose(im).convert("RGBA")
            buf = io.BytesIO()
            px.info.clear()
            px.save(buf, format="PNG")
            images[path] = uri("image/png", buf.getvalue())
    doc = {
        "cfg": cfg,
        "fps": FPS,
        "size": SIZES[cfg["format"]],
        "slug": folder.name,
        "images": images,
        "audio": audio,
        "wave": peaks,
        "bg": ImageColor.getrgb(cfg.get("background", "#111419"))[:3],
        "film": reference(video) if video else None,
    }
    page = (UI / "index.html").read_text(encoding="utf8")
    # Keep the font's OFL and every runtime dependency in the portable file.
    for token, name in [
        ("FONT", "font.css"),
        ("OFL", "OFL.txt"),
        ("CSS", "editor.css"),
        ("MATH", "motion.js"),
        ("VIEW", "preview.js"),
        ("CONTROLLER", "editor.js"),
    ]:
        page = page.replace("/*" + token + "*/", (UI / name).read_text(encoding="utf8"))
    model = json.dumps(doc, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    page = page.replace("/*DATA*/", model)
    with out.open("x" if tag else "w", encoding="utf8", newline="\n") as f:
        f.write(page)
    print(out)
    return out


def copy_example(folder):
    src = UI.parents[1] / "Examples" / "GloryRig"
    if not (src / "edit.json").is_file():
        raise FileNotFoundError(
            "Use the bundled GloryRig example or your existing glory-roar project"
        )
    if folder.exists():
        raise FileExistsError("Choose a fresh project name")
    cfg = read_project(src)
    files = ["edit.json", cfg["audio"], *(l["media"] for l in cfg["layers"])]
    for file in files:
        if (
            Path(file).name != file
            or not (src / file).is_file()
            or (src / file).is_symlink()
        ):
            raise ValueError("Incomplete example media")
    folder.mkdir(parents=True)
    for name in files:
        shutil.copyfile(src / name, folder / name)
    print(folder)
