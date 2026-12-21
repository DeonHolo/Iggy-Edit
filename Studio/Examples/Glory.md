# Glory · how a 20-second edit works

A gate opens. Two footfalls disturb the arena floor. The creature rises and roars. A spectator's fist carries the final shot back to the guard's hand.

The original film uses custom Python scene code, ModernGL meshes, GLSL passes and a layered sound mix. The reusable Rig renderer covers joints, depth, camera motion and frame review. Rebuilding the entire film also takes the original scene code, timing and recordings.

## See the rig in motion

[Full film](../../Glory.mp4) · [Full rig demo with sound](../../Glory-Rig.mp4) · [Shadowspawn solo](../../Glory-Shadowspawn.mp4) · [Looping GIF](../../Glory-Rig.gif) · [Offline editor](../../Glory.html)

The 20-second breakdown follows the guard’s grip, the bouncing stones, the tail, the creature and the cheering crowd. The amber curve tracks the selected control. The blue waveform comes from the film’s soundtrack. The 8.8-second solo follows the crouch, inhale and roar with the foreground wolves switched off. Watch how the elbow rotates relative to the shoulder. Both videos use a playback layout built for the demonstration.

The [editable study](GloryRig/edit.json) uses ten separated passes from the roar and a shorter set of keyframes. Try **Upper left arm**, **Elbow** and **All pins**. Scrub to frame 72, turn the amber handle, and play it back. The full production has additional facial movement, finger controls, particles and lighting.


| Time | What the audience sees | How the edit sells the action |
| --- | --- | --- |
| 0.00 | A guard hauls a chain | The hand, grip and pull move together. A low gear bed gains speed. The catch ends the movement. |
| 2.78 | Stones jump twice | Independently animated painted chips react to each footfall. The floor stays still. |
| 4.77 | A tail drags across the frame | The tip touches the ground throughout the sweep. The tight shadow follows the point. The broader cast shadow follows the light direction. |
| 6.82 | The creature takes weight | The planted claws hold while the shoulders move. Short clicks emerge through a low growl. |
| 9.47 | The framing tightens | An inhale begins in the preceding shot. The head continues rising through the cut. |
| 12.00 | The roar peaks | The jaw follows two bursts. Smaller soft-tissue motion settles after the loudest sound. |
| 16.00 | The crowd answers | A separate distant pose keeps the subject legible against a moving audience. A two-beat chant sits inside less synchronized cheering. |
| 18.25 | One hand becomes another | A spectator's raised fist grows to match the position and scale of the opening grip. The sound of the next pull begins before the picture wraps. |

## Try the review workflow

The [chapter file](glory.json) contains the eight cues in seconds from the start of playback. If you have an authorized copy of the matching 20-second cut, run this from the repository root.

```sh
python Studio/editkit.py review glory-study --video "Glory.mp4" --notes Studio/Examples/glory.json --tag study01
```

Open `Studio/Projects/glory-study/review-study01.html` on the same computer. Use **Loop seam** to inspect the last and first 1.6 seconds. The player references the supplied local video. To study your own film, copy the cue file, change the times and descriptions and pass your own paths. The packaged Solstice example includes its own video and guides.

The source project credits Zetil's [Glory!](https://x.com/Zetil_00/status/2114693875688202354/photo/1) and [Lost from Light](https://x.com/Zetil_00/status/2100496606583808099/photo/1). Production also involved masking, Gemini image edits, custom animation, recorded sound and synthesized voices. The original layered project and separate sound stems stay with the production.
