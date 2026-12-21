"""Exercise the portable editor and the Python/JavaScript pose contract."""

import base64
import io
import json
import shutil
import subprocess
import tempfile
import unittest
import wave
from copy import deepcopy
from pathlib import Path

import numpy as np
from Engine import editor, rig
from PIL import Image

NODE = shutil.which("node")


def motion(source, data):
    result = subprocess.run(
        [
            NODE,
            "-e",
            "const M=require('./motion.js');const doc=JSON.parse(require('node:fs').readFileSync(0,'utf8'));\n"
            + source,
        ],
        input=json.dumps(data),
        cwd=editor.UI,
        text=True,
        capture_output=True,
    )
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


class EditorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        Image.new("RGBA", (30, 140), "tomato").save(self.folder / "arm.png")
        Image.new("RGBA", (100, 20), "pink").save(self.folder / "bracelet.png")
        with wave.open(str(self.folder / "sound.wav"), "wb") as audio:
            audio.setparams((1, 2, 48000, 0, "NONE", "NONE"))
            audio.writeframes(bytes(48000 * 2 * 2))
        self.cfg = {
            "engine": "rig",
            "format": "vertical",
            "offset": 0.25,
            "frames": 90,
            "audio": "sound.wav",
            "title": "</script> & <test>",
            "camera": {"roll": [[0, 1], [1.5, -15]], "x": -3.5, "zoom": 1.3, "y": 10.3},
            "layers": [
                {
                    "id": "arm",
                    "media": "arm.png",
                    "pivot": [310, 120],
                    "angle": 20,
                    "z": -45,
                    "rect": [280, 120, 90, 420],
                    "pitch": -27,
                    "opacity": 0.75,
                    "joints": [
                        {
                            "pivot": [310, 230],
                            "axis": [1, 3],
                            "feather": 54,
                            "yaw": 23,
                            "angle": [[0, -23], [0.8, 15], [1.5, 0]],
                        },
                        {"pivot": [310, 460], "angle": 15},
                    ],
                },
                {
                    "id": "bracelet",
                    "media": "bracelet.png",
                    "parent": "arm/2",
                    "rect": [270, 451, 100, 20],
                    "ease": "linear",
                    "opacity": 0.46,
                    "x": [[0, -5], [1.5, 30]],
                },
            ],
        }
        (self.folder / "edit.json").write_text(json.dumps(self.cfg), encoding="utf8")
        self.take = self.folder / "pose.json"

    def test_one_file_audio_images_and_escaped_data(self):
        page = editor.build(self.folder, self.cfg, "home").read_text(encoding="utf8")
        data = json.loads(
            page.split('<script type="application/json" id="data">', 1)[1].split(
                "</script>", 1
            )[0]
        )
        self.assertEqual(data["cfg"], self.cfg)
        self.assertEqual(data["size"], list(rig.SIZES["vertical"]))
        self.assertNotIn(str(self.folder.resolve()), page)
        self.assertNotIn("<script src=", page)
        self.assertIsNone(data["film"])
        self.assertEqual(len(data["wave"]), 960)
        self.assertEqual(max(data["wave"]), 0)
        for path, image in data["images"].items():
            with (
                Image.open(io.BytesIO(base64.b64decode(image.split(",")[1]))) as im,
                Image.open(self.folder / path) as src,
            ):
                self.assertEqual(im.tobytes(), src.tobytes())
        with wave.open(
            io.BytesIO(base64.b64decode(data["audio"].split(",")[1])), "rb"
        ) as audio:
            self.assertEqual(audio.getnframes(), 72000)
        with self.assertRaises(FileExistsError):
            editor.build(self.folder, self.cfg, "home")
        with self.assertRaises(ValueError):
            editor.build(self.folder, self.cfg, "../elsewhere")

    def test_single_frame_excerpt(self):
        _, peaks = editor.excerpt(self.folder / "sound.wav", 0, 1 / rig.FPS)
        self.assertEqual(peaks, [0] * 960)

    def test_invalid_takes(self):
        for k, v in (
            ("audio", "surprise.mp3"),
            ("frames", 45),
            ("offset", 4),
            ("format", "square"),
            ("camera", None),
        ):
            self.take.write_text(json.dumps({**self.cfg, k: v}), encoding="utf8")
            with self.assertRaises(ValueError):
                editor.read_project(self.folder, self.take)
        for k, v in (
            ("id", "new-id"),
            ("media", "../other.png"),
            ("angle", [[1, 30], [0, 12]]),
            ("scale", 0),
            ("parent", "arm/2"),
        ):
            cfg = deepcopy(self.cfg)
            cfg["layers"][0][k] = v
            self.take.write_text(json.dumps(cfg), encoding="utf8")
            with self.assertRaises(ValueError):
                editor.read_project(self.folder, self.take)

    @unittest.skipUnless(NODE, "Node.js is optional for testing JavaScript")
    def test_pose_and_inverse(self):
        result = motion(
            """
          const frames=[0,11,27,48,89,90],size=[1080,1920];
          const data=frames.map(f=>M.pose(doc,f,size).map(s=>({
            ...s,recovered:s.pins.map((p,i)=>M.local(s.mats[i],p,size))
          })));
          console.log(JSON.stringify(data));
        """,
            self.cfg,
        )
        for f, layers in zip((0, 11, 27, 48, 89, 90), result):
            for state, (_, mats, pins, alpha) in zip(layers, rig.pose(self.cfg, f)):
                np.testing.assert_allclose(
                    state["mats"], mats[: len(pins)].reshape(-1, 16), atol=1e-8
                )
                np.testing.assert_allclose(state["recovered"], pins, atol=1e-7)
                self.assertAlmostEqual(state["opacity"], alpha)

    @unittest.skipUnless(NODE, "Node.js is optional for testing JavaScript")
    def test_export_and_reload(self):
        take = motion(
            """
          const a=require('node:assert/strict'),next=JSON.parse(JSON.stringify(doc));
          const elbow=next.layers[0].joints[0],bracelet=next.layers[1];
          M.put(elbow,'angle',48,17);M.put(elbow,'angle',48,18);
          M.put(elbow,'angle',51,4);a.equal(elbow.angle.length,4);
          M.remove(elbow,'angle',51);a.equal(M.sample(elbow,'angle',51),-1);
          M.put(bracelet,'yaw',30,12);a.deepEqual(bracelet.yaw,[[0,0],[.5,12]]);
          a.throws(()=>M.check({...next,audio:'changed.mp3'},doc));
          a.throws(()=>M.check({...next,camera:{zoom:0}},doc));
          console.log(JSON.stringify(M.check(next,doc)));
        """,
            self.cfg,
        )
        self.take.write_text(json.dumps(take), encoding="utf8")
        cfg = editor.read_project(self.folder, self.take)
        self.assertEqual(cfg, take)
        self.assertEqual(
            cfg["layers"][0]["joints"][0]["angle"], [[0, -23], [0.8, 18], [1.5, 0]]
        )
        self.assertEqual(editor.read_project(self.folder), self.cfg)


if __name__ == "__main__":
    unittest.main()
