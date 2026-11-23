"""Second read-only probe: which animated objects are actually in the scene,
keyframe distribution, cameras/lights, visibility flags, exporter enums.

Run: blender.exe -b <blend> --python _probe_export_v43_b.py
"""
import bpy
import json
import os

out = {}
sc = bpy.context.scene
scene_objs = set(o.name for o in sc.objects)
out["scene_objects"] = len(scene_objs)
out["total_objects"] = len(bpy.data.objects)

def all_fcurves(act):
    fcs = []
    try:
        fcs.extend(list(act.fcurves))
    except Exception:
        pass
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcs.extend(list(cb.fcurves))
    except Exception:
        pass
    return fcs

# animated objects: in scene? visible? action keyframe span and count
anim = []
for o in bpy.data.objects:
    ad = o.animation_data
    if not ad:
        continue
    if not (ad.action or (ad.nla_tracks and len(ad.nla_tracks))):
        continue
    act = ad.action
    ks = []
    if act:
        for fc in all_fcurves(act):
            for kp in fc.keyframe_points:
                ks.append(float(kp.co[0]))
    anim.append({
        "name": o.name,
        "in_scene": o.name in scene_objs,
        "hide_render": bool(o.hide_render),
        "hide_viewport": bool(o.hide_viewport),
        "action": act.name if act else None,
        "nla_tracks": len(ad.nla_tracks) if ad.nla_tracks else 0,
        "nla_names": [t.name for t in ad.nla_tracks] if ad.nla_tracks else [],
        "kf_count": len(ks),
        "kf_min": min(ks) if ks else None,
        "kf_max": max(ks) if ks else None,
        "kf_max_1900": max([k for k in ks if k <= 1900], default=None),
        "kf_over_1900": sum(1 for k in ks if k > 1900),
    })
anim.sort(key=lambda d: d["name"])
out["animated"] = anim
out["animated_in_scene"] = sum(1 for a in anim if a["in_scene"])

out["cameras"] = [{"name": o.name, "in_scene": o.name in scene_objs,
                   "hide_render": bool(o.hide_render)} for o in bpy.data.objects if o.type == "CAMERA"]
out["lights"] = [{"name": o.name, "type": o.data.type if o.data else None,
                  "in_scene": o.name in scene_objs} for o in bpy.data.objects if o.type == "LIGHT"]
out["scene_camera"] = sc.camera.name if sc.camera else None

# visibility of collections
cols = []
for c in bpy.data.collections:
    cols.append({"name": c.name, "hide_render": bool(c.hide_render),
                 "hide_viewport": bool(c.hide_viewport),
                 "objects": len(c.objects)})
out["collections"] = cols

# hidden mesh objects count
hid = [o.name for o in sc.objects if o.type == "MESH" and o.hide_render]
out["hidden_render_meshes"] = len(hid)
out["hidden_render_sample"] = hid[:20]

# exporter signature
try:
    props = bpy.ops.export_scene.gltf.get_rna_type().properties
    enum_props = {}
    for p in props:
        if p.type == "ENUM":
            enum_props[p.identifier] = [i.identifier for i in p.enum_items]
    out["gltf_enum"] = enum_props
    out["gltf_bool"] = [p.identifier for p in props if p.type == "BOOLEAN"]
    out["gltf_str"] = [p.identifier for p in props if p.type == "STRING"]
except Exception as e:
    out["gltf_enum_error"] = repr(e)

# selection state (exporter may use use_selection)
out["selected"] = [o.name for o in bpy.context.selected_objects][:20]
out["selected_count"] = len(bpy.context.selected_objects)

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_probe_export_v43_b.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
print("WROTE", path)
