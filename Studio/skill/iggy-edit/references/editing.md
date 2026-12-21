# Editing and continuity

## Find the right material

- For a new cut, identify the soundtrack and exact excerpt. Check source resolution, orientation, frame rate, duration, audio and which files are originals, intermediates and exports. Quote paths with spaces. Work from the highest useful source. A wider canvas does not restore missing detail.
- For revisions, inspect the current project, latest notes and previous render before changing anything. Save a baseline and use one change per comparison when practical. If a user points at a UI screenshot, match the actual artwork, direction of movement and neighboring frames. Player timestamps can be rounded.
- Keep proprietary media and private notes in the project. Record source, creator, clearance, modifications and what may leave the machine. Use the supplied preferences before asking questions.

## Time the edit

Run `python Studio/editkit.py reference study --video ref.mp4 --length 15` for a local reference. The board and change estimates sample eight times per second. Confirm flashes, zooms, repeated frames and uncertain cuts in the clip. Note shot lengths, camera direction, motion, typography, sound and the reason each cut works. Adapt those ideas to the new source.

Identify what the eye follows before and after each cut. Match screen position or direction intentionally. A close-up can continue an action that started wide. Hold until the new pose reads, then move the camera. For an object crossing the frame, check the leading and trailing edge and allow a clean entry and exit.

The `studio` route uses the selected audio instead of the clips' sound. If dialogue, impacts or room tone matter, build an aligned mix first. Choose shot timings by ear. The estimated grid and bass envelope are starting points. Confirm the pickup, main arrival and following vocal in the review. Use `--bpm` and `--first` for a known tempo, or adjust individual shot times for drift.

- **Footage**. Set in points, speed and the intended crop. Check the last required source frame, including holds. A single source video advances automatically across cuts. Multiple sources default to their beginning. For steady framing set pulse and drift to zero. Check eye lines, subject motion and headroom.
- **Stills**. Choose one focus per shot. Use a locked frame when the subject already moves. Keep zooms within native detail. A shot's transition holds the outgoing last frame. Use a separate composite when both sides must keep moving.
- **Type**. Verify font licensing, glyph coverage, line breaks, contrast and reading time. Match reveals to words heard. Protect the subject and allow room for the target platform's controls. Check tight letters at phone size. Supply a font file for exact design or complex glyphs.
- **Mixed edits**. Render the specialist insert with handles at matching dimensions and frame rate. Place the resulting video in a Studio shot. Keep a separate full mix with the insert's sounds on the same timebase. Save the source path, range and offset so a replacement drops back in cleanly.

Use the guide for fields and commands. Use the sound reference when moving a cue and the checks reference before delivery.
