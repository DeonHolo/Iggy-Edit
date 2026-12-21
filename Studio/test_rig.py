"""Geometry, input safety and a real GL render in a disposable project."""

import argparse
import json
import tempfile
import unittest
import wave
from argparse import Namespace
from copy import deepcopy
from pathlib import Path

import numpy as np
from Engine.project import preflight, window
from Engine.review import build
from Engine.rig import SIZES, guides, pose, track, validate, weights
from imageio_ffmpeg import read_frames
from PIL import Image

GPU = False


def options(**kwargs):
    return Namespace(
        **dict(
            {
                "action": "preview",
                "start": 0,
                "end": None,
                "video": None,
                "notes": None,
                "tag": None,
            },
            **kwargs,
        )
    )


class RigTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        Image.new("RGBA", (80, 160), (200, 80, 42, 255)).save(self.root / "arm.png")
        Image.new("RGBA", (50, 50), (40, 175, 245, 255)).save(self.root / "tip.png")
        with wave.open(str(self.root / "tone.wav"), "wb") as w:
            w.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            t = np.arange(48000) / 48000
            w.writeframes(
                np.round(1400 * np.sin(2 * np.pi * 320 * t)).astype("<i2").tobytes()
            )
        self.cfg = {
            "engine": "rig",
            "audio": "tone.wav",
            "format": "square",
            "frames": 60,
            "offset": 0,
            "title": "Demo <test> </script>",
            "cues": [[0, "Start", "Still"], [0.50, "Turn", "Moving"]],
            "layers": [
                {
                    "id": "arm",
                    "media": "arm.png",
                    "rect": [500, 200, 80, 400],
                    "pivot": [540, 200],
                    "angle": [[0, 0], [1, 30]],
                    "opacity": 0.75,
                    "joints": [{"pivot": [540, 400], "angle": 45}],
                },
                {
                    "id": "tip",
                    "media": "tip.png",
                    "rect": [515, 575, 50, 50],
                    "parent": "arm/1",
                    "pivot": [540, 600],
                    "opacity": 0.8,
                },
            ],
        }

    def test_math(self):
        self.assertEqual(track([[0, 1], [1, 17]], 0.25, "smooth"), 3.5)
        self.assertEqual(track([[0, 1], [1, 17]], 0.25, "linear"), 5)
        self.assertEqual(track([[0.5, 1], [1, 17]], 0.15, "linear"), 1)
        self.assertEqual(track([[0.5, 1], [1, 17]], 1.5, "linear"), 17)
        points = np.array([[0.0, k] for k in range(801)])
        blend = weights(
            points, [{"pivot": [0, 200]}, {"pivot": [0, 400]}, {"pivot": [0, 600]}]
        )
        np.testing.assert_allclose(blend.sum(1), 1, atol=1e-6)
        np.testing.assert_allclose(blend[::250], np.eye(4))
        np.testing.assert_allclose(blend[400], [0, 0.5, 0.5, 0])

    def test_attachment(self):
        self.assertEqual(validate(self.cfg, self.root), 3)
        for fmt in SIZES:
            self.cfg["format"] = fmt
            for frame in (0, 1, 29, 30, 59):
                (_, arm, _, _), (_, tip, _, alpha) = list(pose(self.cfg, frame))
                np.testing.assert_allclose(arm[1], tip[0])
                self.assertAlmostEqual(alpha, 0.6)
                pivot = [540, 400, 0, 1]
                np.testing.assert_allclose(arm[0] @ pivot, arm[1] @ pivot)
                pin = guides(self.cfg, frame)[1][2][0]
                np.testing.assert_allclose(
                    pin, (arm[1] @ [540, 600, 0, 1])[:2] / SIZES[fmt], atol=1e-5
                )

    def test_bad_input(self):
        for edits in (
            {"id": "arm"},
            {"parent": "arm/2"},
            {"parent": "tip"},
            {"angle": [[0.4, 1], [0.4, 2]]},
            {"angle": [[0, 1], [2, 0]]},
            {"pitch": float("nan")},
            {"zoom": 5},
            {"opacity": 1.4},
            {"scale": 0},
            {"rect": [1, 1, 0, 2]},
            {"ease": "unknown"},
            {"joints": [{"pivot": [4, 5], "axis": [0, 0]}]},
        ):
            cfg = deepcopy(self.cfg)
            cfg["layers"][1].update(edits)
            with self.subTest(edits=edits), self.assertRaises(ValueError):
                validate(cfg, self.root)
        with self.assertRaises(ValueError):
            window(options(start=0.3, end=0.3), self.cfg)
        (self.root / "arm.png").unlink()
        with self.assertRaises(FileNotFoundError):
            validate(self.cfg, self.root)

    def test_versions(self):
        args = options(tag="a")
        preflight(args, self.root, self.cfg)
        self.assertEqual(args.target.name, "preview-0-60-a.mp4")
        args.target.write_text("approved")
        with self.assertRaises(FileExistsError):
            preflight(args, self.root, self.cfg)
        with self.assertRaises(ValueError):
            preflight(options(tag="../escape"), self.root, self.cfg)
        cfg = deepcopy(self.cfg)
        cfg["audio"] = "preview-0-60-a.mp4"
        with self.assertRaises(ValueError):
            preflight(args, self.root, cfg)
        self.assertEqual(args.target.read_text(), "approved")

    def test_preview(self):
        if not GPU:
            self.skipTest("pass --gpu to exercise OpenGL and FFmpeg")
        (self.root / "edit.json").write_text(json.dumps(self.cfg), encoding="utf8")
        preflight(options(action="validate"), self.root, self.cfg)
        build(self.root, options(start=0.4, end=0.65, tag="joint"))
        page = (self.root / "review-joint.html").read_text(encoding="utf8")
        info = json.loads(page.split("const P=", 1)[1].split(";\n", 1)[0])
        self.assertNotIn("Demo <test>", page)
        self.assertEqual(info["offset"], 24)
        self.assertEqual(info["frames"], 15)
        self.assertEqual(info["cues"], [[0, "Start", "Still"], [6, "Turn", "Moving"]])
        self.assertEqual(info["rig"]["frames"][0], guides(self.cfg, 24))
        with self.assertRaises(FileExistsError):
            build(self.root, options(start=0.3, end=0.6, tag="joint"))
        clip = read_frames(str(self.root / info["video"]))
        meta = next(clip)
        self.assertEqual(meta["size"], (540, 540))
        self.assertEqual(meta["audio_codec"], "aac")
        frames = list(clip)
        self.assertEqual(len(frames), 15)
        for i, raw in enumerate(frames):
            image = np.frombuffer(raw, "u1").reshape(540, 540, 3)
            x, y = np.round(np.array(guides(self.cfg, 24 + i)[1][2][0]) * 540).astype(
                int
            )
            self.assertGreater(int(image[y, x, 2]), int(image[y, x, 0]) + 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gpu", action="store_true")
    GPU = parser.parse_args().gpu
    unittest.main(argv=["test_rig"], verbosity=2)
