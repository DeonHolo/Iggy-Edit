"""Smoke-test a standalone copy without any franchise files or GPU modules."""

import json
import shutil
import subprocess as sp
import sys
import tempfile
from pathlib import Path

from imageio_ffmpeg import get_ffmpeg_exe, read_frames
from PIL import Image


def test():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = Path(__file__).resolve().parent
        for name in ["Engine", "Publishing"]:
            shutil.copytree(
                src / name, root / name, ignore=shutil.ignore_patterns("__pycache__")
            )
        (root / "Brand").mkdir()
        Image.new("RGBA", (120, 48), (120, 177, 255, 160)).save(
            root / "Brand/signature.png"
        )
        for file in ["editkit.py", "brand.py", "publish.py"]:
            shutil.copy(src / file, root)

        def run(*args):
            sp.check_call([sys.executable, "editkit.py", *args], cwd=root)

        sp.check_call(
            [
                get_ffmpeg_exe(),
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=30",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=400",
                "-metadata",
                "comment=Gemini test input",
                "-metadata:s:a:0",
                "handler_name=AI-generated test audio",
                "-t",
                "3",
                "sample.mp4",
            ],
            cwd=root,
        )
        run("reference", "vertical", "--video", "sample.mp4", "--length", "2")
        from Engine.export_check import delivery_copy, inspect_mp4

        sample = root / "sample.mp4"
        assert "generator tag" in inspect_mp4(sample)
        copy = root / "delivery.mp4"
        delivery_copy(sample, copy, ["artist=Iggy"])
        assert not inspect_mp4(copy) and b"Iggy" in copy.read_bytes()
        assert "generator tag" in inspect_mp4(sample)
        for existing in [sample, copy]:
            try:
                delivery_copy(sample, existing)
            except FileExistsError:
                continue
            raise AssertionError("overwriting an existing master must fail")
        for name, size in [
            ("vertical", (1080, 1920)),
            ("square", (1080, 1080)),
            ("landscape", (1920, 1080)),
        ]:
            args = (
                []
                if name == "square"
                else ["--media", "sample.mp4", "Brand/signature.png"]
            )
            run(
                "new",
                name,
                "--audio",
                "sample.mp4",
                "--length",
                "2.5",
                "--bpm",
                "120",
                "--format",
                name,
                "--style",
                "punch",
                *args,
            )
            p = root / "Projects" / name
            data = json.loads((p / "edit.json").read_text())
            data["captions"] = [[0, 2, "studio test"]]
            if args:
                data["shots"][0]["layers"] = [
                    {"media": "../../Brand/signature.png", "zoom": 0.35}
                ]
            (p / "edit.json").write_text(json.dumps(data))
            run("validate", name)
            run("board", name)
            run("preview", name, "--start", ".85", "--end", "1.21")
            run("final", name, "--end", ".1")
            video = p / "final-0-6.mp4"
            assert not inspect_mp4(video)
            r = read_frames(str(video))
            info = next(r)
            assert (
                info["size"] == size
                and info["audio_codec"] == "aac"
                and info["fps"] == 60
                and len(list(r)) == 6
            )
            release = json.loads((root / "Publishing/template.json").read_text())
            release.update(video=str(video), title="Test", caption="sample")
            (p / "release.json").write_text(json.dumps(release))
            sp.check_call([sys.executable, "publish.py", name], cwd=root)
            assert "sample" in (p / "drafts.md").read_text(encoding="utf8")
            print("OK", name)


if __name__ == "__main__":
    test()
