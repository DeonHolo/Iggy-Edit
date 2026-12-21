# Iggy Edit

Pose a character in your browser, line up the movement with sound and render the finished shot in Python. Iggy Edit includes a visual 2.5D editor, a GPU renderer, a clip editor and an optional agent skill.

## Try Glory

![Shadowspawn roars with the four arm chains, fingertip guides, torso, legs and tail visible](Glory-Rig.gif)

**[Get the offline editor](Glory.html)** · [Full rig demo with sound](Glory-Rig.mp4) · [Shadowspawn solo](Glory-Shadowspawn.mp4) · [Original film](Glory.mp4) · [Desktop and phone layouts](Glory.jpg)

Download `Glory.html` using GitHub’s download button, then open the saved file in your browser. The artwork, preview audio and a smaller playback copy of the film are inside. No account or installation is needed once you have the file.

1. Start at the left elbow. Scrub to a new time, then drag the amber handle in a circle. A diamond marks your new pose.
2. Select **All pins** and press **Play**. Move a diamond along the timeline to adjust the timing. **Compare** shows the opening motion.
3. Select **Save** and **Save a playable copy** to keep a new editable HTML file. **Download project** gives you the JSON used by the Python renderer.

The breakdown shows the original film’s movements in a compact playback layout. The editable study uses ten layers from the same production, with a new 3.5-second rig and the sound from 12.00 to 15.50. **Watch film** opens the complete reference. Editing the study leaves the film intact.

## Try Solstice

![Eight frames from the six-second Solstice clockwork animation](Solstice.jpg)

**Start without installing anything.** Download [Solstice.html](Solstice.html) and open the saved file in a current browser with H.264 playback. The offline demo includes its own animation, sound and joint guides. Select **silk** under Guides to follow the hanging ribbon, or **Loop seam** to see how the motion repeats. GitHub's file view shows the source.

[Read the Glory shot breakdown](Studio/Examples/Glory.md) · [Direct your own edit](Studio/GUIDE.md) · [Read the agent skill](Studio/skill/iggy-edit/SKILL.md)

## How it works

Imagine a stack of painted cutouts with little pins at the joints. The project file tells each piece where to sit and when to move. Python works out the pose at each instant. The renderer draws the picture. FFmpeg puts the pictures and the sound into one MP4. The optional agent skill describes how to plan a shot and catch problems like a sliding wrist.

| Choose | For | Runs on |
| --- | --- | --- |
| Studio | Clips, stills, captions, beat estimates, transitions and type | CPU with Pillow, NumPy and SciPy |
| Rig | Transparent layers, parented props, weighted bends, perspective and parallax | ModernGL with GLSL and OpenGL 3.3 |
| Editor | Place pins, pose limbs, adjust the camera, scrub audio and retime keyframes | Offline HTML with WebGL 2 and a simpler Canvas fallback |
| Review | An existing film, or a rendered preview with guides and optional solo audio | Local browser |

Studio and Rig produce 60 fps H.264/AAC video via FFmpeg. Rig draws the frames on the graphics card. The supplied encoder uses CPU x264. An existing film can be reviewed at its own frame rate. The skill is optional. You can run the commands directly without an agent, a model or an online service.

## Run the example

Use Python 3.11 or newer. From the repository root, create an environment and activate it. Choose the activation line for your shell.

```sh
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS or Linux
source .venv/bin/activate
```

Install the dependencies for rendering.

```sh
python -m pip install -r requirements-gpu.txt
```

### Render your Glory pose

Save the JSON as `glory-roar.json` in the repository root. Run the first command once to create a working copy of the example.

```sh
python Studio/editkit.py glory glory-roar
python Studio/editkit.py validate glory-roar --take glory-roar.json
python Studio/editkit.py final glory-roar --take glory-roar.json --tag pose01
```

The MP4 appears in `Studio/Projects/glory-roar/`. Use a new tag for each version. Omit `--take glory-roar.json` to render the example as supplied.

### Animate the clockwork

The demo command creates all eleven image layers and the chimes locally.

```sh
python Studio/editkit.py demo solstice
python Studio/editkit.py validate solstice
python Studio/editkit.py editor solstice
python Studio/editkit.py board solstice
python Studio/editkit.py review solstice
```

Open `Studio/Projects/solstice/editor.html` to pose the ribbon. For the rendered review, open `review.html` in the same folder and keep the preview MP4 beside it. To render a saved edit, add `--take solstice.json` to either command below.

```sh
python Studio/editkit.py review solstice --start 1 --end 3 --tag swing02
python Studio/editkit.py final solstice --tag v1
```

## Use clips or type on the CPU

The smaller installation works without ModernGL. Supply local media that you have permission to use. The selected audio replaces any clip sound.

```sh
python -m pip install -r requirements.txt
python Studio/editkit.py new night --audio "song.wav" --length 10 --media "street.mp4" "sign.png"
python Studio/editkit.py validate night
python Studio/editkit.py review night --tag cut01
```

For type alone, omit `--media` and use `--title "AFTER HOURS"`. Use [the guide](Studio/GUIDE.md) for shot timing, rigs, review notes, troubleshooting and tests.

## Agent integration

Read the [skill](Studio/skill/iggy-edit/SKILL.md) before installing it. From the repository root run `python Studio/sync_skill.py` to compare the files, then `python Studio/sync_skill.py --install` if desired. It uses the skills directory under CODEX_HOME or your home .codex folder and backs up changed files. The skill contains a Gemini-only preference for optional image edits. The toolkit makes no Gemini calls.

## Scope and rights

The Rig route needs separated still images and author-defined pivots. It supports up to three nested bends per layer, draws in list order and leaves artistic decisions to the editor. It cannot infer a hidden side of a character from one image. The Glory example describes a bespoke production.

Keep media credits and disclosures with the work. [Glory production notes](Studio/Examples/Glory.md) identify the artwork sources and workflow. The embedded Public Sans font includes its [OFL notice](Studio/Engine/Editor/OFL.txt). No model weights or executables are bundled. The repository owner has not selected a code license.
