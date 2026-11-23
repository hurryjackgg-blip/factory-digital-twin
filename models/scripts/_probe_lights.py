"""Report the 3 light objects (softboxes) that the new GLB does not carry as nodes."""
import bpy
import json
import os

out = {"lights": [], "scene_lights": []}
sc = bpy.context.scene
scene_names = {o.name for o in sc.objects}
for o in bpy.data.objects:
    if o.type != "LIGHT":
        continue
    out["lights"].append({
        "name": o.name,
        "light_type": o.data.type,
        "energy": o.data.energy,
        "hide_render": bool(o.hide_render),
        "hide_viewport": bool(o.hide_viewport),
        "in_scene": o.name in scene_names,
        "parent": o.parent.name if o.parent else None,
    })
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_probe_lights.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
print("WROTE", path)
