"""Compare the freshly exported GLB against the previous build (structure + durations)."""
import json
import os
import struct

OLD = r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf\完整厂房_连续工艺联动1_机械臂取放_全流程_v43.glb"
NEW = r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf\_v43_new.glb"


def read_glb(path):
    with open(path, "rb") as fh:
        magic, ver, total = struct.unpack("<4sII", fh.read(12))
        clen, ctype = struct.unpack("<II", fh.read(8))
        gltf = json.loads(fh.read(clen).decode("utf-8"))
    acc = gltf.get("accessors", [])
    tri = 0
    prims = 0
    for m in gltf.get("meshes", []):
        for p in m.get("primitives", []):
            prims += 1
            if "indices" in p:
                tri += acc[p["indices"]]["count"] // 3
            else:
                pos = p.get("attributes", {}).get("POSITION")
                if pos is not None:
                    tri += acc[pos]["count"] // 3
    anims = []
    for a in gltf.get("animations", []):
        end = 0.0
        start = None
        targets = set()
        for c in a.get("channels", []):
            targets.add(c["target"]["node"])
        for s in a.get("samplers", []):
            ia = acc[s["input"]]
            if "max" in ia:
                end = max(end, ia["max"][0])
            if "min" in ia:
                start = ia["min"][0] if start is None else min(start, ia["min"][0])
        anims.append({"name": a.get("name"), "channels": len(a.get("channels", [])),
                      "targets": len(targets), "start": start, "end": end})
    nodes = gltf.get("nodes", [])
    return {
        "bytes": os.path.getsize(path),
        "json_bytes": clen,
        "asset": gltf.get("asset"),
        "extensionsUsed": gltf.get("extensionsUsed", []),
        "nodes": len(nodes),
        "node_names": set(n.get("name") for n in nodes),
        "mesh_defs": len(gltf.get("meshes", [])),
        "primitives": prims,
        "triangles": tri,
        "materials": len(gltf.get("materials", [])),
        "images": len(gltf.get("images", [])),
        "cameras": len(gltf.get("cameras", [])),
        "animations": len(anims),
        "anim_detail": sorted(anims, key=lambda d: d["name"]),
        "anim_names": set(a["name"] for a in anims),
        "extras_nodes": sum(1 for n in nodes if "extras" in n),
        "devicecode_nodes": sum(1 for n in nodes if "extras" in n and "deviceCode" in n["extras"]),
        "max_anim_end": max((a["end"] or 0) for a in anims) if anims else None,
        "scenes": len(gltf.get("scenes", [])),
        "scene_roots": len(gltf.get("scenes", [{}])[0].get("nodes", [])),
    }


old = read_glb(OLD)
new = read_glb(NEW)

out = {"old": {k: v for k, v in old.items() if k not in ("node_names", "anim_names", "anim_detail")},
       "new": {k: v for k, v in new.items() if k not in ("node_names", "anim_names", "anim_detail")}}

for tag, a, b in (("old", old, None), ("new", new, None)):
    pass

out["diff"] = {
    "nodes_missing_in_new": sorted(old["node_names"] - new["node_names"])[:40],
    "nodes_missing_count": len(old["node_names"] - new["node_names"]),
    "nodes_extra_in_new": sorted(new["node_names"] - old["node_names"])[:40],
    "nodes_extra_count": len(new["node_names"] - old["node_names"]),
    "anim_missing_in_new": sorted(x for x in (old["anim_names"] - new["anim_names"]) if x),
    "anim_extra_in_new": sorted(x for x in (new["anim_names"] - old["anim_names"]) if x),
}

# per-animation duration comparison
od = {a["name"]: a for a in old["anim_detail"]}
nd = {a["name"]: a for a in new["anim_detail"]}
rows = []
for name in sorted(set(od) | set(nd)):
    o = od.get(name)
    n = nd.get(name)
    rows.append({
        "name": name,
        "old_end": round(o["end"], 3) if o and o["end"] is not None else None,
        "new_end": round(n["end"], 3) if n and n["end"] is not None else None,
        "old_ch": o["channels"] if o else None,
        "new_ch": n["channels"] if n else None,
        "old_targets": o["targets"] if o else None,
        "new_targets": n["targets"] if n else None,
    })
out["anim_compare"] = rows

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_verify_glb_v43.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
print("WROTE", path)
