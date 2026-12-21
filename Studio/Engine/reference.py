"""Sample local reference footage without copying it into a timeline."""

import csv
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from imageio_ffmpeg import read_frames
from .audio import analyze


def inspect_clip(project, src, offset, length):
    folder = project / "reference"
    folder.mkdir(exist_ok=True, parents=True)
    if src == (folder / "board.jpg").resolve():
        raise ValueError("Select a different input")
    reader = read_frames(
        str(src),
        input_params=["-ss", str(offset)],
        output_params=[
            "-t",
            str(length),
            "-vf",
            "fps=8,scale=192:192:force_original_aspect_ratio=decrease",
        ],
    )
    try:
        meta = next(reader)
        size = meta["size"]
        frames = [Image.frombytes("RGB", size, b) for b in reader]
    finally:
        reader.close()
    if not frames:
        raise ValueError("Empty reference range")
    gray = np.asarray(
        [np.asarray(i.convert("L").resize((48, 48)), float) for i in frames]
    )
    delta = abs(np.diff(gray, axis=0, prepend=gray[:1])).mean(axis=(1, 2))
    peaks = [
        i
        for i, v in enumerate(delta)
        if v > max(18, np.median(delta) * 3) and v == max(delta[max(0, i - 2) : i + 3])
    ]
    with (folder / "motion.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["source_seconds", "mean_luma_change", "possible_cut"])
        for i, val in enumerate(delta):
            writer.writerow([offset + i / 8, round(val, 2), int(i in peaks)])
    samples = sorted(
        set(np.linspace(0, len(frames) - 1, 8, dtype=int))
        | set(sorted(peaks, key=lambda x: -delta[x])[:12])
    )
    board = Image.new("RGB", (768, 216 * ((len(samples) + 3) // 4)), "#141416")
    draw = ImageDraw.Draw(board)
    for j, i in enumerate(samples):
        x, y = j % 4 * 192, j // 4 * 216
        board.paste(ImageOps.pad(frames[i], (192, 192)), (x, y))
        draw.text((x + 5, y + 195), f"{offset + i / 8:.3f}s", fill="white")
    board.save(folder / "board.jpg", quality=93)
    info = f"{src.name}   {meta['source_size']}   {meta['fps']} fps\nPossible cuts in source seconds: {[offset + i / 8 for i in peaks]}\n"
    if meta.get("audio_codec") and len(frames) > 8:
        _, bpm, beats, _ = analyze(src, offset, length)
        info += f"Estimated BPM {bpm}\nBeats relative to excerpt: {beats}\n"
    (folder / "notes.txt").write_text(info, encoding="utf8")
    print(folder)
