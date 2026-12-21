import argparse
import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np
from brand import MARK
from Engine.audio import analyze

HERE = Path(__file__).resolve().parent
FPS = 60


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf8")


def asset(path, folder):
    # Projects can move together with their source folders.
    try:
        return Path(os.path.relpath(path, folder)).as_posix()
    except ValueError:  # Different Windows drives
        return path.as_posix()


def create(a, p):
    if p.exists() and any(x.name != "reference" for x in p.iterdir()):
        raise SystemExit("Choose a new project name. Existing edits are preserved.")
    src = Path(a.audio).resolve(strict=True)
    assets = [asset(Path(f).resolve(strict=True), p) for f in a.art]
    if not 0 <= a.first < a.length:
        raise ValueError("The first beat must be inside the excerpt")
    if a.engine == "rig" and not assets:
        raise ValueError("Rig projects need one or more registered images via --media")
    n, bpm, beats, bass = analyze(src, a.offset, a.length)
    if n < round(a.length * FPS) - 1:
        print(f"Source ends early. Using {n / FPS:.3f}s of audio.")
    if a.bpm:
        if not 30 <= a.bpm <= 300:
            raise ValueError("Check BPM")
        bpm = a.bpm
        beats = list(map(float, np.arange(a.first, n / FPS, 60 / bpm).round(4)))
    if a.engine == "rig":
        from Engine.rig import SIZES, placed, validate

        p.mkdir(parents=True, exist_ok=True)
        layers = [
            {"id": f"layer{i}", "media": f, "rect": placed(p / f, SIZES[a.format])}
            for i, f in enumerate(assets, 1)
        ]
        config = {
            "engine": "rig",
            "format": a.format,
            "audio": asset(src, p),
            "offset": a.offset,
            "frames": n,
            "beats": beats,
            "camera": {},
            "layers": layers,
        }
        validate(config, p)
        dump(p / "edit.json", config)
        print(p, n, "frames,", len(layers), "layers. Add poses in edit.json")
        return
    p.mkdir(parents=True, exist_ok=True)
    np.save(p / "bass.npy", bass)
    stride = {"punch": 2, "clean": 4, "cinema": 8}[a.style]
    cuts = [0] + [t for t in beats[stride::stride] if 0.5 < t < n / FPS - 0.6]
    from Engine.stage import plan

    scenes = plan(a, assets, cuts)
    dump(
        p / "edit.json",
        {
            "engine": "studio",
            "format": a.format,
            "style": a.style,
            "font": a.font,
            "audio": asset(src, p),
            "offset": a.offset,
            "frames": n,
            "bpm_guess": bpm,
            "beats": beats,
            "shots": scenes,
            "captions": [],
            "watermark": {} if MARK.is_file() else None,
        },
    )
    (p / "beats.csv").write_text(
        "seconds,frame,bass\n"
        + "".join(
            f"{t},{round(t * 60)},{bass[min(len(bass) - 1, round(t * 120))]:.3f}\n"
            for t in beats
        )
    )
    print(
        p, n, "frames, estimated BPM", bpm, len(beats), "beats,", len(scenes), "shots"
    )


def run(a):
    if not re.fullmatch("[A-Za-z0-9_-]+", a.name):
        raise ValueError("Use letters, numbers, dash or underscore")
    if a.tag and a.action not in {"board", "preview", "final", "review", "editor"}:
        raise ValueError("--tag versions a board, preview, final, review or editor")
    if a.take:
        if a.action in {"demo", "glory", "new", "reference"} or (
            a.action == "review" and a.video
        ):
            raise ValueError("Use --take to open or render an existing Rig timeline")
        if a.action != "validate" and not a.tag:
            a.tag = "take"
    if a.notes and a.action != "review":
        raise ValueError("Use --notes with review")
    if a.video and a.action not in {"reference", "review", "editor"}:
        raise ValueError("Use --video with reference, review or editor")
    project = HERE / "Projects" / a.name
    if not project.resolve().is_relative_to((HERE / "Projects").resolve()):
        raise ValueError("Project link points outside Projects")
    if a.action == "glory":
        from Engine.editor import copy_example

        return copy_example(project)
    if a.action == "editor":
        from Engine.editor import build, read_project

        return build(project, read_project(project, a.take), a.tag, a.video)
    if a.action == "demo":
        from Engine.demo import build

        return build(project)
    if a.action == "review":
        from Engine.review import build

        return build(project, a)
    if a.action == "new":
        if not a.audio or not 0 <= a.offset < float("inf") or not 1 <= a.length <= 180:
            raise ValueError("Provide --audio and a 1 to 180 second duration")
        return create(a, project)
    if a.action == "reference":
        if not a.video or not 1 <= a.length <= 180 or not 0 <= a.offset < float("inf"):
            raise ValueError("Use --video, --offset and --length")
        from Engine.reference import inspect_clip

        return inspect_clip(
            project, Path(a.video).resolve(strict=True), a.offset, a.length
        )

    from Engine.editor import read_project

    cfg = read_project(project, a.take)
    if "engine" not in cfg:
        raise ValueError("Set engine to studio or rig, or use the original legacy renderer.")
    from Engine.project import preflight

    lo, hi = preflight(a, project, cfg)
    if a.action != "validate":
        if cfg["engine"] == "rig":
            from Engine.rig_draw import render

            return render(a, project, cfg, lo, hi)
        from Engine.stage import render

        return render(a, project, cfg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Cut clips, animate layers or review a local film at its own frame rate."
    )
    parser.add_argument(
        "action",
        choices=[
            "new",
            "board",
            "preview",
            "final",
            "reference",
            "demo",
            "validate",
            "review",
            "editor",
            "glory",
        ],
    )
    parser.add_argument("name")
    parser.add_argument("--audio")
    parser.add_argument("--offset", type=float, default=0)
    parser.add_argument("--bpm", type=float)
    parser.add_argument("--first", type=float, default=0)
    parser.add_argument("--length", type=float, default=19)
    parser.add_argument("--art", "--media", nargs="*", default=[])
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--end", type=float)
    parser.add_argument(
        "--format", choices=["square", "vertical", "landscape"], default="vertical"
    )
    parser.add_argument(
        "--style", choices=["clean", "punch", "cinema"], default="clean"
    )
    parser.add_argument("--font", default="builtin")
    parser.add_argument("--engine", choices=["studio", "rig"], default="studio")
    parser.add_argument("--tag", help="version suffix, refuses overwrites")
    parser.add_argument("--notes", type=Path, help="optional review cue list in JSON")
    parser.add_argument(
        "--take",
        type=Path,
        help="render a saved editor JSON using the original project assets",
    )
    parser.add_argument("--video")
    parser.add_argument("--title")
    try:
        run(parser.parse_args())
    except KeyError as error:
        parser.error(f"Missing project field {error}")
    except (
        TypeError,
        ValueError,
        OSError,
        RuntimeError,
        subprocess.CalledProcessError,
    ) as error:
        parser.error(str(error))
