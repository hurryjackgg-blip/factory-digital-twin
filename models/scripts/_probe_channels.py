"""Inspect every action's channel-group structure to decide whether the glTF
exporter would need to bake it (see io_scene_gltf2 needs_baking()).

needs_baking() returns True when, within one channel group:
  - interpolation of the first keyframe is not BEZIER/LINEAR/CONSTANT
  - interpolations differ among keyframes
  - keyframe COUNT differs between the 3 channel fcurves
  - keyframe LOCATIONS differ between the 3 channel fcurves
  - the group has <= 1 keyframe
"""
import bpy
import json
import os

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

groups = {}
for act in bpy.data.actions:
    per = {}
    for fc in all_fcurves(act):
        dp = fc.data_path
        idx = fc.array_index
        per.setdefault(dp, {})[idx] = fc
    info = []
    for dp, chans in per.items():
        fcs = [chans[i] for i in sorted(chans)]
        counts = [len(f.keyframe_points) for f in fcs]
        interps = []
        for f in fcs:
            for k in f.keyframe_points:
                interps.append(k.interpolation)
        interp_set = sorted(set(interps))
        # keyframe location signature per fcurve
        locs = [tuple(round(k.co[0], 6) for k in f.keyframe_points) for f in fcs]
        same_count = len(set(counts)) == 1
        same_loc = len(set(locs)) == 1 if same_count else False
        need = (not same_count) or (not same_loc) or (len(set(interps)) > 1) or (counts and counts[0] <= 1)
        info.append({
            "data_path": dp,
            "channels": len(fcs),
            "counts": counts,
            "interp": interp_set,
            "same_count": same_count,
            "same_loc": same_loc,
            "need_bake": bool(need),
        })
    groups[act.name] = {
        "groups": len(info),
        "need_bake_groups": sum(1 for i in info if i["need_bake"]),
        "detail": info,
    }

summary = {k: {"groups": v["groups"], "need_bake_groups": v["need_bake_groups"]} for k, v in groups.items()}
out = {"summary": summary, "detail": groups}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_probe_channels.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
print("WROTE", path)
