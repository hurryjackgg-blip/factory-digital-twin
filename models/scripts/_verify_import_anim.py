"""Round-trip check: import the exported GLB into an empty scene and verify that
the animation actually moves objects. Also dumps raw CUBICSPLINE sampler data
(in/out tangents) so a zero-tangent conversion is visible immediately."""
import bpy
import json
import math
import os
import struct

GLB = r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf\完整厂房_连续工艺联动1_机械臂取放_全流程_v43.glb"
PROBE_ANIMS = ["ARM_A_RIG_YAW.003", "Flow_horizontal_return_1动作.001", "PART_009-R10C05_全流程"]

# ------------------------------------------------------------------ raw glb data
with open(GLB, "rb") as fh:
    struct.unpack("<4sII", fh.read(12))
    clen, _ = struct.unpack("<II", fh.read(8))
    gltf = json.loads(fh.read(clen).decode("utf-8"))
    bin_len, bin_type = struct.unpack("<II", fh.read(8))
    BIN = fh.read(bin_len)

acc = gltf["accessors"]
bvs = gltf["bufferViews"]


def read_accessor(idx):
    a = acc[idx]
    bv = bvs[a["bufferView"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    comp = {5126: ("f", 4), 5125: ("I", 4), 5123: ("H", 2)}[a["componentType"]]
    ncomp = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
    count = a["count"]
    vals = struct.unpack_from("<" + comp[0] * ncomp * count, BIN, off)
    if ncomp == 1:
        return list(vals)
    return [list(vals[i * ncomp:(i + 1) * ncomp]) for i in range(count)]


raw = {}
for a in gltf["animations"]:
    if a.get("name") not in PROBE_ANIMS:
        continue
    entry = []
    for c in a["channels"]:
        s = a["samplers"][c["sampler"]]
        entry.append({
            "path": c["target"]["path"],
            "interp": s.get("interpolation"),
            "times": read_accessor(s["input"]),
            "values": read_accessor(s["output"]),
        })
    raw[a["name"]] = entry

# tangent sanity: for CUBICSPLINE, values are [in_tan, value, out_tan] per key
tangent_report = {}
for name, chans in raw.items():
    rows = []
    for ch in chans:
        if ch["interp"] != "CUBICSPLINE":
            continue
        vals = ch["values"]
        n = len(ch["times"])
        in_tans = [vals[i * 3] for i in range(n)]
        keys = [vals[i * 3 + 1] for i in range(n)]
        out_tans = [vals[i * 3 + 2] for i in range(n)]
        all_zero_tan = all(all(abs(x) < 1e-9 for x in t) for t in in_tans + out_tans)
        rows.append({
            "path": ch["path"],
            "keys": n,
            "in_tan_zero": all(all(abs(x) < 1e-9 for x in t) for t in in_tans),
            "out_tan_zero": all(all(abs(x) < 1e-9 for x in t) for t in out_tans),
            "all_tangents_zero": all_zero_tan,
            "first_key": keys[0],
            "last_key": keys[-1],
            "first_time": ch["times"][0],
            "last_time": ch["times"][-1],
            "sample_in_tan": in_tans[0],
            "sample_out_tan": out_tans[0],
        })
    tangent_report[name] = rows

report = {"tangents": tangent_report}

# ------------------------------------------------------------------ import
bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = __import__("time").time()
bpy.ops.import_scene.gltf(filepath=GLB)
report["import_seconds"] = round(__import__("time").time() - t0, 1)
report["imported_objects"] = len(bpy.data.objects)
report["imported_actions"] = len(bpy.data.actions)

acts = []
for a in bpy.data.actions:
    n = 0
    try:
        n = len(a.fcurves)
    except Exception:
        pass
    rng = None
    try:
        rng = list(a.frame_range) if hasattr(a, "frame_range") else None
    except Exception:
        pass
    acts.append({"name": a.name, "fcurves": n, "range": rng, "users": a.users,
                 "slots": len(a.slots) if hasattr(a, "slots") else None})
report["actions"] = acts

animated = []
nla_muted = 0
nla_total = 0
for o in bpy.data.objects:
    ad = o.animation_data
    if not ad:
        continue
    tracks = list(ad.nla_tracks) if ad.nla_tracks else []
    nla_total += len(tracks)
    nla_muted += sum(1 for t in tracks if t.mute)
    if ad.action or tracks:
        animated.append({
            "name": o.name,
            "action": ad.action.name if ad.action else None,
            "nla": [(t.name, t.mute, len(t.strips)) for t in tracks],
        })
report["animated_objects"] = len(animated)
report["animated_sample"] = animated[:12]
report["nla_tracks_total"] = nla_total
report["nla_tracks_muted"] = nla_muted

# ------------------------------------------------------------------ motion test
def sample_motion(obj_name, action_name, frames):
    o = bpy.data.objects.get(obj_name)
    if o is None:
        return {"error": "object not imported: %s" % obj_name}
    ad = o.animation_data
    if ad is None:
        return {"error": "no animation_data on %s" % obj_name}
    # mute NLA so the assigned action is what drives the object
    saved = []
    for t in (ad.nla_tracks or []):
        saved.append((t, t.mute))
        t.mute = True
    act = bpy.data.actions.get(action_name)
    if act is None:
        for t, m in saved:
            t.mute = m
        return {"error": "action not imported: %s" % action_name}
    old = ad.action
    ad.action = act
    sc = bpy.context.scene
    mats = []
    for f in frames:
        sc.frame_set(f)
        bpy.context.view_layer.update()
        m = o.matrix_world.copy()
        mats.append({"frame": f, "loc": [round(v, 4) for v in m.translation],
                     "rot": [round(v, 4) for v in m.to_quaternion()]})
    ad.action = old
    for t, m in saved:
        t.mute = m
    dloc = 0.0
    drot = 0.0
    base = mats[0]
    for m in mats[1:]:
        dloc = max(dloc, max(abs(a - b) for a, b in zip(m["loc"], base["loc"])))
        drot = max(drot, max(abs(a - b) for a, b in zip(m["rot"], base["rot"])))
    return {"object": obj_name, "action": action_name, "frames": mats,
            "max_dloc": round(dloc, 5), "max_drot": round(drot, 5)}


report["motion"] = [
    sample_motion("RIG_YAW", "ARM_A_RIG_YAW.003", [1, 60, 120, 180, 240]),
    sample_motion("Flow_horizontal_return_1", "Flow_horizontal_return_1动作.001", [1, 500, 1000, 1500]),
    sample_motion("Workpiece · 料盘件 009-R10C05", "PART_009-R10C05_全流程", [1, 200, 600, 1000, 1500, 1899]),
]

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_verify_import_anim.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=1, default=str)
print("WROTE", path)
