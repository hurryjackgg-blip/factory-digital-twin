"""Measure how expensive one scene frame evaluation is (this is what the glTF
exporter pays per sampled frame when it has to bake an action)."""
import bpy
import json
import os
import time

sc = bpy.context.scene
out = {}

# warm up depsgraph
bpy.context.view_layer.update()

def time_frames(n, start=1):
    t0 = time.time()
    for f in range(start, start + n):
        sc.frame_set(f)
    return round(time.time() - t0, 2)

out["objects_in_scene"] = len(sc.objects)
out["objects_animated"] = sum(
    1 for o in sc.objects
    if o.animation_data and (o.animation_data.action or (o.animation_data.nla_tracks and len(o.animation_data.nla_tracks)))
)

out["t_20_frames_normal"] = time_frames(20)
out["t_20_frames_repeat"] = time_frames(20, 500)

# same but with every object hidden in viewport (hidden objects are skipped by depsgraph)
saved = {}
for o in sc.objects:
    saved[o.name] = o.hide_viewport
for o in sc.objects:
    if not (o.animation_data and o.animation_data.action):
        o.hide_viewport = True
bpy.context.view_layer.update()
out["t_20_frames_geometry_hidden"] = time_frames(20)
for o in sc.objects:
    o.hide_viewport = saved.get(o.name, False)
bpy.context.view_layer.update()
out["restored"] = True

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_probe_framecost.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
print("WROTE", path, json.dumps(out))
