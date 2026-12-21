# Checks, handoff and release

## Identify the build

Use `python Studio/editkit.py` from the folder containing Studio, or `Studio\iggy.cmd` on Windows. Read the project's own build instructions. If it has no edit.json, an older schema, a dedicated scene script or custom shaders, keep its own timing and renderer. Use the shared player on the existing MP4. Do not create a blank timeline over a working project.

```text
python Studio/editkit.py validate night
python Studio/editkit.py board night --tag layout01
python Studio/editkit.py review night --start 4 --end 7 --tag move01
python Studio/editkit.py review study --video cut.mp4 --notes notes.json --tag listen01
python Studio/editkit.py final night --tag approved01
```

Use only the stages that apply. A review without --video renders a preview. A review with --video references the supplied local clip. Keep media with the HTML. For a legacy project, preserve its original renderer even if a route with a similar name exists. Check the project notes for a different clock from the delivery timeline.

## Inspect and report

- Before a costly run, check paths, fonts, source durations, audio offset, frame rate, canvas, output range and any GPU requirement. Resolve bad inputs before exporting. Keep generated files separate. Use unique tags because untagged results are replaceable.
- Inspect the board, then watch changed seconds with handles and sound. Frame-step for contact, seam, framing and layer drift. For a motion problem compare a camera-locked version and the actual camera. Revisit adjacent shots for continuity. Check the title, captions, crop, signature and sound on the actual delivery file.
- Verify exact dimensions, frame count, audio stream and duration. Studio finals decode the file and check common container markers. For an existing custom export run `python Studio/Engine/export_check.py master.mp4` separately. A container check cannot verify authorship, AI use, pixel marks or platform labels. Preserve originals, attribution, provenance and required disclosures. See Studio/GUIDE.md for separate delivery copies.
- Hand back one clearly identified main link, a short comparison if useful and what remains unverified. Record the exact command, versions, sources and any special environment flags. For render time questions separate art creation, editing, rendering and encoding. Measure a representative excerpt before estimating a longer run.

## Private projects and online sharing

- Keep the production workspace private. For a repository build an allowlist of reusable source, skill instructions, tests, documentation and explicitly selected example assets. Exclude credentials, personal paths, unrelated downloads, weights, virtual environments, release drafts, caches and unrelated history. Inspect media and paths embedded inside HTML as well as the actual tree and archive. Run the documented quick start in a clean directory.
- Check rights to code and samples separately. Record third-party licenses and required notices. Leave the license choice to the owner. A public repository exposes its contents. Do not create a remote, push, upload an asset or post publicly merely because a user asks if sharing is possible.
- For a platform draft, copy Studio/Publishing/template.json to the project as release.json and run `python Studio/publish.py night`. Write for the actual platform and audience. Keep Iggy's own captions informal, without emoji or canned slogans. Verify music, art, disclosures, URL accessibility and link status. Keep publishing and account actions separate until authorized.
- Log supplied metrics at comparable ages within a platform. Leave unavailable numbers blank. Never infer earnings from views.
