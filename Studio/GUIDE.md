# Iggy Edit field guide

Work from the folder containing `Studio`. Use Python 3.11 or newer in an environment with NumPy, SciPy, Pillow and imageio-ffmpeg. Add ModernGL and glcontext for Rig. The Windows shortcut `Studio\iggy.cmd` uses a local environment or the `IGGY_PYTHON` override in place of `python Studio/editkit.py`.

## Pick the shortest route

| Goal | Command or source |
| --- | --- |
| Study an existing film | `python Studio/editkit.py review study --video cut.mp4 --notes Studio/Examples/glory.json` for the matching Glory edit. Omit notes for an unmarked clip. |
| Inspect a reference | `python Studio/editkit.py reference night --video ref.mp4 --length 15` |
| Cut footage to a soundtrack | `python Studio/editkit.py new night --audio score.wav --offset 32 --length 15 --media a.mov b.png --style punch` |
| Animate layered art | `python Studio/editkit.py new puppet --engine rig --audio score.wav --length 6 --media back.png body.png hand.png` |
| Learn a working rig | `python Studio/editkit.py demo solstice` then review it as below |
| Pose an existing Rig shot | `python Studio/editkit.py editor solstice` then open `Studio/Projects/solstice/editor.html` |
| Revise an existing custom production | Use its own entry point and review its MP4. Keep the approved master separate. |

Projects live under `Studio/Projects/NAME`. Use a fresh name containing letters, numbers, hyphens or underscores. A folder containing only `reference` can be reused by `new`. Inputs may be absolute or relative to the project in edit.json. Imported files are referenced in place. Move the originals and project together, preserving their relative locations. Paths on different Windows drives remain absolute.

The reference command writes a board, notes and motion.csv with possible cuts, sampling eight times per second. Check flashes and pans by eye. Audio may come from video. Select 1 to 180 seconds. The selected track replaces clip sound. Use a prepared mix for dialogue or effects. Inspect the estimated beat grid. For fixed tempo use `--bpm 120 --first 0.2` with first in seconds from the excerpt start.

## Inspect a change

```sh
python Studio/editkit.py validate solstice
python Studio/editkit.py board solstice --tag layout01
python Studio/editkit.py review solstice --start 1 --end 3 --tag detail01
python Studio/editkit.py preview solstice --start 1 --end 3 --tag motion01
python Studio/editkit.py final solstice --tag master01
```

The project frame rate is 60 fps. Times are seconds from the cut. The start frame is included and the end frame is excluded. The range above covers frames 60 through 179. A review generates a preview and an HTML page. Omit the preview command unless you need a separate MP4. Open the page in a browser and keep its linked files in place. A `--video` review reads a complete existing file, with time zero at that file's first frame. It does not re-encode the film.

Preview is half size. Final uses vertical 1080 × 1920, square 1080 × 1080 or landscape 1920 × 1080, selected by `--format` on creation. Filenames include the frame range. For example, `preview-60-180-detail01.mp4` goes with `review-detail01.html`. Tags reject existing versions. Untagged paths are replaceable. Keep versioned copies of edit.json and approved assets as well as exports.

## Direct a Studio cut

Edit the `shots` array in edit.json. Start at zero and keep shot times increasing. A single imported video advances with the timeline. Multiple clips start at zero by default. Set each in point and check the last required frame. Initial cuts use every two, four or eight estimated beats for punch, clean or cinema.

```json
{
  "at": 0,
  "media": "street.mp4",
  "in": 2.1,
  "speed": 0.85,
  "fit": "cover",
  "layers": [{"media":"sign.png","zoom":0.42,"pan":[0,0.2],"travel":[0,-0.1]}],
  "text": "AFTER HOURS",
  "size": 0.12,
  "y": 0.33,
  "effect": "mono",
  "transition": "cut"
}
```

Pan and travel use fractions of canvas width and height relative to center. Cover crops edges, contain fits the whole picture. Set pulse and drift to zero for locked footage. Set palette to three hex colors for background, type and accent. Effects include none, mono and flash. Use cut, fade, wipe or push on the incoming shot. Duration defaults to 0.14 seconds and transitions hold the outgoing last frame.

Omit media and pass `--title "Your words"` for graphics. Use `--font` with a font name or file for a specific typeface. The default is Pillow's built-in face. Captions use `[[0.3,1.5,"late train"]]`. A new Studio timeline can pick up `Studio/Brand/signature.png` if supplied. Set watermark to null to disable, or set it to an object with a path, opacity, scale, left and top. Check clearance at the delivery crop.

## Pose a character in the browser

Think of an arm as a paper cutout. The shoulder pin holds the arm to the body. The elbow pin lets the lower arm turn. The wrist follows the elbow. You pick a few poses, and the computer fills in the movement between them.

Build an editor for any Rig project with `python Studio/editkit.py editor NAME`. Use `--video path/to/cut.mp4` to embed a playback reference. The saved HTML includes copies of the artwork, audio, optional clip and project data, including any source paths. Share only a checked version with portable asset names. Keep the original media for full-quality MP4 rendering.

1. **Pins** edits the skeleton for the entire shot. Place the root at the attachment point. Add a joint on the elbow, point the blue handle toward the hand and adjust bend width for the overlap. Add the wrist after the elbow. Remove downstream attachments before removing a joint.
2. **Pose** changes the drawing at the current time. Scrub, drag the amber handle around the pin, then move in time and repeat. **Move** translates the entire layer. The Camera layer changes framing. The toolbar zoom affects only your view. Use Shift and drag to pan.
3. **Play** checks the motion against sound. Press A for **All pins**, G for guides, K to add or remove a key, B to compare with the opening project, or Ctrl Z to undo. Drag a diamond to change timing. Click an inspector property to show its track. Easing applies to all channels on that joint or layer. A closing key at the exact duration defines the loop boundary. Playback renders the preceding frames.
4. **Save a playable copy** keeps the editable HTML. **Download project** exports JSON for this same project. Eye icons, solo, guides and workspace zoom are preview controls. The renderer uses the saved transforms and opacity. Open a saved JSON from **Save** to continue working on it.

For example, put a downloaded `solstice.json` in the repository root, then run these commands from that folder.

```sh
python Studio/editkit.py validate solstice --take solstice.json
python Studio/editkit.py review solstice --take solstice.json --tag timing01
python Studio/editkit.py final solstice --take solstice.json --tag motion01
```

The take needs the same ordered layer IDs, media references, audio, offset, dimensions and duration as the base project. Use `--take` with editor, board, preview, review or final to select that version. Use a fresh tag for new output. The browser uses WebGL 2 with a coarser Canvas fallback. Inspect the Python render for final edge quality, tight bends and playback timing.

## Direct a Rig shot

Start from aligned transparent stills in back-to-front order. New fits each image to the canvas. For tightly cropped pieces, replace rect with the image's position and size in the original composition. Add motion by editing `layers` and `camera`. A newly imported rig stays still until it has keys. This fragment shows a two-second arm motion within a longer project.

```json
{
  "camera": {"zoom":[[0,1],[2,1.04]]},
  "layers": [
    {"id":"sky","media":"back.png","z":-360},
    {"id":"arm","media":"arm.png","rect":[460,500,160,500],
     "pivot":[540,520],"angle":[[0,0],[1,-12],[2,0]],
     "joints":[{"pivot":[540,740],"axis":[0,1],"feather":70,
                "angle":[[0,0],[1,34],[2,0]]}]},
    {"id":"grip","media":"hand.png","rect":[486,925,108,155],
     "pivot":[540,945],"parent":"arm/1"}
  ]
}
```

- Canvas units are full-resolution pixels even for previews. Origin is top left, positive y points down. Rect means left, top, width, height. Pivot is in the same rest canvas, defaulting to the rectangle center. Angles are clockwise degrees in the picture plane.
- Use a number or increasing `[[seconds,value],...]` for x, y, z, angle, pitch, yaw, scale and opacity. Outside the keyed range the nearest value holds. Each node uses smooth easing by default. Use `"ease":"linear"` for constant rotation. Scale and zoom must stay positive, opacity between 0 and 1.
- Parent by an earlier layer's ID for rigid attachment, or append `/1`, `/2` or `/3` for its respective hinge. A child inherits transforms and opacity. Register all parts at rest before adding keys. A joint bends the portion along its axis beyond the pivot. Feather is the blend width in pixels. Use [1,0] for a rightward limb, [0,1] for downward. Put up to three hinges in root-to-tip order. A rigid child should attach past the feather band.
- Camera controls are x, y, zoom and roll. Positive z brings a layer closer. Depth changes perspective while array order controls overlap. Leave extra artwork outside the crop. The renderer cannot fill holes hidden in your source. Custom lighting, masks, character turns and scene-specific effects need prepared art or project code.
- The Rig board samples eight frames. A Rig review bakes the guides from the same poses as the renderer. White marks the pivot, amber shows joints and blue connects transformed corners. This outline does not follow every bent pixel. Scrub through the extremes with guides off as well.

## Review, sound and loops

Supply `--notes notes.json` for named cues and solo tracks. A project may instead store `title` and `cues` in edit.json. The first two items below refer to the cut's playback clock. Tracks are paths relative to the notes file and start at the cut's zero, including any initial silence.

```json
{
  "title": "Gear study",
  "cues": [[0,"Wind-up","Follow the wrist."],[1.5,"Catch","Listen for the gear."]],
  "tracks": {"Gears":"audio/gears.mp3","Room":"audio/room.mp3"}
}
```

Use space to play or pause, arrows to step, cue rows to jump, Loop shot to repeat a chapter and Loop seam to review the end into the beginning. A partial review loops the boundaries of that excerpt. Browser seeking is intended for constant-frame-rate clips. Use a decoded file check when frame accuracy is critical. Solo playback is approximate. Deliver the final mix as an encoded track.

## Verify and hand off

Validation checks source availability, timing and audio length, plus clip availability or joint references and GL context. Check the board at delivery scale and inspect motion and sound together. MP4 export counts decoded frames and checks for decodable audio. Finals also report common container markers. For a custom master run `python Studio/Engine/export_check.py "master.mp4"`. A container scan does not establish provenance or predict platform labels. Keep credits, sources, AI layer records and disclosures.

For a separate delivery copy use `python Studio/Engine/export_check.py master.mp4 --copy delivery.mp4 --credit "artist=Your name"`. This preserves video and audio packets while omitting source metadata, chapters, attached images and separate subtitles. Preserve the original, include required notices and verify captions.

Copy `Studio/Publishing/template.json` to the project as release.json. Supply a repository-relative video path, copy, tags, credits and rights notes. Run `python Studio/publish.py night` to regenerate drafts.md. Metrics.csv is preserved. Verify public URLs, handles and permissions before setting the matching flags. No command posts to a platform.

## Tests and troubleshooting

- `python Studio/test_engine.py` builds footage, a signature and audio in a temporary folder and checks all formats plus local drafts.
- `python Studio/test_rig.py` checks pose math and guards. Add `--gpu` to compare rendered pixels with attachment positions through an encoded clip.
- `python Studio/test_editor.py` checks standalone packaging and saved versions. With Node.js installed it also compares JavaScript poses with the Python renderer and checks the inverse transform used by pin dragging.
- `python Studio/sync_skill.py` compares the skill to the installed copy. Exit 1 lists differences. Add `--install` to back up and copy changes, or `--skills-dir PATH` to test in another location.
- For unavailable GL, check the driver, GPU requirements and support for an OpenGL 3.3 context. A headless machine with EGL can try `IGGY_GL_BACKEND=egl`. The Studio route and existing-video reviews work without ModernGL.
- If the review cannot play, check that the linked files are still in place and the browser can play the codec. Rebuild the page after moving files to a different drive. If validation reports a short clip, adjust its in point, playback speed or next cut. If a render failed, preserve the last confirmed export and choose a new tag.

