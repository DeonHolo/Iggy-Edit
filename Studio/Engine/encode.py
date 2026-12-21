import subprocess as sp
from pathlib import Path
from .audio import FF
from .export_check import FRESH_TAGS, report

FPS = 60


def encode(a, p, cfg, lo, hi, width, height, frame):
    out = getattr(a, "target", p / f"{a.action}-{lo}-{hi}.mp4")
    temp = out.with_suffix(".part.mp4")
    if (
        out.resolve() == Path(cfg["audio"]).resolve()
        or temp.resolve() == Path(cfg["audio"]).resolve()
    ):
        raise ValueError("Audio conflicts with output")
    cmd = [
        FF,
        "-v",
        "error",
        "-y",
        "-nostdin",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        "60",
        "-i",
        "pipe:0",
        "-ss",
        str(cfg["offset"] + lo / FPS),
        "-i",
        cfg["audio"],
        "-map",
        "0:v",
        "-map",
        "1:a:0",
        *FRESH_TAGS,
        "-t",
        str((hi - lo) / FPS),
        "-c:v",
        "libx264",
        "-crf",
        "16" if a.action == "final" else "20",
        "-threads",
        "3",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(temp),
    ]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    try:
        for k in range(lo, hi):
            proc.stdin.write(frame(k))
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode:
        raise RuntimeError("Encoding failed")
    raw = sp.check_output(
        [
            FF,
            "-v",
            "error",
            "-xerror",
            "-i",
            str(temp),
            "-map",
            "0:v",
            "-vf",
            "scale=8:8",
            "-pix_fmt",
            "gray",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    if len(raw) != 64 * (hi - lo):
        raise ValueError("Unexpected decoded frame count")
    sp.check_call(
        [
            FF,
            "-v",
            "error",
            "-xerror",
            "-i",
            str(temp),
            "-map",
            "0:a:0",
            "-f",
            "null",
            "-",
        ]
    )
    if a.action == "final":
        report(temp)
    temp.replace(out)
    print(out)
