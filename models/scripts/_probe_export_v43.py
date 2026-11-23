"""Read-only probe of the v43 blend: scene inventory, actions, custom props.

Writes JSON next to this script so the bridge/console output cannot truncate it.
Run headless:
  blender.exe -b <blend> --python _probe_export_v43.py
"""
import bpy
import json
import os
import sys

def tri_count(o):
    try:
        me = o.data
        me.calc_loop_triangles()
        return len(me.loop_triangles)
    except Exception:
        return 0

def fcurve_count(act):
    n = 0
    try:
        for fc in act.fcurves:
            n += 1
    except Exception:
        pass
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    n += len(cb.fcurves)
    except Exception:
        pass
    return n

def act_range(act):
    lo = None
    hi = None
    def scan(fcs):
        nonlocal lo, hi
        for fc in fcs:
            for kp in fc.keyframe_points:
                x = kp.co[0]
                lo = x if lo is None else min(lo, x)
                hi = x if hi is None else max(hi, x)
    try:
        scan(act.fcurves)
    except Exception:
        pass
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    scan(cb.fcurves)
    except Exception:
        pass
    return [lo, hi]

out = {}
sc = bpy.context.scene
out["blender"] = bpy.app.version_string
out["filepath"] = bpy.data.filepath
out["scene"] = sc.name
out["fps"] = sc.render.fps
out["frame_start"] = sc.frame_start
out["frame_end"] = sc.frame_end
out["engine"] = sc.render.engine
out["unit_scale"] = sc.unit_settings.scale_length
out["collections"] = len(bpy.data.collections)
out["objects"] = len(bpy.data.objects)
out["meshes"] = len(bpy.data.meshes)
out["materials"] = len(bpy.data.materials)
out["images"] = len(bpy.data.images)
out["actions"] = len(bpy.data.actions)

types = {}
for o in bpy.data.objects:
    types[o.type] = types.get(o.type, 0) + 1
out["object_types"] = types

tris = 0
mesh_objs = 0
for o in bpy.data.objects:
    if o.type == "MESH":
        mesh_objs += 1
        tris += tri_count(o)
out["mesh_objects"] = mesh_objs
out["triangles"] = tris

# actions
acts = []
for a in bpy.data.actions:
    lo, hi = act_range(a)
    acts.append({
        "name": a.name,
        "fcurves": fcurve_count(a),
        "users": a.users,
        "fake_user": bool(getattr(a, "use_fake_user", False)),
        "range": [lo, hi],
    })
acts.sort(key=lambda d: d["name"])
out["action_detail"] = acts

# objects that actually have animation_data
anim_objs = []
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and (ad.action or (ad.nla_tracks and len(ad.nla_tracks))):
        anim_objs.append({
            "name": o.name,
            "type": o.type,
            "action": ad.action.name if ad.action else None,
            "nla": len(ad.nla_tracks) if ad.nla_tracks else 0,
        })
out["animated_objects"] = anim_objs
out["animated_count"] = len(anim_objs)

# shape keys / morphtargets
sk = [o.name for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys]
out["shape_key_objects"] = sk

# custom props that look like deviceCode / deviceType
props = []
for o in bpy.data.objects:
    keys = [k for k in o.keys() if k in ("deviceCode", "deviceType") or k.startswith("deviceCode")]
    if keys:
        props.append({"name": o.name, "props": {k: str(o[k]) for k in keys}})
out["deviceCode_objects"] = props[:50]
out["deviceCode_count"] = len(props)

# root empties (no parent) sample
roots = [o.name for o in bpy.data.objects if o.parent is None]
out["root_count"] = len(roots)
out["root_sample"] = roots[:40]

# collections tree (name, object count, linked to scene)
colinfo = []
try:
    linked_names = {x.name for x in sc.collection.children_recursive}
except Exception:
    linked_names = set()

def walk(c, depth):
    colinfo.append({"name": c.name, "depth": depth, "objects": len(c.objects),
                    "linked": c.name in linked_names or depth == 0})
    for ch in getattr(c, "children", []):
        walk(ch, depth + 1)
walk(sc.collection, 0)
out["collection_tree"] = colinfo

# armature info
out["armatures"] = [{"name": a.name, "bones": len(a.data.bones)} for a in bpy.data.objects if a.type == "ARMATURE"]

# extras-relevant: object count that would be exported (rough: all objects in scene collection)
out["scene_all_objects"] = len(sc.objects)

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_probe_export_v43.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
print("WROTE", path)
