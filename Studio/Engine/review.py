"""Build an offline, frame-steppable HTML review. Media stays beside the page."""

import json
import os
from pathlib import Path
from urllib.parse import quote

from imageio_ffmpeg import read_frames

from .project import preflight, target
from .rig import FPS, SIZES, guides


def relative(file, root):
    try:
        rel = os.path.relpath(file, root)
    except ValueError:  # Different Windows drives, local use only.
        return file.as_uri()
    return quote(Path(rel).as_posix(), safe="/-._~")


def probe(path):
    stream = read_frames(str(path))
    try:
        meta = next(stream)
        next(stream)
    finally:
        stream.close()
    if not meta.get("duration") or not meta.get("fps"):
        raise ValueError("Review requires a finite, constant-frame-rate video")
    return meta


def build(folder, args):
    notes = json.loads(args.notes.read_text(encoding="utf-8-sig")) if args.notes else {}
    if not isinstance(notes, dict):
        raise TypeError("Review notes must be an object")
    label = notes.get("title", folder.name.replace("-", " ").title())
    suffix = "-" + args.tag if args.tag else ""
    args.action = "preview"
    target(args, folder, 0, 1)
    out = folder / f"review{suffix}.html"
    if out.is_symlink() or (args.notes and out.resolve() == args.notes.resolve()):
        raise ValueError("Choose a separate review destination")
    if args.tag and out.exists():
        raise FileExistsError("Choose another --tag to preserve this review")
    songs = {}
    if not isinstance(notes.get("tracks", {}), dict):
        raise TypeError("Tracks must map names to aligned files")
    for name, source in notes.get("tracks", {}).items():
        path = (args.notes.parent / source).resolve(strict=True)
        if path == out.resolve() or not path.is_file():
            raise ValueError("Choose a separate audio track")
        songs[name] = relative(path, folder)
    default = []
    overlays = {}
    origin = 0
    if args.video:
        clip = Path(args.video).resolve(strict=True)
        if clip == out.resolve():
            raise ValueError("Choose a separate review destination")
        if getattr(args, "start", 0) or getattr(args, "end", None) is not None:
            raise ValueError(
                "Use --video with a complete clip, or omit it to render a project range"
            )
        meta = probe(clip)
        fps = meta["fps"]
        frames = round(meta["duration"] * fps)
        w, h = meta["size"]
        if frames < 1:
            raise ValueError("Empty video")
    else:
        from .editor import read_project

        cfg = read_project(folder, getattr(args, "take", None))
        if cfg.get("engine") not in ("studio", "rig"):
            raise ValueError("Supply --video for a custom or legacy render")
        origin, end = preflight(args, folder, cfg)
        fps, frames = FPS, end - origin
        clip = args.target
        w, h = SIZES[cfg["format"]]
        if cfg["engine"] == "rig":
            from .rig_draw import render

            overlays = {
                "names": [l["id"] for l in cfg["layers"]],
                "frames": [guides(cfg, k) for k in range(origin, end)],
            }
        else:
            from .stage import render

            for i, shot in enumerate(cfg["shots"]):
                title = shot.get("text") or f"Shot {i + 1:02d}"
                default.append([shot["at"], title, shot.get("transition", "cut")])
        default = cfg.get("cues", default)
        label = notes.get("title", cfg.get("title", label))
    chapters = []
    last = -1
    for at, title, detail in notes.get("cues", default):
        if not isinstance(title, str) or not isinstance(detail, str):
            raise TypeError("Each cue needs a title and description")
        frame = round(at * fps) - origin
        if frame + origin <= last:
            raise ValueError("Place cues in increasing frame order")
        last = frame + origin
        if frame >= frames:
            continue
        if frame <= 0:
            chapters = [[0, title, detail]]
        else:
            chapters.append([frame, title, detail])
    if not chapters or chapters[0][0]:
        chapters.insert(0, [0, "Opening", "Play or step through the shot."])
    if not args.video:
        if cfg["engine"] == "rig":
            render(args, folder, cfg, origin, end)
        else:
            render(args, folder, cfg)
    model = {
        "title": label,
        "video": relative(clip, folder),
        "fps": fps,
        "frames": frames,
        "offset": origin,
        "width": w,
        "height": h,
        "cues": chapters,
        "rig": overlays,
        "tracks": songs,
    }
    template = Path(__file__).with_name("review.html").read_text(encoding="utf8")
    page = template.replace(
        "/*PROJECT*/", json.dumps(model, separators=(",", ":")).replace("<", "\\u003c")
    )
    folder.mkdir(exist_ok=True, parents=True)

    with out.open("x" if args.tag else "w", encoding="utf8") as stream:
        stream.write(page)
    print(out)
