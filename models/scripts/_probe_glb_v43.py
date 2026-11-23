"""Read-only probe of an existing GLB file: JSON chunk inventory.

Run: blender.exe -b --python _probe_glb_v43.py
"""
import json
import os
import struct

GLB = r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf\完整厂房_连续工艺联动1_机械臂取放_全流程_v43.glb"

out = {"path": GLB, "exists": os.path.exists(GLB)}
if out["exists"]:
    out["file_bytes"] = os.path.getsize(GLB)
    with open(GLB, "rb") as fh:
        magic, ver, total = struct.unpack("<4sII", fh.read(12))
        out["magic"] = magic.decode("ascii", "replace")
        out["version"] = ver
        out["header_length"] = total
        clen, ctype = struct.unpack("<II", fh.read(8))
        out["json_chunk_bytes"] = clen
        raw = fh.read(clen)
    gltf = json.loads(raw.decode("utf-8"))
    out["asset"] = gltf.get("asset", {})
    out["extensionsUsed"] = gltf.get("extensionsUsed", [])
    out["extensionsRequired"] = gltf.get("extensionsRequired", [])
    out["scenes"] = len(gltf.get("scenes", []))
    nodes = gltf.get("nodes", [])
    out["nodes"] = len(nodes)
    out["meshes"] = len(gltf.get("meshes", []))
    out["materials"] = len(gltf.get("materials", []))
    out["images"] = len(gltf.get("images", []))
    out["textures"] = len(gltf.get("textures", []))
    out["cameras"] = len(gltf.get("cameras", []))
    anims = gltf.get("animations", [])
    out["animations"] = len(anims)
    an = []
    for a in anims:
        # compute duration in seconds from accessor min/max of input samplers
        ch = a.get("channels", [])
        smp = a.get("samplers", [])
        an.append({"name": a.get("name"), "channels": len(ch), "samplers": len(smp),
                   "targets": len({c["target"]["node"] for c in ch})})
    out["animation_detail"] = an
    # root nodes of default scene
    sc = gltf.get("scenes", [{}])
    roots = sc[0].get("nodes", []) if sc else []
    out["scene_root_count"] = len(roots)
    out["scene_roots"] = [nodes[i].get("name") for i in roots[:30]]
    # total primitive / triangle estimate from accessors count
    acc = gltf.get("accessors", [])
    tri = 0
    prim_count = 0
    for m in gltf.get("meshes", []):
        for p in m.get("primitives", []):
            prim_count += 1
            if "indices" in p:
                tri += acc[p["indices"]]["count"] // 3
            else:
                pos = p.get("attributes", {}).get("POSITION")
                if pos is not None:
                    tri += acc[pos]["count"] // 3
    out["primitives"] = prim_count
    out["triangles"] = tri
    # extras present?
    with_extras = sum(1 for n in nodes if "extras" in n)
    out["nodes_with_extras"] = with_extras
    sample_extras = [{"name": n.get("name"), "extras": n["extras"]} for n in nodes if "extras" in n][:10]
    out["sample_extras"] = sample_extras
    # node names that look like animated joints
    out["anim_node_names"] = sorted({nodes[c["target"]["node"]].get("name") for a in anims for c in a.get("channels", [])})[:60]

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_probe_glb_v43.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
print("WROTE", path)
