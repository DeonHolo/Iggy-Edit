# Compact project record

Update the project's existing notes, or copy the relevant fields to a private project notes file. Keep stable IDs for the actual files. Use one row per change when revising.

```text
Subject and desired result
Current scope and output format
Approved master, previous version and render command
Renderer, frame rate, size and excerpt offset
Source IDs, credits, rights and generated passes
Locked decisions, protected areas and rejected variants

Shot | delivery time / frame | source range | movement and contact | audio cue | check
Change | old version | new version | evidence | status

Last checked version and path
Open issues and next action
```

For Studio, convert seconds to a frame with round(seconds × 60). The start is included, the end excluded. A score offset shifts source audio. A custom scene may also have an internal clock. Keep those separate. A clip reviewed with --video has zero at the start of that clip.

For an offline review save a small notes JSON beside the aligned stems. Omit tracks if there are none. Use increasing times in the project's playback seconds. A partial Studio review selects the cue already active at its first frame.

```json
{
  "title": "Clock study",
  "cues": [
    [0, "Approach", "Watch the axle."],
    [1.5, "Contact", "The first tooth catches on the bell."]
  ],
  "tracks": {"Bell": "audio/bell.mp3"}
}
```

Do not put private source locations or account information in a public example. For a working eight-cue example see Studio/Examples/glory.json.
