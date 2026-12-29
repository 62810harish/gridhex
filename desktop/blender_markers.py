"""Bundled Blender background script. Create a fresh, linked Video Sequencer project."""
import json
import sys
from pathlib import Path
from fractions import Fraction

import bpy

path, spec_path, destination = map(Path,sys.argv[sys.argv.index("--")+1:])
spec = json.loads(spec_path.read_text(encoding="utf8"))
fps = Fraction(spec["fps"])
if destination.exists() or not path.is_file() or not 1 <= fps <= 240:
    raise ValueError("Invalid review scene or input rate")

scene = bpy.context.scene
scene.name = "GridHex Review"
scene.render.fps = round(fps)
scene.render.fps_base = round(fps)/float(fps)
scene.render.resolution_x, scene.render.resolution_y = spec["encoded_size"]
scene.render.resolution_percentage = 100
scene.render.use_sequencer = True
editor = scene.sequence_editor_create()
strips = editor.strips if hasattr(editor,"strips") else editor.sequences
video = strips.new_movie("Original picture", str(path), 2, 1)
if spec["audio_streams"]:
    strips.new_sound("Original sound", str(path), 1, 1)
count = int(video.length if hasattr(video, "length") else video.frame_duration)
if abs(count/float(fps)-spec["seconds"]) > max(.1,2/float(fps)):
    raise ValueError("Frame count differs from the media check")
scene.frame_start, scene.frame_end = 1, count
for frame, label in spec["markers"]:
    scene.timeline_markers.new(label, frame=min(count,frame))
scene.frame_set(min(count,spec["markers"][0][0]) if spec["markers"] else 1)
scene.render.filepath = "//Review-output/"
if not any(area.type=="SEQUENCE_EDITOR" for screen in bpy.data.screens for area in screen.areas):
    raise RuntimeError("Blender is missing the video editing template.")
bpy.ops.wm.save_as_mainfile(filepath=str(destination), relative_remap=False)
# Verify the saved .blend, including the linked input and the marker positions.
bpy.ops.wm.open_mainfile(filepath=str(destination),load_ui=False,use_scripts=False)
reloaded = bpy.context.scene
seq = reloaded.sequence_editor
items = list(seq.strips if hasattr(seq,"strips") else seq.sequences)
expected = sorted((min(count,n),label) for n,label in spec["markers"])
actual = sorted((m.frame,m.name) for m in reloaded.timeline_markers)
if actual != expected or len(items)!=1+int(bool(spec["audio_streams"])):
    raise RuntimeError("Timeline verification failed")
movie = next(s for s in items if s.type=="MOVIE")
if Path(bpy.path.abspath(movie.filepath)).resolve()!=path.resolve():
    raise RuntimeError("The saved scene points at a different source")
print("GRIDHEX_MARKERS "+json.dumps({"frames":count,"markers":actual,"strips":len(items)}))
