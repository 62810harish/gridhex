# Local diagnostics

These commands assume the skill directory as the working directory. Prefer absolute paths for other locations. The scripts use the standard Python library. The media tool also needs FFprobe and FFmpeg, and the scene tool runs in Blender's embedded Python.

## Rendered media

```text
python scripts/check_export.py "path/to/export.mp4" --ratio 9:16 --seconds 44 --audio --full
```

Replace or omit the example constraints as appropriate. The default time tolerance is 0.15 s. Use --tolerance for a custom tolerance. Exit 2 means a constraint or an argument failed. Read the output for the reason. Full mode decodes all picture and sound streams, then measures the first audio stream with FFmpeg loudnorm. It never writes to the media. Stream lengths cannot prove dialogue or lip sync. Review the opening, ending and suspected problem at playback speed when possible.

## Blender contact check

Use a known local Blender executable. Use the full path if Blender is not on PATH. Use a trusted scene. The diagnostic disables automatic scripts, which can omit driver-dependent motion. Check the log before accepting a result.

```text
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/contact_check.py -- --demo
blender --background --factory-startup --disable-autoexec scene.blend --python-exit-code 1 --python scripts/contact_check.py -- --inventory
blender --background --factory-startup --disable-autoexec scene.blend --python-exit-code 1 --python scripts/contact_check.py -- --pair "Hand.L" "Card" --start 42 --end 61 --step 1
```

Use exact mesh names from inventory. Repeat --pair for additional mesh pairs. Start and end are inclusive. For long shots narrow the frame range using the timecode first. Find the JSON line prefixed GRIDHEX_REPORT. Each result pairs the frame with the number of intersecting triangle pairs. A hit is a review candidate. Touching faces and intended contacts may also produce hits. This test does not detect self-intersection of a single mesh, full enclosure, tiny gaps, motion blur or collisions between samples. It cannot establish how far a surface penetrates. Check a side view and the camera view before changing an animation.

For a planted foot compare world-space contact points during the planted interval. For a head/neck seam inspect joint pivots, skin weights and the collar silhouette. A character built from a single skinned mesh needs rig and pose inspection beyond the pair diagnostic.
